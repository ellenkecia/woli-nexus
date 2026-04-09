import re
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
import pyodbc
from pydantic import BaseModel

from app.core.database import get_db
from app.domain.services.prospeccao_service import ProspeccaoService

router = APIRouter(prefix="/prospeccao", tags=["Prospecção"])


def get_service(conn: pyodbc.Connection = Depends(get_db)) -> ProspeccaoService:
    return ProspeccaoService(conn)


def _limpar_cnpj(raw: str) -> str:
    return re.sub(r"\D", "", raw)


@router.get("/buscar")
async def buscar_empresas(
    cnae:           Optional[str]   = Query(None),
    uf:             Optional[str]   = Query(None, min_length=2, max_length=2),
    municipio:      Optional[str]   = Query(None),
    portes:         Optional[str]   = Query(None, description="Vírgula: ME,EPP,MEDIO,DEMAIS"),
    capital_minimo: Optional[float] = Query(None, description="Capital social mínimo em R$"),
    situacao:       str             = Query("ATIVA"),
    pagina:         int             = Query(1, ge=1),
    service: ProspeccaoService = Depends(get_service),
):
    """Busca empresas na base Receita Federal via Casa dos Dados."""
    try:
        portes_lista = [p.strip().upper() for p in portes.split(",")] if portes else None
        return await service.buscar(
            cnae=cnae,
            uf=uf,
            municipio=municipio,
            portes=portes_lista,
            capital_minimo=capital_minimo,
            situacao=situacao,
            pagina=pagina,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class BuscarIAPayload(BaseModel):
    cnae:           Optional[str]   = None
    uf:             Optional[str]   = None
    municipio:      Optional[str]   = None
    portes:         Optional[str]   = None
    capital_minimo: Optional[float] = None
    quantidade:     int             = 15


@router.post("/buscar-ia")
async def buscar_via_ia(
    payload: BuscarIAPayload,
    service: ProspeccaoService = Depends(get_service),
):
    """
    Consulta o GPT para sugerir empresas reais que batem com os filtros.
    Cada CNPJ retornado é validado na Receita Federal antes de exibir.
    """
    from app.infrastructure.scrapers.gpt_prospector import buscar_via_gpt
    try:
        portes_lista = [p.strip().upper() for p in payload.portes.split(",")] if payload.portes else None
        resultado = await buscar_via_gpt(
            cnae=payload.cnae,
            uf=payload.uf,
            municipio=payload.municipio,
            portes=portes_lista,
            capital_minimo=payload.capital_minimo,
            quantidade=payload.quantidade,
        )
        # Marca quais já estão no banco
        for emp in resultado["empresas"]:
            if emp.get("cnpj_limpo"):
                existente = service.repo.get_by_cnpj(emp["cnpj_limpo"])
                emp["ja_importada"] = bool(existente)
                if existente:
                    emp["empresa_id"] = existente.get("id")
        return resultado
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class ImportarLotePayload(BaseModel):
    cnpjs: list[str]


@router.post("/importar-lote")
async def importar_lote(
    payload: ImportarLotePayload,
    service: ProspeccaoService = Depends(get_service),
):
    cnpjs = [_limpar_cnpj(c) for c in payload.cnpjs]
    cnpjs = [c for c in cnpjs if len(c) == 14]
    if not cnpjs:
        raise HTTPException(status_code=400, detail="Nenhum CNPJ válido informado.")
    if len(cnpjs) > 50:
        raise HTTPException(status_code=400, detail="Máximo de 50 CNPJs por lote.")
    resultados = await service.importar_lote(cnpjs)
    return {"resultados": resultados, "total": len(resultados)}


class ImportarUmPayload(BaseModel):
    cnpj: str


@router.post("/importar")
async def importar_empresa(
    payload: ImportarUmPayload,
    service: ProspeccaoService = Depends(get_service),
):
    try:
        return await service.importar(_limpar_cnpj(payload.cnpj))
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
