from app.infrastructure.repositories.base import BaseRepository


class NotificacaoRepository(BaseRepository):

    def list_by_usuario(self, usuario_id: int, apenas_nao_lidas: bool = False, pagina: int = 1, por_pagina: int = 20) -> list[dict]:
        return self._exec(
            "sp_GetNotificacoes",
            usuario_id=usuario_id,
            apenas_nao_lidas=1 if apenas_nao_lidas else 0,
            pagina=pagina,
            por_pagina=por_pagina,
        )

    def marcar_lida(self, notificacao_id: int, usuario_id: int) -> bool:
        result = self._exec(
            "sp_MarcarNotificacaoLida",
            notificacao_id=notificacao_id,
            usuario_id=usuario_id,
        )
        return result[0]["atualizado"] > 0 if result else False

    def log_acesso(self, usuario_id: int, tipo_dado: str, dado_id: int, acao: str, ip: str = None) -> None:
        self._exec(
            "sp_LogAcessoDados",
            usuario_id=usuario_id,
            tipo_dado=tipo_dado,
            dado_id=dado_id,
            acao=acao,
            ip_address=ip,
        )
