from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
import pyodbc
from pydantic import BaseModel

from app.core.database import get_db
from app.domain.services.firmografia_service import FirmografiaService
from app.domain.services.analise_ia_service import AnaliseIAService


class WebsitePayload(BaseModel):
    website: str

router = APIRouter(prefix="/empresas", tags=["Empresas"])


def get_service(conn: pyodbc.Connection = Depends(get_db)) -> FirmografiaService:
    return FirmografiaService(conn)


@router.get("/dashboard")
def get_dashboard(service: FirmografiaService = Depends(get_service)):
    return service.dashboard()


@router.get("/{cnpj}")
async def get_empresa(
    cnpj: str,
    service: FirmografiaService = Depends(get_service),
):
    """
    Busca empresa pelo CNPJ.
    Retorna do banco se já existir; caso contrário busca na Receita Federal e salva.
    """
    try:
        return await service.buscar(cnpj)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{cnpj}/atualizar")
async def atualizar_empresa(
    cnpj: str,
    service: FirmografiaService = Depends(get_service),
):
    """
    Força nova busca na API pública e atualiza os dados no banco.
    """
    try:
        return await service.buscar(cnpj, forcar_atualizacao=True)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("")
def listar_empresas(
    cidade: Optional[str]   = Query(None),
    estado: Optional[str]   = Query(None, min_length=2, max_length=2),
    cnae:   Optional[str]   = Query(None),
    com_lms: Optional[bool] = Query(None),
    oportunidade_ia: Optional[str] = Query(None, description="Alta / Média / Baixa"),
    pagina: int             = Query(1, ge=1),
    por_pagina: int         = Query(20, ge=1, le=100),
    service: FirmografiaService = Depends(get_service),
):
    return service.listar(
        cidade=cidade,
        estado=estado,
        cnae_principal=cnae,
        com_lms=com_lms,
        oportunidade_ia=oportunidade_ia,
        pagina=pagina,
        por_pagina=por_pagina,
    )


@router.patch("/{empresa_id}/website")
def atualizar_website(
    empresa_id: int,
    payload: WebsitePayload,
    service: FirmografiaService = Depends(get_service),
):
    """Atualiza manualmente o website de uma empresa."""
    try:
        return service.atualizar_website(empresa_id, payload.website)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{empresa_id}/analise-ia")
async def analise_ia(
    empresa_id: int,
    service: FirmografiaService = Depends(get_service),
):
    """
    Gera análise comercial da empresa usando IA.
    Combina firmografia, LMS, decisores e menções para produzir
    um parecer com score de oportunidade para a Woli.
    """
    try:
        ia_service = AnaliseIAService(service.conn)
        return await ia_service.analisar(empresa_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{empresa_id}/dossie")
def get_dossie360(
    empresa_id: int,
    usuario_id: Optional[int] = Query(None, description="ID do usuário para log LGPD"),
    service: FirmografiaService = Depends(get_service),
):
    """
    Retorna o Dossiê 360 completo: empresa + LMS + decisores + último acesso à demo.
    """
    try:
        return service.dossie360(empresa_id, usuario_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
