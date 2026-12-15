from uuid import uuid4

from conftest import user
from test_workflows import chat, enable, post, visitor


def test_activity_reporting_uses_persisted_events(app):
    client, base, *_ = user(app,"Analytics owner")
    enable(client,base)
    token = visitor()
    conversation = chat(client,base,token)
    guest = base+"/chat/conversations/"+conversation
    agent = base+"/conversations/"+conversation
    post(client,guest+"/messages",{"body":"Analytics inquiry","request_id":str(uuid4())},headers=token)
    post(client,agent+"/messages",{"body":"Answer","request_id":str(uuid4())})
    client.patch(agent,json={"ai_paused":True,"status":"waiting"}).raise_for_status()
    report = client.get(base+"/analytics?days=7").json()
    assert len(report["series"])==7
    assert report["series"][-1]["received"]==1 and report["series"][-1]["replies"]==1
    assert report["events"]["handoffs"]==1
    assert report["service"]["started"]==1 and report["service"]["responded"]==1
    assert report["service"]["median_seconds"]>=0
