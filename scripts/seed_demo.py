"""Load synthetic Charm Land product and knowledge fixtures into the configured Telegram workspace."""
import hashlib
import json
import time
from pathlib import Path

from crm.catalog import Product, args
from crm.config import Settings
from crm.db import audit, scope, transaction
from crm.worker import process_one


def main():
    settings = Settings.from_env()
    if len(settings.telegram) != 1:
        raise RuntimeError("Exactly one configured Telegram workspace is required")
    workspace = next(iter(settings.telegram))
    demo = Path(__file__).resolve().parents[1] / "demo" / "charm-land"
    products = [Product.model_validate(row) for row in json.loads((demo / "products.json").read_text(encoding="utf-8"))]
    documents = []
    with transaction(settings.database_url) as conn:
        scope(conn, workspace)
        if not conn.execute("SELECT 1 FROM telegram_status WHERE state='connected'").fetchone():
            raise RuntimeError("The Telegram workspace must be connected")
        for product in products:
            row = conn.execute(
                """INSERT INTO products(sku,name,description,category,price,currency,stock,active,attributes)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (tenant_id,sku) DO NOTHING RETURNING id""",
                args(product),
            ).fetchone()
            if row:
                audit(conn, None, "product.create", row["id"])
        for path in sorted(demo.glob("*.txt")):
            content = path.read_bytes()
            digest = hashlib.sha256(content).hexdigest()
            row = conn.execute(
                """INSERT INTO documents(filename,mime,content,digest,state)
                   VALUES (%s,'.txt',%s,%s,'pending') ON CONFLICT (tenant_id,digest) DO NOTHING RETURNING id""",
                ("charm-demo-" + path.name, content, digest),
            ).fetchone()
            if row:
                conn.execute("INSERT INTO jobs(document_id) VALUES (%s)", (row["id"],))
                audit(conn, None, "document.upload", row["id"])
                documents.append(row["id"])
            else:
                existing = conn.execute("SELECT id FROM documents WHERE digest=%s", (digest,)).fetchone()
                if existing:
                    documents.append(existing["id"])

    for _ in range(60):
        with transaction(settings.database_url) as conn:
            scope(conn, workspace)
            rows = conn.execute("SELECT id,state FROM documents WHERE id=ANY(%s)", (documents,)).fetchall()
        if len(rows) == len(documents) and all(row["state"] == "ready" for row in rows):
            break
        if any(row["state"] == "failed" for row in rows):
            raise RuntimeError("A demo knowledge document failed processing")
        if not process_one(settings, workspace):
            time.sleep(1)
    else:
        raise RuntimeError("Demo documents are still processing")
    with transaction(settings.database_url) as conn:
        scope(conn, workspace)
        for document_id in documents:
            changed = conn.execute(
                "UPDATE documents SET published=true WHERE id=%s AND state='ready' AND NOT published RETURNING id",
                (document_id,),
            ).fetchone()
            if changed:
                audit(conn, None, "document.publication", document_id)
        count = conn.execute("SELECT count(*) AS total FROM products WHERE sku=ANY(%s)", ([item.sku for item in products],)).fetchone()
        published = conn.execute("SELECT count(*) AS total FROM documents WHERE id=ANY(%s) AND published", (documents,)).fetchone()
    print(f"Demo products: {count['total']}; published knowledge files: {published['total']}")


if __name__ == "__main__":
    main()
