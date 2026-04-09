from app.infrastructure.repositories.base import BaseRepository


class DecisorRepository(BaseRepository):

    def upsert(self, empresa_id: int, dados: dict) -> dict:
        campos = {k: dados.get(k) for k in ("nome", "cargo", "linkedin_url", "email", "tipo_perfil", "seguidores")}
        return self._exec("sp_UpsertDecisor", empresa_id=empresa_id, **campos)[0]

    def list_by_empresa(self, empresa_id: int, usuario_id: int = None) -> list[dict]:
        return self._exec(
            "sp_GetDecisoresByEmpresa",
            empresa_id=empresa_id,
            usuario_id=usuario_id,
        )
