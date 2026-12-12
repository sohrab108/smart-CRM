from io import BytesIO
from uuid import uuid4

from fastapi.testclient import TestClient
from openpyxl import Workbook
from pypdf import PdfWriter
from pypdf.generic import (DecodedStreamObject, DictionaryObject, NameObject, NumberObject)

from crm.ai import ModelOutput
from crm.db import scope, transaction
from crm.worker import process_one
from conftest import ORIGIN, user


def post(client, path, body, code=201, **options):
    result = client.post(path, json=body, **options)
    assert result.status_code == code, result.text
    return result.json()


def pdf(text):
    writer = PdfWriter()
    page = writer.add_blank_page(width=500, height=500)
    font = DictionaryObject({NameObject("/Type"):NameObject("/Font"),
                             NameObject("/Subtype"):NameObject("/Type1"),
                             NameObject("/BaseFont"):NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"):DictionaryObject({NameObject("/F1"):writer._add_object(font)})
    })
    stream = DecodedStreamObject()
    stream.set_data(("BT /F1 12 Tf 50 400 Td (" + text + ") Tj ET").encode("ascii"))
    page[NameObject("/Contents")] = writer._add_object(stream)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def workbook(rows):
    output = BytesIO()
    book = Workbook()
    for row in rows:
        book.active.append(row)
    book.save(output)
    return output.getvalue()


def enable(client, base, *, ai=False):
    result = client.put(base, json={"name":"Demo store","locale":"en","chat_enabled":True,"ai_enabled":ai})
    assert result.status_code == 200, result.text


def visitor():
    return {"Authorization":"Bearer " + uuid4().hex + uuid4().hex}


def chat(client, base, headers):
    return post(client, base+"/chat/conversations", {"name":"Website Visitor"}, headers=headers)["id"]


def test_session_origin_and_database_role(app, config):
    client, base, workspace, email, password = user(app, "Session owner")
    assert client.get("/health").json() == {"status":"ok"}
    assert client.get("/api/me").json()["stores"][0]["tenant_id"] == workspace
    assert client.put(base, headers={"Origin":"https://other.example"}, json={}).status_code == 403
    assert client.post("/api/logout", json={}).status_code == 200
    assert client.get(base).status_code == 401
    assert client.post("/api/login", json={"email":email,"password":"wrong-secret"}).status_code == 401
    assert client.post("/api/login", json={"email":email,"password":password}).status_code == 200
    assert client.get(base).status_code == 200
    with transaction(config.database_url) as conn:
        assert conn.execute("SELECT * FROM stores").fetchall() == []
        scope(conn, workspace)
        assert len(conn.execute("SELECT * FROM stores").fetchall()) == 1
    with transaction(config.database_url) as conn:
        assert conn.execute("SELECT * FROM stores").fetchall() == []


def test_tenant_isolation_for_business_and_document_data(app, config):
    one, base, workspace, *_ = user(app, "First owner")
    two, foreign, second, *_ = user(app, "Second owner")
    live = post(one, base+"/records/customers", {"name":"Private customer"})
    post(one, base+"/products", {"sku":"PRIVATE","name":"Private item","price":"3.45","currency":"USD","stock":4})
    post(one, base+"/records/orders", {"customer_id":live["id"],"reference":"private-order","total":"3.45","currency":"USD"})
    upload = one.post(base+"/documents", files={"file":("manual.pdf",pdf("Secretpolicies ship on Monday."),"application/pdf")})
    assert upload.status_code == 202, upload.text
    doc = upload.json()["id"]
    assert process_one(config, workspace)
    assert one.patch(base+"/documents/"+doc, json={"published":True}).status_code == 200
    assert len(one.get(base+"/knowledge/search?q=Secretpolicies").json()) == 1
    enable(one, base)
    token = visitor()
    conversation = chat(one, base, token)
    for path in ("","/products","/records/customers","/records/orders","/documents","/knowledge/search?q=Secretpolicies",
                 "/conversations","/conversations/"+conversation):
        assert two.get(base+path).status_code == 404, path
    for path in ("/products","/records/customers","/records/orders","/documents",
                 "/knowledge/search?q=Secretpolicies","/conversations"):
        assert two.get(foreign+path).json() == [], path
    assert two.patch(foreign+"/documents/"+doc, json={"published":True}).status_code == 404
    assert two.get(foreign+"/conversations/"+conversation).status_code == 404
    post(two, foreign+"/records/leads", {"customer_id":live["id"],"title":"Forbidden link"}, code=422)
    with transaction(config.database_url) as conn:
        scope(conn, second)
        for table in ("chunks","documents","conversations","orders","products","customers"):
            assert conn.execute(f"SELECT count(*) AS total FROM {table}").fetchone()["total"] == 0


def test_spreadsheet_preview_partial_and_idempotent_confirmation(app):
    client, base, *_ = user(app, "Merchant")
    columns = ["Code","Title","Amount","Curr","Quantity","Maker"]
    content = workbook([columns,["A10","Kettle","32.90","USD",7,"Oak"],["B21","Invalid","-1","USD",2,"Oak"]])
    files = {"file":("products.xlsx",content,"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    mapping = '{"sku":"Code","name":"Title","price":"Amount","currency":"Curr","stock":"Quantity","brand":"Maker"}'
    assert client.post(base+"/imports/columns",files=files).json()["headers"] == columns
    preview = client.post(base+"/imports",files=files,data={"mapping_json":mapping}).json()
    assert preview["errors"][0]["row"] == 3 and not preview["confirmable"]
    post(client,base+"/imports/"+preview["id"]+"/confirm",{},code=409)
    assert client.get(base+"/products").json() == []
    preview = client.post(base+"/imports",files=files,data={"mapping_json":mapping,"allow_partial":"true"}).json()
    assert preview["confirmable"]
    for _ in range(2):
        assert post(client,base+"/imports/"+preview["id"]+"/confirm",{},code=200)["imported"] == 1
    records = client.get(base+"/products?q=A10").json()
    assert len(records) == 1 and records[0]["price"] == "32.9000" and records[0]["attributes"]["brand"] == "Oak"
    fake = client.post(base+"/imports/columns",files={"file":("fake.xlsx",b"not a workbook")})
    assert fake.status_code == 422


def test_persisted_chat_handoff_and_crm_records(app):
    client, base, *_ = user(app, "Support team")
    enable(client, base)
    token = visitor()
    conversation = chat(client,base,token)
    assert chat(client,base,token) == conversation
    guest = base+"/chat/conversations/"+conversation
    inbox = base+"/conversations/"+conversation
    payload = {"body":"Can you tell me about shipping?","request_id":str(uuid4())}
    sent = post(client,guest+"/messages",payload,headers=token)
    assert post(client,guest+"/messages",payload,headers=token)["id"] == sent["id"]
    post(client,guest+"/messages",{**payload,"body":"Different body"},code=409,headers=token)
    assert client.get(guest,headers=visitor()).status_code == 404
    assert client.get(guest).status_code == 401
    post(client,inbox+"/messages",{"body":"Private note","request_id":str(uuid4()),"internal":True})
    post(client,inbox+"/messages",{"body":"A human response","request_id":str(uuid4())})
    customer = client.get(inbox).json()["customer"]["id"]
    user_id = client.get("/api/me").json()["user"]["id"]
    assert client.patch(inbox,json={"status":"waiting","ai_paused":True,"assigned_to":user_id}).status_code == 200
    assert client.get(inbox).json()["ai_paused"]
    assert [row["sender"] for row in client.get(guest,headers=token).json()["messages"]] == ["customer","agent"]
    assert client.get(base+"/conversations?status=waiting&q=shipping").json()[0]["id"] == conversation
    post(client,inbox+"/drafts",{},code=409)
    post(client,base+"/records/leads",{"title":"Interested","customer_id":customer})
    post(client,base+"/records/tasks",{"title":"Follow up","customer_id":customer,"assigned_to":user_id})
    post(client,base+"/records/tickets",{"title":"Shipping support","customer_id":customer})
    summary = client.get(base+"/dashboard").json()["metrics"]
    for metric in ("customers","open_conversations","open_leads","open_tasks","open_tickets","inbound_messages","agent_replies"):
        assert summary[metric] == 1, metric
    assert len(client.get(base+"/customers/"+customer+"/timeline").json()["events"]) == 4


def test_source_aware_ai_draft_is_not_a_message(ai_app, config):
    client, base, workspace, *_ = user(ai_app, "AI store")
    enable(client,base,ai=True)
    result = client.post(base+"/documents",files={"file":("policy.txt",b"Shipping dispatch runs daily.")})
    assert result.status_code == 202
    assert process_one(config, workspace)
    assert client.patch(base+"/documents/"+result.json()["id"],json={"published":True}).status_code == 200
    token = visitor()
    conversation = chat(client,base,token)
    guest = base+"/chat/conversations/"+conversation
    inbox = base+"/conversations/"+conversation
    post(client,guest+"/messages",{"body":"Shipping?","request_id":str(uuid4())},headers=token)
    def fake_adapter(settings, history, evidence):
        assert history[-1]["body"] == "Shipping?"
        assert evidence[0]["name"] == "policy.txt"
        return ModelOutput(answer="Orders dispatch daily.",references=[1],handoff=False),42
    ai_app.state.draft_provider = fake_adapter
    draft = post(client,inbox+"/drafts",{})
    assert draft["citations"][0]["name"] == "policy.txt"
    assert client.get(inbox).json()["draft"]["body"] == draft["body"]
    assert len(client.get(guest,headers=token).json()["messages"]) == 1
    assert client.get(base+"/dashboard").json()["metrics"]["ai_tokens"] == 42
