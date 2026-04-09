import pyodbc
from typing import Any


class BaseRepository:
    """
    Base para todos os repositórios.
    Toda interação com o banco passa por stored procedures.
    """

    def __init__(self, conn: pyodbc.Connection):
        self.conn = conn

    def _exec(self, procedure: str, **params) -> list[dict]:
        """Executa uma stored procedure e retorna lista de dicts."""
        cursor = self.conn.cursor()

        if params:
            placeholders = ", ".join(f"@{k}=?" for k in params)
            sql = f"EXEC {procedure} {placeholders}"
            cursor.execute(sql, list(params.values()))
        else:
            cursor.execute(f"EXEC {procedure}")

        return self._fetch(cursor)

    def _exec_many(self, procedure: str, **params) -> list[list[dict]]:
        """Executa SP que retorna múltiplos result sets (ex: sp_GetDossie360)."""
        cursor = self.conn.cursor()

        if params:
            placeholders = ", ".join(f"@{k}=?" for k in params)
            sql = f"EXEC {procedure} {placeholders}"
            cursor.execute(sql, list(params.values()))
        else:
            cursor.execute(f"EXEC {procedure}")

        results = []
        while True:
            rows = self._fetch(cursor)
            results.append(rows)
            if not cursor.nextset():
                break

        return results

    def _fetch(self, cursor: pyodbc.Cursor) -> list[dict]:
        if cursor.description is None:
            return []
        columns = [col[0] for col in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def _exec_scalar(self, procedure: str, **params) -> Any:
        """Executa SP e retorna o primeiro valor da primeira linha."""
        rows = self._exec(procedure, **params)
        if rows:
            return list(rows[0].values())[0]
        return None
