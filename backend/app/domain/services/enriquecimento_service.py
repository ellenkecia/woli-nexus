"""
Serviço de Enriquecimento — aplicado a qualquer empresa importada.

Lê as configurações globais do banco e executa:
  - LMS scan
  - Busca de decisores LinkedIn
  - Análise IA

Usado tanto pela importação manual quanto pela prospecção automática.
"""
import asyncio
import logging
from typing import Optional

import pyodbc

from app.infrastructure.repositories.prospeccao_repository import ProspeccaoRepository
from app.infrastructure.repositories.empresa_repository import EmpresaRepository
from app.infrastructure.repositories.decisor_repository import DecisorRepository

logger = logging.getLogger(__name__)


class EnriquecimentoService:

    def __init__(self, conn: pyodbc.Connection):
        self.conn        = conn
        self.config_repo = ProspeccaoRepository(conn)
        self.emp_repo    = EmpresaRepository(conn)
        self.dec_repo    = DecisorRepository(conn)

    def get_config(self) -> dict:
        return self.config_repo.get_config() or {}

    async def enriquecer(self, empresa: dict, config: Optional[dict] = None) -> dict:
        """
        Enriquece uma empresa com LMS, decisores e/ou análise IA conforme config global.
        Retorna dict com resultados de cada etapa.
        """
        if config is None:
            config = self.get_config()

        resultados = {}
        tarefas = []

        # Nível 0 (slug em plataformas) roda mesmo sem website; outros níveis precisam de website
        if config.get("enriquecer_lms") and (empresa.get("website") or empresa.get("razao_social")):
            tarefas.append(("lms", self._lms(empresa)))

        if config.get("enriquecer_decisores"):
            tarefas.append(("decisores", self._decisores(empresa)))

        if config.get("analisar_ia"):
            tarefas.append(("ia", self._ia(empresa, config)))

        if tarefas:
            nomes, coros = zip(*tarefas)
            resultados_raw = await asyncio.gather(*coros, return_exceptions=True)
            for nome, res in zip(nomes, resultados_raw):
                if isinstance(res, Exception):
                    logger.warning("[Enriquecimento] %s erro em %s: %s", empresa.get("razao_social"), nome, res)
                    resultados[nome] = {"erro": str(res)}
                else:
                    resultados[nome] = res

        return resultados

    async def _lms(self, empresa: dict) -> dict:
        from app.infrastructure.scrapers.lms_detector import detectar_lms
        lms = await detectar_lms(
            website=empresa.get("website"),
            nome_empresa=empresa.get("razao_social") or empresa.get("nome_fantasia"),
        )
        if lms and lms.get("lms_detectado") != "Nenhum":
            self.emp_repo.save_lms(
                empresa["id"], lms["lms_detectado"],
                lms.get("url") or empresa.get("website"),
                lms.get("confianca", 0),
            )
        return lms or {}

    async def _decisores(self, empresa: dict) -> dict:
        from app.infrastructure.scrapers.linkedin_mapper import buscar_decisores
        decisores = await buscar_decisores(
            empresa.get("razao_social", ""),
            empresa.get("cidade") or empresa.get("municipio"),
        )
        for d in decisores:
            self.dec_repo.upsert(empresa_id=empresa["id"], **d)
        return {"total": len(decisores)}

    async def _ia(self, empresa: dict, config: dict) -> dict:
        from app.infrastructure.ai.claude_analyzer import analisar_empresa
        decisores = self.dec_repo.list_by_empresa(empresa["id"])
        analise   = await analisar_empresa(empresa=empresa, decisores=decisores)
        score     = analise.get("score", 0)
        minimo    = config.get("score_minimo_ia", 0)
        analise["abaixo_do_minimo"] = score < minimo
        # Persiste no banco — empresa fica disponível para filtro por oportunidade
        try:
            self.emp_repo.save_analise_ia(empresa["id"], analise)
        except Exception as e:
            logger.warning("[Enriquecimento] Falha ao salvar análise IA (id=%s): %s", empresa.get("id"), e)
        return analise
