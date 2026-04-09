import pyodbc
from contextlib import contextmanager
from app.core.config import settings


def get_connection_string() -> str:
    if settings.db_trusted_connection:
        return (
            f"DRIVER={{{settings.odbc_driver}}};"
            f"SERVER={settings.db_server};"
            f"DATABASE={settings.db_name};"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
        )
    return (
        f"DRIVER={{{settings.odbc_driver}}};"
        f"SERVER={settings.db_server};"
        f"DATABASE={settings.db_name};"
        f"UID={settings.db_user};"
        f"PWD={settings.db_password};"
        "TrustServerCertificate=yes;"
    )


def get_connection() -> pyodbc.Connection:
    return pyodbc.connect(get_connection_string())


@contextmanager
def db_session():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_db():
    with db_session() as conn:
        yield conn
