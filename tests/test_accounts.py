from dataclasses import replace
from uuid import uuid4

from fastapi.testclient import TestClient

from crm.account import process_email, signed_link
from crm.config import Mail
from crm.serve import create_app
from conftest import ORIGIN
from test_workflows import post


def test_email_verification_and_reset(config):
    mail = Mail("smtp.example.test",465,"example","unused","accounts@example.test","test-signing-key-"*4)
    config = replace(config,mail=mail,require_email_verification=True)
    client = TestClient(create_app(config),headers={"Origin":ORIGIN})
    address = uuid4().hex+"@example.test"
    credentials = {"email":address,"password":"initial verified password"}
    user = post(client,"/api/register",{"name":"Account owner",**credentials})
    assert user["verification_required"] and client.get("/api/me").status_code == 401
    post(client,"/api/login",credentials,code=403)
    generated = []
    def fake_smtp(settings, entry):
        assert entry["email"] == address
        _, signature = signed_link(settings,entry)
        generated.append({"account_link":str(entry["id"]),"purpose":entry["purpose"],"signature":signature})
    assert process_email(config,fake_smtp)
    verify = generated[-1]
    post(client,"/api/account/redeem",{**verify,"password":"a different password"},code=404)
    post(client,"/api/account/redeem",{**verify,"password":credentials["password"]},code=200)
    post(client,"/api/account/redeem",{**verify,"password":credentials["password"]},code=404)
    post(client,"/api/login",credentials,code=200)
    assert client.get("/api/me").status_code == 200
    assert post(client,"/api/account/links",{"email":address,"purpose":"reset"},code=202) == {"status":"requested"}
    assert process_email(config,fake_smtp)
    newpass = "the changed account password"
    post(client,"/api/account/redeem",{**generated[-1],"password":newpass},code=200)
    assert client.get("/api/me").status_code == 401
    post(client,"/api/login",credentials,code=401)
    post(client,"/api/login",{**credentials,"password":newpass},code=200)
