import os
from pathlib import Path

import psycopg


def migrate(url):
    directory = Path(__file__).resolve().parent.parent / "migrations"
    if not directory.is_dir():
        raise RuntimeError("Migration directory is missing")
    with psycopg.connect(url) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(392317902)")
        conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY)")
        applied = {row[0] for row in conn.execute("SELECT name FROM schema_migrations")}
        for path in sorted(directory.glob("*.sql")):
            if path.name not in applied:
                conn.execute(path.read_text(encoding="utf-8"))
                conn.execute("INSERT INTO schema_migrations(name) VALUES (%s)", (path.name,))


if __name__ == "__main__":
    migrate(os.environ["MIGRATION_DATABASE_URL"])
