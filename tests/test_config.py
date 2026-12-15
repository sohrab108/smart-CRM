import pytest

from crm.config import Settings


def test_alternate_development_origin_stays_loopback(monkeypatch):
    monkeypatch.setenv("DATABASE_URL","unused-test-connection")
    monkeypatch.setenv("APP_INSECURE_LOCAL","1")
    monkeypatch.delenv("REQUIRE_EMAIL_VERIFICATION",raising=False)
    monkeypatch.delenv("SMTP_HOST",raising=False)
    monkeypatch.setenv("APP_ORIGIN","http://127.0.0.1:18080")
    assert Settings.from_env().origin == "http://127.0.0.1:18080"
    monkeypatch.setenv("APP_ORIGIN","http://crm.example.test:18080")
    with pytest.raises(RuntimeError,match="loopback"):
        Settings.from_env()
