import os
import subprocess
import sys
import time

from conftest import user


def test_document_processes_in_independent_worker(app, config):
    client,base,*_ = user(app,"Worker owner")
    result = client.post(base+"/documents",files={"file":("dispatch.txt",b"Parcel dispatch cutoff is noon.")})
    assert result.status_code == 202
    doc_id = result.json()["id"]
    env = {
        **os.environ, "DATABASE_URL":config.database_url, "APP_ORIGIN":"http://127.0.0.1:8000",
        "APP_INSECURE_LOCAL":"1", "REQUIRE_EMAIL_VERIFICATION":"0",
        "SMTP_HOST":"", "OPENAI_API_KEY":"", "TELEGRAM_BOTS_JSON":"{}",
    }
    for key in ("MIGRATION_DATABASE_URL","POSTGRES_ADMIN_URL","CRM_APP_PASSWORD"):
        env.pop(key,None)
    worker = subprocess.Popen([sys.executable,"-m","crm.worker"],env=env)
    try:
        until = time.monotonic()+12
        while time.monotonic()<until:
            assert worker.poll() is None, "Worker stopped during processing"
            documents = client.get(base+"/documents").json()
            state = next(doc["state"] for doc in documents if doc["id"]==doc_id)
            if state in ("ready","failed"):
                break
            time.sleep(0.15)
        assert state == "ready"
    finally:
        worker.terminate()
        worker.wait(timeout=8)
    assert client.patch(base+"/documents/"+doc_id,json={"published":True}).status_code == 200
    assert client.get(base+"/knowledge/search?q=parcel").json()[0]["document_id"] == doc_id
