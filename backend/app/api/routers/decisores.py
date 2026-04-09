from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
import pyodbc

from app.core.database import get_db
from app.domain.services.linkedin_service import LinkedInService

router = APIRouter(prefix="/empresas", tags=["LinkedIn Lead Mapper"])


def get_service(conn: pyodbc.Connection = Depends(get_db)) -> LinkedInService:
    return LinkedInService(conn)


@router.post("/{empresa_id}/decisores/buscar")
async def buscar_decisores(
    empresa_id: int,
    usuario_id: Optional[int] = Query(None, description="ID do usuário (log LGPD)"),
    nome_busca: Optional[str] = Query(None, description="Nome da empresa para busca (ex: Petrobras). Sobrescreve o nome do banco."),
    service: LinkedInService = Depends(get_service),
):
    """
    Executa scraping no LinkedIn para mapear decisores de RH/DHO/T&D da empresa.
    Filtra apenas cargos com keywords obrigatórias (AC 02).
    Registra log LGPD de quem solicitou o mapeamento (AC 14).
    """
    try:
        return await service.buscar_decisores(empresa_id, usuario_id, nome_busca)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{empresa_id}/decisores")
def listar_decisores(
    empresa_id: int,
    usuario_id: Optional[int] = Query(None, description="ID do usuário (log LGPD)"),
    service: LinkedInService = Depends(get_service),
):
    """
    Lista os decisores já mapeados para a empresa.
    Registra log LGPD de acesso a dados de pessoas físicas (AC 14).
    """
    try:
        return service.listar(empresa_id, usuario_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
