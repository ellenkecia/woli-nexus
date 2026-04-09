from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
import pyodbc

from app.core.database import get_db
from app.domain.services.lms_service import LMSService

router = APIRouter(prefix="/empresas", tags=["LMS Detection"])


def get_service(conn: pyodbc.Connection = Depends(get_db)) -> LMSService:
    return LMSService(conn)


@router.post("/{empresa_id}/lms/scan")
async def scan_lms(
    empresa_id: int,
    website: Optional[str] = Query(None, description="URL do site (sobrescreve o cadastrado no banco)"),
    service: LMSService = Depends(get_service),
):
    """
    Executa detecção de LMS no site da empresa (3 níveis: subdomínios, HTML, Playwright).
    Salva o resultado e retorna o LMS detectado com nível de confiança.
    Use ?website=url para informar o site caso não esteja cadastrado.
    """
    try:
        return await service.scan(empresa_id, website_override=website)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{empresa_id}/lms/mencoes")
async def buscar_mencoes_lms(
    empresa_id: int,
    service: LMSService = Depends(get_service),
):
    """
    Busca na web todas as páginas que mencionam a empresa em contexto de LMS/EAD/treinamento.
    Usa Google CSE + DuckDuckGo + Bing com múltiplas keywords.
    """
    try:
        return await service.mencoes(empresa_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{empresa_id}/lms")
def get_lms_historico(
    empresa_id: int,
    service: LMSService = Depends(get_service),
):
    """
    Retorna o histórico de scans de LMS realizados para a empresa.
    """
    try:
        return service.historico(empresa_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
