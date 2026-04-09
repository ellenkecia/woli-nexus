from uuid import UUID
from app.infrastructure.repositories.base import BaseRepository


class DemoRepository(BaseRepository):

    def create_link(self, decisor_id: int, empresa_id: int, usuario_id: int, expira_em=None) -> dict:
        return self._exec(
            "sp_CreateDemoLink",
            decisor_id=decisor_id,
            empresa_id=empresa_id,
            usuario_id=usuario_id,
            expira_em=expira_em,
        )[0]

    def registrar_acesso(self, token: UUID, ip_address: str = None, user_agent: str = None) -> dict:
        rows = self._exec(
            "sp_RegistrarAcessoDemo",
            token=str(token),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        return rows[0] if rows else {}

    def registrar_modulo(self, acesso_id: int, modulo_nome: str, tempo_segundos: int = 0) -> None:
        self._exec(
            "sp_RegistrarModuloDemo",
            acesso_id=acesso_id,
            modulo_nome=modulo_nome,
            tempo_segundos=tempo_segundos,
        )

    def get_timeline(self, empresa_id: int, pagina: int = 1, por_pagina: int = 30) -> list[dict]:
        return self._exec(
            "sp_GetTimelineEmpresa",
            empresa_id=empresa_id,
            pagina=pagina,
            por_pagina=por_pagina,
        )
