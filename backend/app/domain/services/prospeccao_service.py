import asyncio
import logging
from typing import Optional
import pyodbc

from app.infrastructure.repositories.empresa_repository import EmpresaRepository
from app.domain.services.firmografia_service import FirmografiaService
from app.domain.services.enriquecimento_service import EnriquecimentoService

logger = logging.getLogger(__name__)


class ProspeccaoService:

    def __init__(self, conn: pyodbc.Connection):
        self.conn           = conn
        self.repo           = EmpresaRepository(conn)
        self.firmografia    = FirmografiaService(conn)
        self.enriquecimento = EnriquecimentoService(conn)

    async def importar(self, cnpj: str) -> dict:
        resultado = await self.firmografia.buscar(cnpj)
        empresa   = resultado.get("empresa")
        if not empresa:
            raise ValueError(f"CNPJ {cnpj} não encontrado.")
        # Enriquece em background para não atrasar a resposta
        asyncio.create_task(self.enriquecimento.enriquecer(empresa))
        return {"empresa": empresa, "operacao": resultado.get("operacao", "importado")}

    async def importar_lote(self, cnpjs: list[str]) -> list[dict]:
        resultados = []
        config = self.enriquecimento.get_config()
        for i, cnpj in enumerate(cnpjs):
            existente = self.repo.get_by_cnpj(cnpj)
            if existente:
                resultados.append({
                    "cnpj":    cnpj,
                    "status":  "ja_existe",
                    "empresa": existente,
                    "msg":     "Empresa já está no Nexus",
                })
                continue
            try:
                res     = await self.firmografia.buscar(cnpj)
                empresa = res.get("empresa")
                asyncio.create_task(self.enriquecimento.enriquecer(empresa, config))
                resultados.append({
                    "cnpj":    cnpj,
                    "status":  "importado",
                    "empresa": empresa,
                    "msg":     "Importado com sucesso",
                })
                logger.info("[Lote] CNPJ %s importado — %s", cnpj, empresa.get("razao_social"))
            except Exception as e:
                resultados.append({"cnpj": cnpj, "status": "erro", "empresa": None, "msg": str(e)})
                logger.warning("[Lote] CNPJ %s falhou: %s", cnpj, e)
            if i < len(cnpjs) - 1:
                await asyncio.sleep(0.5)
        return resultados
