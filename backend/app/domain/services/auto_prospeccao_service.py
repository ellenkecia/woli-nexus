"""
Serviço de Prospecção Automática via GPT.

Fluxo por execução:
  1. Carrega config + filtros ativos do banco
  2. Se expandir_cnae_clientes: adiciona CNAEs dos clientes Woli como filtros extras
  3. Para cada filtro:
     a. Pergunta ao GPT por X empresas que batem com o filtro
     b. Valida cada CNPJ na Receita Federal
     c. Pula CNPJs já importados
     d. Importa a firmografia de cada novo CNPJ
     e. Enriquece em paralelo: LMS + decisores + análise IA
"""
import asyncio
import logging
from typing import Optional

import pyodbc

from app.infrastructure.repositories.prospeccao_repository import ProspeccaoRepository
from app.infrastructure.repositories.empresa_repository import EmpresaRepository
from app.infrastructure.scrapers.gpt_prospector import buscar_via_gpt
from app.domain.services.firmografia_service import FirmografiaService
from app.domain.services.enriquecimento_service import EnriquecimentoService

logger = logging.getLogger(__name__)

_execucao_ativa: Optional[int] = None


class AutoProspeccaoService:

    def __init__(self, conn: pyodbc.Connection):
        self.conn           = conn
        self.repo           = ProspeccaoRepository(conn)
        self.emp_repo       = EmpresaRepository(conn)
        self.firmografia    = FirmografiaService(conn)
        self.enriquecimento = EnriquecimentoService(conn)

    # ── Config e filtros ─────────────────────────────────────────────────────

    def get_config(self) -> dict:
        return self.repo.get_config()

    def save_config(self, dados: dict) -> dict:
        return self.repo.save_config(**dados)

    def list_filtros(self) -> list:
        return self.repo.list_filtros()

    def upsert_filtro(self, dados: dict) -> dict:
        return self.repo.upsert_filtro(**dados)

    def delete_filtro(self, filtro_id: int) -> bool:
        return self.repo.delete_filtro(filtro_id)

    def get_cnaes_clientes_woli(self) -> list:
        return self.repo.get_cnaes_clientes_woli()

    # ── Status ───────────────────────────────────────────────────────────────

    def get_status(self) -> dict:
        global _execucao_ativa
        resultado = self.repo.get_ultima_execucao()
        resultado["em_andamento"] = _execucao_ativa is not None
        return resultado

    # ── Execução principal ───────────────────────────────────────────────────

    async def executar(self) -> dict:
        global _execucao_ativa

        if _execucao_ativa is not None:
            return {"erro": "Já existe uma execução em andamento.", "execucao_id": _execucao_ativa}

        config  = self.repo.get_config()
        if not config:
            return {"erro": "Configuração não encontrada."}

        filtros = self.repo.list_filtros(apenas_ativos=True)

        if config.get("expandir_cnae_clientes"):
            filtros += self._gerar_filtros_cnae_clientes(filtros)

        if not filtros:
            return {"erro": "Nenhum filtro ativo configurado."}

        execucao_id = self.repo.iniciar_execucao()
        _execucao_ativa = execucao_id

        asyncio.create_task(self._rodar(execucao_id, config, filtros))

        return {"execucao_id": execucao_id, "filtros": len(filtros), "status": "iniciado"}

    async def _rodar(self, execucao_id: int, config: dict, filtros: list):
        global _execucao_ativa
        total_vistas = total_importadas = total_puladas = total_erros = 0

        try:
            self._log(execucao_id, f"Iniciando com {len(filtros)} filtros via GPT.")

            for filtro in filtros:
                nome = filtro.get("nome") or f"CNAE {filtro.get('cnae', '?')}"
                max_emp = config.get("max_empresas_por_filtro", 20)
                importadas_filtro = 0

                self._log(execucao_id, f"[{nome}] Pedindo {max_emp} empresas ao GPT...")

                try:
                    portes = filtro.get("portes", "").split(",") if filtro.get("portes") else None
                    resultado_gpt = await buscar_via_gpt(
                        cnae=filtro.get("cnae"),
                        uf=filtro.get("uf"),
                        municipio=filtro.get("municipio"),
                        portes=portes,
                        capital_minimo=filtro.get("capital_minimo"),
                        quantidade=max_emp,
                    )
                except Exception as e:
                    self._log(execucao_id, f"[{nome}] Erro no GPT: {e}", "erro")
                    total_erros += 1
                    continue

                empresas_gpt = resultado_gpt.get("empresas", [])
                total_vistas += len(empresas_gpt)
                self._log(execucao_id,
                          f"[{nome}] GPT retornou {len(empresas_gpt)} empresas "
                          f"({resultado_gpt.get('validados_rf', 0)} validadas na RF).")

                for emp in empresas_gpt:
                    razao = emp.get("razao_social", "?")
                    cnpj  = emp.get("cnpj") or "CNPJ desconhecido"
                    if emp.get("validado"):
                        status = "✓ RF válida"
                    else:
                        status = "✗ não validada"
                    self._log(execucao_id, f"  GPT → {razao} ({cnpj}) — {status}")

                # Processa empresas com CNPJ validado em paralelo
                validas = [e for e in empresas_gpt if e.get("cnpj_limpo") and e.get("validado")]

                tasks = [
                    self._importar_e_enriquecer_safe(emp, config, execucao_id)
                    for emp in validas
                    if not self.emp_repo.get_by_cnpj(emp["cnpj_limpo"])
                ]
                puladas_filtro = len(validas) - len(tasks)
                total_puladas += puladas_filtro

                if tasks:
                    resultados = await asyncio.gather(*tasks)
                    novas = sum(1 for r in resultados if r)
                    importadas_filtro += novas
                    total_importadas  += novas
                    total_erros       += sum(1 for r in resultados if r is None)

                self.repo.atualizar_execucao(
                    execucao_id,
                    total_vistas=total_vistas,
                    total_importadas=total_importadas,
                    total_puladas=total_puladas,
                    total_erros=total_erros,
                )

                if isinstance(filtro.get("id"), int):
                    self.repo.atualizar_filtro_execucao(filtro["id"], importadas_filtro)

                self._log(execucao_id,
                          f"[{nome}] Concluído — {importadas_filtro} novas, {puladas_filtro} já existiam.")
                await asyncio.sleep(1)

            self._log(execucao_id,
                      f"Execução concluída: {total_importadas} importadas, "
                      f"{total_puladas} puladas, {total_erros} erros.")
            self.repo.atualizar_execucao(
                execucao_id, status="concluido",
                total_vistas=total_vistas, total_importadas=total_importadas,
                total_puladas=total_puladas, total_erros=total_erros,
            )

        except Exception as e:
            logger.exception("[AutoProspeccao] Erro fatal execução %d", execucao_id)
            self._log(execucao_id, f"Erro fatal: {e}", "erro")
            self.repo.atualizar_execucao(execucao_id, status="erro")
        finally:
            _execucao_ativa = None

    async def _importar_e_enriquecer_safe(self, emp: dict, config: dict, execucao_id: int) -> Optional[dict]:
        """Wrapper com tratamento de erro para uso no asyncio.gather."""
        try:
            return await self._importar_e_enriquecer(emp, config, execucao_id)
        except Exception as e:
            self._log(execucao_id, f"  ✗ {emp.get('razao_social', emp.get('cnpj_limpo'))}: {e}", "erro")
            return None

    async def _importar_e_enriquecer(self, emp: dict, config: dict, execucao_id: int) -> Optional[dict]:
        cnpj = emp["cnpj_limpo"]

        # 1. Firmografia
        res     = await self.firmografia.buscar(cnpj)
        empresa = res.get("empresa")
        if not empresa:
            return None

        self._log(execucao_id, f"  ✓ {empresa.get('razao_social')} (id={empresa.get('id')})")

        # 2. Enriquecimento via serviço compartilhado (LMS + decisores + IA)
        resultados = await self.enriquecimento.enriquecer(empresa, config)

        # Log resumido dos resultados
        if resultados.get("lms"):
            lms = resultados["lms"]
            if lms.get("lms_detectado") and lms["lms_detectado"] != "Nenhum":
                self._log(execucao_id, f"    LMS: {lms['lms_detectado']} ({lms.get('confianca')}%)")
        if resultados.get("decisores"):
            self._log(execucao_id, f"    Decisores: {resultados['decisores'].get('total', 0)} encontrados")
        if resultados.get("ia"):
            ia = resultados["ia"]
            score  = ia.get("score", 0)
            minimo = config.get("score_minimo_ia", 50)
            nivel  = "warn" if score < minimo else "info"
            self._log(execucao_id,
                      f"    IA: {ia.get('oportunidade_woli')} score={score}"
                      + (f" (abaixo do mínimo {minimo})" if score < minimo else ""),
                      nivel)

        return empresa

    # ── Expansão inteligente ─────────────────────────────────────────────────

    def _gerar_filtros_cnae_clientes(self, filtros_existentes: list) -> list:
        cnaes_woli = self.repo.get_cnaes_clientes_woli()
        cnaes_ja   = {f.get("cnae") for f in filtros_existentes if f.get("cnae")}
        extras = []
        for row in cnaes_woli:
            cnae = row.get("cnae")
            if cnae and cnae not in cnaes_ja:
                extras.append({
                    "id":      None,
                    "nome":    f"[Auto] {row.get('cnae_descricao') or cnae}",
                    "cnae":    cnae,
                    "uf":      None,
                    "municipio": None,
                    "portes":  "MEDIO,DEMAIS",
                    "capital_minimo": None,
                })
        return extras

    def _log(self, execucao_id: int, mensagem: str, nivel: str = "info"):
        logger.info("[AutoProspeccao] %s", mensagem)
        try:
            self.repo.log_execucao(execucao_id, mensagem, nivel)
        except Exception:
            pass
