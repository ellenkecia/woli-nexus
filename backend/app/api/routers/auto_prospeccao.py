from fastapi import APIRouter, Depends, HTTPException
import pyodbc
from pydantic import BaseModel
from typing import Optional

from app.core.database import get_db
from app.domain.services.auto_prospeccao_service import AutoProspeccaoService

router = APIRouter(prefix="/auto-prospeccao", tags=["Auto Prospecção"])


def get_service(conn: pyodbc.Connection = Depends(get_db)) -> AutoProspeccaoService:
    return AutoProspeccaoService(conn)


# ── Config ───────────────────────────────────────────────────────────────────

@router.get("/config")
def get_config(service: AutoProspeccaoService = Depends(get_service)):
    return service.get_config()


class ConfigPayload(BaseModel):
    ativo:                   bool
    max_empresas_por_filtro: int
    enriquecer_lms:          bool
    enriquecer_decisores:    bool
    enriquecer_mencoes:      bool
    analisar_ia:             bool
    score_minimo_ia:         int
    expandir_cnae_clientes:  bool


@router.post("/config")
def save_config(payload: ConfigPayload, service: AutoProspeccaoService = Depends(get_service)):
    try:
        return service.save_config(payload.model_dump())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Filtros ──────────────────────────────────────────────────────────────────

@router.get("/filtros")
def list_filtros(service: AutoProspeccaoService = Depends(get_service)):
    return {"filtros": service.list_filtros()}


class FiltroPayload(BaseModel):
    id:             Optional[int]   = None
    nome:           str
    cnae:           Optional[str]   = None
    uf:             Optional[str]   = None
    municipio:      Optional[str]   = None
    portes:         Optional[str]   = None   # "ME,EPP,MEDIO,DEMAIS"
    capital_minimo: Optional[float] = None
    ativo:          bool            = True


@router.post("/filtros")
def upsert_filtro(payload: FiltroPayload, service: AutoProspeccaoService = Depends(get_service)):
    try:
        return service.upsert_filtro(payload.model_dump())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/filtros/{filtro_id}")
def delete_filtro(filtro_id: int, service: AutoProspeccaoService = Depends(get_service)):
    ok = service.delete_filtro(filtro_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Filtro não encontrado.")
    return {"deletado": True}


# ── Inteligência ─────────────────────────────────────────────────────────────

@router.get("/cnaes-clientes-woli")
def get_cnaes_clientes(service: AutoProspeccaoService = Depends(get_service)):
    """Retorna CNAEs dos clientes Woli para sugestão de filtros."""
    return {"cnaes": service.get_cnaes_clientes_woli()}


# ── Execução ─────────────────────────────────────────────────────────────────

@router.post("/executar")
async def executar(service: AutoProspeccaoService = Depends(get_service)):
    try:
        return await service.executar()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status")
def get_status(service: AutoProspeccaoService = Depends(get_service)):
    return service.get_status()
