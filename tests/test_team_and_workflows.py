from uuid import uuid4

from fastapi.testclient import TestClient

from crm.workflows import execute_one
from conftest import ORIGIN, user
from test_workflows import post


def test_team_invites_are_email_bound_one_time_and_role_scoped(app):
    owner, base, workspace, *_ = user(app,"Owner")
    member = TestClient(app,headers={"Origin":ORIGIN})
    address = uuid4().hex + "@example.test"
    invite = post(owner,base+"/invites",{"email":address,"role":"support"})
    token = invite["url"].split(".")[-1]
    assert owner.post(base+"/invites/accept",json={"token":token}).status_code == 404
    info = post(member,"/api/register",{"email":address,"name":"Support","password":"a long member password"})
    assert member.get(base).status_code == 404
    assert post(member,base+"/invites/accept",{"token":token},code=200)["tenant_id"] == workspace
    assert member.get(base).status_code == 200
    assert member.get("/api/me").json()["stores"][0]["role"] == "support"
    assert member.post(base+"/invites/accept",json={"token":token}).status_code == 404
    assert member.post(base+"/products",json={"name":"Item","sku":"UNAUTHORIZED","price":"1","currency":"USD","stock":3}).status_code == 403
    assert member.get(base+"/audit").status_code == 403
    assert owner.request("DELETE",base+"/members/"+info["id"],json={}).status_code == 200
    assert member.get(base).status_code == 404


def test_workflow_approval_retry_idempotency_and_cancellation(app, config):
    client, base, workspace, *_ = user(app,"Workflow owner")
    rule = post(client,base+"/workflows",{
        "name":"Follow up leads","trigger":"lead.created","task_title":"Call customer","needs_approval":True
    })
    customer = post(client,base+"/records/customers",{"name":"Interested customer"})
    for title in ("First lead","Second lead"):
        post(client,base+"/records/leads",{"customer_id":customer["id"],"title":title})
    runs = client.get(base+"/workflow-runs").json()
    assert len(runs) == 2 and all(row["state"]=="approval" for row in runs)
    assert not execute_one(config,workspace)
    first,second = [base+"/workflow-runs/"+row["id"] for row in runs]
    assert client.patch(first,json={"action":"approve"}).json()["state"] == "queued"
    assert client.patch(first,json={"action":"approve"}).status_code == 409
    assert client.patch(second,json={"action":"cancel"}).json()["state"] == "canceled"
    assert execute_one(config,workspace)
    assert not execute_one(config,workspace)
    tasks = client.get(base+"/records/tasks").json()
    assert len(tasks)==1 and tasks[0]["title"]=="Call customer"
    assert {row["state"] for row in client.get(base+"/workflow-runs").json()} == {"completed","canceled"}
    rule.update(enabled=False)
    assert client.put(base+"/workflows/"+rule["id"],json=rule).status_code == 200
    post(client,base+"/records/leads",{"customer_id":customer["id"],"title":"Third lead"})
    assert len(client.get(base+"/workflow-runs").json()) == 2
