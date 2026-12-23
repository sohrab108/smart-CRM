from dataclasses import replace
from uuid import UUID, uuid4

import httpx
from fastapi.testclient import TestClient

from crm.ai import gemini_draft
from crm.config import Settings, TelegramBot
from crm.serve import create_app
from crm.telegram import poll_updates, send_one
from crm.worker import process_one
from conftest import user
from test_workflows import post


def test_gemini_structured_draft(monkeypatch):
    config = Settings("unused", "http://127.0.0.1:8000", ai_api_key="fake-key",
                      ai_model="gemini-3.1-flash-lite", ai_provider="gemini")
    history = [{"sender": "customer", "body": "Return period?"}]
    evidence = [{"reference": 1, "name": "returns.txt", "text": "Return within 7 days."}]

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {"candidates": [{"finishReason": "STOP", "content": {"parts": [
                {"text": '{"answer":"Within 7 days.","references":[1],"handoff":false}'}
            ]}}], "usageMetadata": {"totalTokenCount": 42}}

    def fake_post(url, **kwargs):
        assert url.endswith("gemini-3.1-flash-lite:generateContent")
        assert kwargs["headers"]["x-goog-api-key"] == "fake-key"
        assert kwargs["json"]["generationConfig"]["responseMimeType"] == "application/json"
        assert "Return period?" in kwargs["json"]["contents"][0]["parts"][0]["text"]
        return Response()

    monkeypatch.setattr("crm.ai.httpx.post", fake_post)
    draft, tokens = gemini_draft(config, history, evidence)
    assert draft.references == [1]
    assert draft.answer == "Within 7 days."
    assert not draft.handoff
    assert tokens == 42


def test_gemini_draft_for_telegram_conversation(config, monkeypatch):
    owner, base, workspace, *_ = user(create_app(config), "Gemini Telegram test")
    workspace_id = UUID(workspace)
    bot = TelegramBot(413, "fake-telegram-token", "test-secret" * 4)
    settings = replace(config, ai_provider="gemini", ai_api_key="fake-key",
                       ai_model="gemini-3.1-flash-lite", telegram={workspace_id: bot})
    app = create_app(settings)
    client = TestClient(app, headers={"Origin": settings.origin}, cookies=owner.cookies)
    deliveries = []

    def telegram_provider(bot_config, method, data=None):
        if method == "getMe": return {"id": bot.id, "is_bot": True}
        if method == "getWebhookInfo": return {"url": ""}
        if method == "getUpdates":
            return [{"update_id": 1, "message": {"message_id": 1, "text": "Return period?",
                    "chat": {"id": 123, "type": "private", "first_name": "Test"}}}]
        if method == "sendMessage":
            deliveries.append(data)
            return {"message_id": 2}
        raise AssertionError(method)

    class Response:
        def raise_for_status(self): pass
        def json(self):
            return {"candidates": [{"finishReason": "STOP", "content": {"parts": [
                {"text": '{"answer":"Within 7 days.","references":[1],"handoff":false}'}
            ]}}], "usageMetadata": {"totalTokenCount": 42}}

    def fake_post(url, **kwargs):
        assert "generativelanguage.googleapis.com" in url
        assert "returns.txt" in kwargs["json"]["contents"][0]["parts"][0]["text"]
        return Response()

    app.state.telegram_provider = telegram_provider
    monkeypatch.setattr("crm.ai.httpx.post", fake_post)
    store = client.get(base).json()
    assert client.put(base, json={"name": store["name"], "locale": store["locale"],
                      "chat_enabled": False, "ai_enabled": True}).status_code == 200
    post(client, base+"/integrations/telegram/connect", {}, code=200)
    doc = client.post(base+"/documents", files={"file": ("returns.txt", b"Return period is 7 days.")})
    assert doc.status_code == 202
    assert process_one(settings, workspace_id)
    assert client.patch(base+"/documents/"+doc.json()["id"], json={"published": True}).status_code == 200
    assert poll_updates(settings, workspace_id, 0, telegram_provider) == 2
    conversation = client.get(base+"/conversations").json()[0]
    detail = base+"/conversations/"+conversation["id"]
    def rate_limited(url, **kwargs):
        request = httpx.Request("POST", url)
        return httpx.Response(429, request=request, headers={"Retry-After": "60"})

    monkeypatch.setattr("crm.ai.httpx.post", rate_limited)
    limited = client.post(detail+"/drafts", json={})
    assert limited.status_code == 429
    assert limited.headers["Retry-After"] == "60"
    assert "quota exceeded" in limited.json()["detail"]
    assert len(client.get(detail).json()["messages"]) == 1
    assert deliveries == []
    monkeypatch.setattr("crm.ai.httpx.post", fake_post)
    draft = post(client, detail+"/drafts", {})
    assert draft["citations"][0]["name"] == "returns.txt"
    assert len(client.get(detail).json()["messages"]) == 1
    assert deliveries == []
    post(client, detail+"/messages", {"body": draft["body"], "request_id": str(uuid4())})
    assert send_one(settings, workspace_id, telegram_provider)
    assert deliveries == [{"chat_id": 123, "text": "Within 7 days."}]
