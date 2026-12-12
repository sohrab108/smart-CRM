from dataclasses import replace
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from crm.config import TelegramBot
from crm.serve import create_app
from crm.telegram import ProviderError, send_one
from conftest import user
from test_workflows import post


def test_authentic_telegram_ingestion_and_tracked_reply(config):
    owner, base, workspace, *_ = user(create_app(config),"Bot merchant")
    bot = TelegramBot(411,"411:isolated-telegram-test-key","test-webhook-secret-"*3)
    origin = "https://crm.example.test"
    config = replace(config,origin=origin,telegram={UUID(workspace):bot})
    application = create_app(config)
    current = {"url":""}
    sent = []
    def fake_provider(bot_config, method, data=None):
        assert bot_config == bot
        if method == "getMe":
            return {"id":bot.id,"is_bot":True}
        if method == "getWebhookInfo":
            return {**current}
        if method == "setWebhook":
            assert data["secret_token"] == bot.secret
            current["url"] = data["url"]
            return True
        if method == "sendMessage":
            sent.append(data)
            return {"message_id":56}
        if method == "deleteWebhook":
            current["url"] = ""
            return True
        raise AssertionError(method)
    application.state.telegram_provider = fake_provider
    client = TestClient(application,headers={"Origin":origin},cookies=owner.cookies)
    public = TestClient(application)
    integration = base+"/integrations/telegram"
    assert client.get(integration).json()["state"] == "disconnected"
    assert post(client,integration+"/connect",{},code=200)["state"] == "connected"
    hook = "/api/webhooks/telegram/"+workspace
    data = {"message":{"message_id":43,"text":"Hello merchant","chat":{"id":222,"type":"private","first_name":"Tara"}}}
    headers = {"X-Telegram-Bot-Api-Secret-Token":bot.secret}
    post(public,hook,data,code=403)
    assert post(public,hook,data,code=200,headers=headers)["handled"]
    assert post(public,hook,data,code=200,headers=headers)["handled"]
    rows = client.get(base+"/conversations").json()
    assert len(rows) == 1 and rows[0]["channel"] == "telegram"
    detail = base+"/conversations/"+rows[0]["id"]
    assert len(client.get(detail).json()["messages"]) == 1
    message = {"body":"Hello Tara","request_id":str(uuid4())}
    assert post(client,detail+"/messages",message)["delivery_state"] == "queued"
    assert send_one(config,UUID(workspace),fake_provider)
    assert not send_one(config,UUID(workspace),fake_provider)
    assert sent == [{"chat_id":222,"text":"Hello Tara"}]
    assert client.get(detail).json()["messages"][-1]["delivery_state"] == "sent"

    post(client,detail+"/messages",{"body":"Check delivery","request_id":str(uuid4())})
    def ambiguous(*args):
        raise ProviderError(uncertain=True)
    assert send_one(config,UUID(workspace),ambiguous)
    assert not send_one(config,UUID(workspace),ambiguous)
    assert client.get(detail).json()["messages"][-1]["delivery_state"] == "unknown"
    assert post(client,integration+"/disconnect",{},code=200)["state"] == "disconnected"
    post(client,detail+"/messages",{"body":"Offline","request_id":str(uuid4())},code=409)
