"""Acesso ao PostgreSQL. Toda consulta a dados de cliente passa por tenant_tx(), que ativa o RLS."""
from contextlib import contextmanager
from typing import Iterator
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .config import settings

_pool: ConnectionPool | None = None


def pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(settings.database_url, min_size=1, max_size=10,
                               kwargs={"row_factory": dict_row}, open=True)
    return _pool


def close_pool() -> None:
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


@contextmanager
def tx(org_id: UUID | str | None = None, user_id: UUID | str | None = None,
       platform_admin: bool = False) -> Iterator[psycopg.Connection]:
    """Abre uma transação com o contexto de segurança (RLS) configurado via SET LOCAL."""
    with pool().connection() as conn:
        with conn.transaction():
            conn.execute("SELECT set_config('app.org_id', %s, true), set_config('app.user_id', %s, true),"
                         " set_config('app.platform_admin', %s, true), set_config('statement_timeout', '20000', true)",
                         (str(org_id) if org_id else "", str(user_id) if user_id else "",
                          "on" if platform_admin else ""))
            yield conn
