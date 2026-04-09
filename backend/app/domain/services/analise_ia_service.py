import pyodbc
from app.infrastructure.repositories.empresa_repository import EmpresaRepository
from app.infrastructure.repositories.decisor_repository import DecisorRepository
from app.infrastructure.ai.claude_analyzer import analisar_empresa


class AnaliseIAService:
    """
    Orquestra a coleta de dados da empresa e delega a análise ao Claude.
    Usa dados já salvos no banco (não faz scraping novo).
    """

    def __init__(self, conn: pyodbc.Connection):
        self.conn = conn
        self.empresa_repo  = EmpresaRepository(conn)
        self.decisor_repo  = DecisorRepository(conn)

    def _get_empresa(self, empresa_id: int) -> dict:
        dossie = self.empresa_repo.get_dossie360(empresa_id)
        empresa = dossie.get("empresa")
        if not empresa:
            raise ValueError(f"Empresa {empresa_id} não encontrada")
        return empresa

    def _get_ultimo_lms(self, empresa_id: int) -> dict | None:
        """Pega o scan LMS mais recente da empresa."""
        try:
            from app.infrastructure.repositories.lms_repository import LMSRepository
            repo = LMSRepository(self.conn)
            scans = repo.get_by_empresa(empresa_id)
            return scans[0] if scans else None
        except Exception:
            return None

    def _get_decisores(self, empresa_id: int) -> list:
        try:
            return self.decisor_repo.list_by_empresa(empresa_id)
        except Exception:
            return []

    async def analisar(self, empresa_id: int) -> dict:
        """
        Coleta dados do banco e chama o Claude para gerar análise comercial.
        Retorna o parecer IA junto com metadados da empresa.
        """
        empresa   = self._get_empresa(empresa_id)
        lms       = self._get_ultimo_lms(empresa_id)
        decisores = self._get_decisores(empresa_id)

        analise = await analisar_empresa(
            empresa=empresa,
            lms=lms,
            decisores=decisores,
            mencoes=[],  # menções não são persistidas no banco ainda
        )

        self.empresa_repo.save_analise_ia(empresa_id, analise)

        return {
            "empresa_id":   empresa_id,
            "razao_social": empresa.get("razao_social"),
            "analise":      analise,
        }
