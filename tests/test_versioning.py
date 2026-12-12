from crm.worker import process_one
from conftest import user


def test_knowledge_version_publication_switch_and_revision_history(app, config):
    client,base,workspace,*_ = user(app,"Knowledge owner")
    docs = base+"/documents"
    first = client.post(docs,files={"file":("policy.txt",b"Returns window lastyear is ten days.")})
    assert first.status_code == 202, first.text
    older = first.json()
    first_url = docs+"/"+older["id"]
    assert process_one(config,workspace)
    assert client.patch(first_url,json={"published":True}).status_code == 200
    update = client.post(first_url+"/versions",files={"file":("policy.txt",b"Returns window revised is fifteen days.")})
    assert update.status_code == 202, update.text
    newer = update.json()
    assert newer["family_id"] == older["family_id"] and newer["version"] == 2
    assert process_one(config,workspace)
    assert client.get(base+"/knowledge/search?q=lastyear").json()
    assert not client.get(base+"/knowledge/search?q=revised").json()
    next_url = docs+"/"+newer["id"]
    assert client.patch(next_url,json={"published":True}).status_code == 200
    assert not client.get(base+"/knowledge/search?q=lastyear").json()
    assert client.get(base+"/knowledge/search?q=revised").json()[0]["document_id"] == newer["id"]
    assert client.request("DELETE",next_url,json={}).status_code == 200
    third = client.post(first_url+"/versions",files={"file":("policy.txt",b"Returns now have a policy exception.")})
    assert third.json()["version"] == 3
