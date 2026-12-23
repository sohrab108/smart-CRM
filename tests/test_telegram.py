from dataclasses import replace
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from crm.config import TelegramBot
from crm.serve import create_app
from crm.telegram import ProviderError, poll_updates, send_one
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


def test_local_polling_and_reply(config):
    owner, base, workspace, *_ = user(create_app(config),"Local bot merchant")
    workspace_id = UUID(workspace)
    bot = TelegramBot(412,"412:isolated-telegram-test-key","local-webhook-secret-"*3)
    local = replace(config,telegram={workspace_id:bot})
    app = create_app(local)
    update = {"update_id":10,"message":{"message_id":44,"text":"Local question","chat":{"id":223,"type":"private","first_name":"Sam"}}}
    sent = []
    def fake(bot_config, method, data=None):
        assert bot_config == bot
        if method == "getMe": return {"id":bot.id,"is_bot":True}
        if method == "getWebhookInfo": return {"url":""}
        if method == "getUpdates": return [update] if data["offset"] <= 10 else []
        if method == "sendMessage":
            sent.append(data)
            return {"message_id":57}
        raise AssertionError(method)
    app.state.telegram_provider = fake
    client = TestClient(app,headers={"Origin":local.origin},cookies=owner.cookies)
    path = base+"/integrations/telegram"
    assert client.get(path).json()["ready"]
    assert post(client,path+"/connect",{},code=200)["state"] == "connected"
    assert poll_updates(local,workspace_id,0,fake) == 11
    assert poll_updates(local,workspace_id,0,fake) == 11
    assert poll_updates(local,workspace_id,11,fake) == 11
    rows = client.get(base+"/conversations").json()
    assert len(rows) == 1 and rows[0]["channel"] == "telegram"
    detail = base+"/conversations/"+rows[0]["id"]
    assert len(client.get(detail).json()["messages"]) == 1
    post(client,detail+"/messages",{"body":"Hello Sam","request_id":str(uuid4())})
    assert send_one(local,workspace_id,fake)
    assert sent == [{"chat_id":223,"text":"Hello Sam"}]


def test_workspace_token_setup_encrypted_and_polled(config, monkeypatch):
    from crm.db import scope, transaction
    from crm.telegram import configured_bot
    from crm import worker

    config = replace(config,telegram_token_key="a"*64)
    app = create_app(config)
    owner, base, workspace, *_ = user(app,"Panel merchant")
    other, other_base, other_workspace, *_ = user(app,"Other merchant")
    workspace_id = UUID(workspace)
    token = "413:synthetic-panel-telegram-token"
    calls = []
    update = {"update_id":17,"message":{"message_id":44,"text":"Panel question","chat":{"id":225,"type":"private","first_name":"Sam"}}}

    def fake(bot, method, data=None):
        assert bot.id == 413 and bot.token == token
        calls.append(method)
        if method == "getMe": return {"id":413,"is_bot":True,"username":"synthetic_test_bot"}
        if method == "getWebhookInfo": return {"url":""}
        if method == "getUpdates": return [update] if data["offset"] <= 17 else []
        if method == "sendMessage":
            assert data == {"chat_id":225,"text":"Panel reply"}
            return {"message_id":58}
        if method == "deleteWebhook": return True
        raise AssertionError(method)

    app.state.telegram_provider = fake
    path = base+"/integrations/telegram"
    assert owner.get(path).json()["can_configure"]
    assert owner.get(path).json()["state"] == "unconfigured"
    post(owner,path+"/connect",{"token":"bad"},code=422)
    assert not calls
    post(other,path+"/connect",{"token":token},code=404)
    assert not calls
    assert post(owner,path+"/connect",{"token":token},code=200)["state"] == "connected"
    status = owner.get(path).json()
    assert status["username"] == "synthetic_test_bot"
    assert token not in str(status) and "token" not in status and "secret" not in status
    assert other.get(other_base+"/integrations/telegram").json()["state"] == "unconfigured"
    post(other,other_base+"/integrations/telegram/connect",{"token":token},code=409)
    with transaction(config.database_url) as conn:
        scope(conn,workspace_id)
        row = conn.execute("SELECT token_ciphertext,secret_ciphertext FROM telegram_credentials").fetchone()
        assert token.encode() not in bytes(row["token_ciphertext"])
        assert len(row["secret_ciphertext"]) > 32
        scope(conn,UUID(other_workspace))
        assert not conn.execute("SELECT 1 FROM telegram_credentials").fetchone()
    bot = configured_bot(config,workspace_id)
    assert bot.token == token and len(bot.secret) >= 32
    assert configured_bot(replace(config,telegram_token_key="b"*64),workspace_id) is None
    # Exercise worker discovery: this workspace is intentionally absent from config.telegram.
    monkeypatch.setattr(worker,"TELEGRAM_OFFSETS",{})
    monkeypatch.setattr(worker,"process_email",lambda *_: False)
    monkeypatch.setattr(worker,"process_one",lambda *_: False)
    monkeypatch.setattr(worker,"execute_one",lambda *_: False)
    monkeypatch.setattr(worker,"poll_updates",lambda cfg,wid,offset,bot=None:
                        poll_updates(cfg,wid,offset,fake,bot=bot) if wid == workspace_id else offset)
    monkeypatch.setattr(worker,"send_one",lambda cfg,wid:
                        send_one(cfg,wid,fake) if wid == workspace_id else False)
    assert workspace_id not in config.telegram
    assert worker.run_once(config)
    assert worker.TELEGRAM_OFFSETS[(workspace_id,413)] == 18
    assert poll_updates(config,workspace_id,0,fake) == 18
    rows = owner.get(base+"/conversations").json()
    assert len(rows) == 1 and rows[0]["channel"] == "telegram"
    assert other.get(other_base+"/conversations").json() == []
    detail = base+"/conversations/"+rows[0]["id"]
    assert len(owner.get(detail).json()["messages"]) == 1
    post(owner,detail+"/messages",{"body":"Panel reply","request_id":str(uuid4())})
    assert worker.run_once(config)
    assert owner.get(detail).json()["messages"][-1]["delivery_state"] == "sent"
    assert post(owner,path+"/disconnect",{},code=200)["state"] == "disconnected"
    assert poll_updates(config,workspace_id,18,fake) == 18
    assert post(owner,path+"/connect",{},code=200)["state"] == "connected"
