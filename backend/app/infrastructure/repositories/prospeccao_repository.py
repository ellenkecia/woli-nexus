from app.infrastructure.repositories.base import BaseRepository


class ProspeccaoRepository(BaseRepository):

    # ── Config ──────────────────────────────────────────────────────────────

    def get_config(self) -> dict:
        rows = self._exec("sp_GetProspeccaoConfig")
        return rows[0] if rows else {}

    def save_config(self, **kwargs) -> dict:
        rows = self._exec("sp_SaveProspeccaoConfig", **kwargs)
        return rows[0] if rows else {}

    # ── Filtros ─────────────────────────────────────────────────────────────

    def list_filtros(self, apenas_ativos: bool = False) -> list:
        return self._exec("sp_ListProspeccaoFiltros", apenas_ativos=1 if apenas_ativos else 0)

    def upsert_filtro(self, **kwargs) -> dict:
        rows = self._exec("sp_UpsertProspeccaoFiltro", **kwargs)
        return rows[0] if rows else {}

    def delete_filtro(self, filtro_id: int) -> bool:
        rows = self._exec("sp_DeleteProspeccaoFiltro", id=filtro_id)
        return bool(rows and rows[0].get("deletado"))

    def atualizar_filtro_execucao(self, filtro_id: int, novas_importadas: int = 0):
        self._exec("sp_AtualizarFiltroExecucao",
                   filtro_id=filtro_id, novas_importadas=novas_importadas)

    # ── Execuções ───────────────────────────────────────────────────────────

    def iniciar_execucao(self) -> int:
        rows = self._exec("sp_IniciarExecucao")
        return rows[0]["execucao_id"] if rows else None

    def atualizar_execucao(self, execucao_id: int, **kwargs) -> dict:
        rows = self._exec("sp_AtualizarExecucao", execucao_id=execucao_id, **kwargs)
        return rows[0] if rows else {}

    def log_execucao(self, execucao_id: int, mensagem: str, nivel: str = "info"):
        self._exec("sp_LogExecucao",
                   execucao_id=execucao_id, nivel=nivel, mensagem=mensagem[:500])

    def get_execucao_status(self, execucao_id: int) -> dict:
        result_sets = self._exec_many("sp_GetExecucaoStatus", execucao_id=execucao_id)
        execucao = result_sets[0][0] if result_sets and result_sets[0] else {}
        logs     = result_sets[1] if len(result_sets) > 1 else []
        return {"execucao": execucao, "logs": list(reversed(logs))}

    def get_ultima_execucao(self) -> dict:
        result_sets = self._exec_many("sp_GetUltimaExecucao")
        execucao = result_sets[0][0] if result_sets and result_sets[0] else {}
        logs     = result_sets[1] if len(result_sets) > 1 else []
        return {"execucao": execucao, "logs": list(reversed(logs))}

    # ── Inteligência ─────────────────────────────────────────────────────────

    def get_cnaes_clientes_woli(self) -> list:
        return self._exec("sp_GetCNAEsClientesWoli")
