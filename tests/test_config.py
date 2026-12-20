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


def test_gemini_provider_selects_its_own_credentials(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "unused-test-connection")
    monkeypatch.setenv("APP_ORIGIN", "http://127.0.0.1:8000")
    monkeypatch.setenv("APP_INSECURE_LOCAL", "1")
    monkeypatch.setenv("REQUIRE_EMAIL_VERIFICATION", "0")
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-secret")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-secret")
    settings = Settings.from_env()
    assert settings.ai_provider == "gemini"
    assert settings.ai_api_key == "test-gemini-secret"
    assert settings.ai_model == "gemini-3.1-flash-lite"
    assert "test-gemini-secret" not in repr(settings)
