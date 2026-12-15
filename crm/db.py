from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row


@contextmanager
def transaction(database_url):
    with psycopg.connect(
        database_url, row_factory=dict_row, connect_timeout=5,
        options="-c timezone=UTC -c statement_timeout=10000 -c idle_in_transaction_session_timeout=20000",
    ) as conn:
        yield conn


def scope(conn, tenant_id):
    conn.execute("SELECT set_config('crm.tenant_id', %s, true)", (str(tenant_id),))


def audit(conn, actor, action, resource_id=None):
    return conn.execute(
        "INSERT INTO audit(actor_id, action, resource_id) VALUES (%s,%s,%s) RETURNING id",
        (actor, action, resource_id),
    ).fetchone()["id"]


def check_runtime(database_url):
    with transaction(database_url) as conn:
        row = conn.execute(
            """SELECT rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb
                      OR pg_has_role(current_user,c.relowner,'MEMBER')
                      OR NOT c.relforcerowsecurity AS unsafe
               FROM pg_roles, pg_class c
               WHERE rolname=current_user AND c.oid='stores'::regclass"""
        ).fetchone()
        if not row or row["unsafe"]:
            raise RuntimeError("CRM must run with a restricted, non-owner PostgreSQL login")
