import os
from dataclasses import replace
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import conninfo, sql

from crm.config import Settings
from crm.migrate import migrate
from crm.serve import create_app

ORIGIN = "http://127.0.0.1:8000"


@pytest.fixture(scope="session")
def config():
    if not os.environ.get("MIGRATION_DATABASE_URL") or not os.environ.get("DATABASE_URL"):
        pytest.skip("Database integration requires MIGRATION_DATABASE_URL and DATABASE_URL")
    name = "smart_crm_test_" + uuid4().hex[:16]
    owner = os.environ["MIGRATION_DATABASE_URL"]
    runtime = os.environ["DATABASE_URL"]
    maintenance = conninfo.make_conninfo(owner, dbname="postgres")
    test_owner = conninfo.make_conninfo(owner, dbname=name)
    test_runtime = conninfo.make_conninfo(runtime, dbname=name)
    with psycopg.connect(maintenance, autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    try:
        with psycopg.connect(test_owner) as conn:
            conn.execute(sql.SQL("REVOKE ALL ON DATABASE {} FROM PUBLIC").format(sql.Identifier(name)))
            conn.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO crm_app").format(sql.Identifier(name)))
            conn.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
        migrate(test_owner)
        yield Settings(test_runtime, ORIGIN, secure_cookies=False)
    finally:
        with psycopg.connect(maintenance, autocommit=True) as conn:
            conn.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))


@pytest.fixture
def app(config):
    return create_app(config)


@pytest.fixture
def ai_app(config):
    return create_app(replace(config, ai_api_key="isolated-test-adapter", ai_model="deterministic-test"))


def user(app, name):
    client = TestClient(app, headers={"Origin": ORIGIN}, client=(uuid4().hex, 30000))
    email = uuid4().hex + "@example.test"
    password = "isolated integration passphrase"
    result = client.post("/api/register", json={"name": name, "email": email, "password": password})
    assert result.status_code == 201, result.text
    result = client.post("/api/stores", json={"name": name, "locale": "en"})
    assert result.status_code == 201, result.text
    workspace = result.json()["tenant_id"]
    return client, "/api/stores/" + workspace, workspace, email, password
