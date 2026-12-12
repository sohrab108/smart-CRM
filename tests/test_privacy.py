from conftest import user
from test_workflows import post


def test_customer_export_and_deletion(app):
    client,base,*_ = user(app,"Privacy owner")
    customer = post(client,base+"/records/customers",{"name":"Customer A","notes":"Private note"})
    customer_url = base+"/customers/"+customer["id"]
    post(client,base+"/records/leads",{"customer_id":customer["id"],"title":"Follow up"})
    response = client.get(customer_url+"/export")
    assert response.status_code == 200
    document = response.json()
    assert document["customer"]["notes"] == "Private note"
    assert document["leads"][0]["title"] == "Follow up"
    other,other_base,*_ = user(app,"Other merchant")
    assert other.get(customer_url+"/export").status_code == 404
    assert other.get(other_base+"/customers/"+customer["id"]+"/export").status_code == 404
    assert client.request("DELETE",customer_url,json={"confirmation":"DELETE"}).status_code == 200
    assert client.get(customer_url+"/export").status_code == 404
    assert client.get(base+"/records/leads").json() == []
    kept = post(client,base+"/records/customers",{"name":"Orders retained"})
    post(client,base+"/records/orders",{"customer_id":kept["id"],"reference":"Q100","total":"1.00","currency":"USD"})
    assert client.request("DELETE",base+"/customers/"+kept["id"],json={"confirmation":"DELETE"}).status_code == 409
