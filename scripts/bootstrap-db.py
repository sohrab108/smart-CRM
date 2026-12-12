"""Provision a project database and scoped login against the PostgreSQL maintenance database."""
import os

import psycopg
from psycopg import sql


def main():
    with psycopg.connect(os.environ["POSTGRES_ADMIN_URL"], autocommit=True) as conn:
        conn.execute("SELECT pg_advisory_lock(392317901)")
        role = conn.execute(
            "SELECT rolcanlogin AND NOT (rolsuper OR rolbypassrls OR rolcreatedb OR rolcreaterole) "
            "FROM pg_roles WHERE rolname='crm_app'"
        ).fetchone()
        if role is None:
            conn.execute(sql.SQL(
                "CREATE ROLE crm_app LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE PASSWORD {}"
            ).format(sql.Literal(os.environ["CRM_APP_PASSWORD"])))
        elif not role[0]:
            raise RuntimeError("Existing CRM runtime role has unsafe privileges")
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname='smart_crm'").fetchone():
            conn.execute("CREATE DATABASE smart_crm")
        with psycopg.connect(os.environ["MIGRATION_DATABASE_URL"]) as owner:
            owner.execute("REVOKE ALL ON DATABASE smart_crm FROM PUBLIC")
            owner.execute("GRANT CONNECT ON DATABASE smart_crm TO crm_app")
            owner.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
            owner.execute("GRANT USAGE ON SCHEMA public TO crm_app")
        try:
            with psycopg.connect(os.environ["DATABASE_URL"]) as runtime:
                runtime.execute("SELECT 1")
        except psycopg.OperationalError:
            raise RuntimeError("Runtime login failed. Check the configured CRM application credential.") from None


if __name__ == "__main__":
    main()
