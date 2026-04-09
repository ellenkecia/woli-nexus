import re
import pyodbc
from app.infrastructure.scrapers.linkedin_mapper import mapear_decisores
from app.infrastructure.repositories.empresa_repository import EmpresaRepository
from app.infrastructure.repositories.decisor_repository import DecisorRepository

# Sufixos jurídicos a remover para obter nome limpo de busca
_SUFIXOS = re.compile(
    r"\b(S\.?A\.?|LTDA\.?|ME\.?|EPP\.?|EIRELI\.?|S\/A|SOCIEDADE\s+ANONIMA"
    r"|INDUSTRIA|INDUSTRIAS|COMERCIO|COMERCIAL|SERVICOS|GRUPO|HOLDING"
    r"|DO\s+BRASIL|DE\s+BRASIL|BRASIL)\b",
    flags=re.IGNORECASE,
)

def _nome_para_busca(empresa: dict) -> str:
    """Retorna o nome mais reconhecível para buscas no LinkedIn."""
    nome = empresa.get("nome_fantasia") or empresa.get("razao_social", "")
    # Remove sufixos jurídicos
    nome = _SUFIXOS.sub("", nome)
    # Remove pontuação excedente e espaços duplos
    nome = re.sub(r"[\/\\\-_,\.]+", " ", nome)
    nome = re.sub(r"\s+", " ", nome).strip()
    return nome


class LinkedInService:

    def __init__(self, conn: pyodbc.Connection):
        self.empresa_repo = EmpresaRepository(conn)
        self.decisor_repo = DecisorRepository(conn)

    async def buscar_decisores(self, empresa_id: int, usuario_id: int = None, nome_busca: str = None) -> dict:
        """
        Executa scraping no LinkedIn para mapear decisores da empresa.
        Salva via sp_UpsertDecisor e registra log LGPD.
        """
        dossie = self.empresa_repo.get_dossie360(empresa_id)
        empresa = dossie.get("empresa")
        if not empresa:
            raise ValueError(f"Empresa {empresa_id} não encontrada.")

        empresa_nome = nome_busca or _nome_para_busca(empresa)

        perfis = await mapear_decisores(empresa_nome)

        salvos = []
        for perfil in perfis:
            resultado = self.decisor_repo.upsert(empresa_id=empresa_id, dados=perfil)
            salvos.append({**perfil, "id": resultado.get("id"), "operacao": resultado.get("operacao")})

        return {
            "empresa_id":   empresa_id,
            "razao_social": empresa.get("razao_social"),
            "total_encontrados": len(perfis),
            "total_salvos":      len(salvos),
            "decisores":         salvos,
        }

    def listar(self, empresa_id: int, usuario_id: int = None) -> dict:
        """Lista decisores salvos com log LGPD."""
        dossie = self.empresa_repo.get_dossie360(empresa_id)
        empresa = dossie.get("empresa")
        if not empresa:
            raise ValueError(f"Empresa {empresa_id} não encontrada.")

        decisores = self.decisor_repo.list_by_empresa(empresa_id, usuario_id)
        return {
            "empresa_id":   empresa_id,
            "razao_social": empresa.get("razao_social"),
            "decisores":    decisores,
        }
