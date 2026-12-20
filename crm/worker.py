import logging
import time
from uuid import uuid4

from psycopg import OperationalError

from .account import process_email
from .config import Settings
from .db import check_runtime, scope, transaction
from .files import InvalidFile, chunk_document
from .telegram import configured_bot, poll_updates, send_one
from .workflows import execute_one

LOG = logging.getLogger("crm.worker")
TELEGRAM_OFFSETS = {}


def process_one(config, workspace):
    lease = uuid4()
    with transaction(config.database_url) as conn:
        scope(conn, workspace)
        if not conn.execute("SELECT 1 FROM stores WHERE NOT suspended").fetchone():
            return False
        job = conn.execute(
            """SELECT id,document_id,attempts FROM jobs
               WHERE state='queued' OR (state='leased' AND lease_until<=now())
               ORDER BY created_at,id FOR UPDATE SKIP LOCKED LIMIT 1"""
        ).fetchone()
        if not job:
            return False
        document_id = job["document_id"]
        if job["attempts"] >= 3:
            conn.execute("UPDATE jobs SET state='failed',lease_id=NULL,lease_until=NULL WHERE id=%s", (job["id"],))
            conn.execute("UPDATE documents SET state='failed',error='Processing retries exhausted' WHERE id=%s", (document_id,))
            return True
        conn.execute(
            """UPDATE jobs SET state='leased',attempts=attempts+1,lease_id=%s,
               lease_until=now()+interval '5 minutes' WHERE id=%s""", (lease, job["id"]),
        )
        document = conn.execute(
            "UPDATE documents SET state='processing' WHERE id=%s RETURNING content,mime", (document_id,),
        ).fetchone()
    try:
        chunks = chunk_document(document["content"], document["mime"])
        message = None
    except InvalidFile as error:
        chunks, message = [], str(error)
    except Exception:
        chunks, message = [], "The document could not be parsed. Check the file format and try again."
    with transaction(config.database_url) as conn:
        scope(conn, workspace)
        valid = conn.execute("SELECT id FROM jobs WHERE id=%s AND lease_id=%s FOR UPDATE", (job["id"], lease)).fetchone()
        if valid:
            conn.execute("DELETE FROM chunks WHERE document_id=%s", (document_id,))
            with conn.cursor() as cursor:
                cursor.executemany(
                    "INSERT INTO chunks(document_id,ordinal,source,body) VALUES (%s,%s,%s,%s)",
                    [(document_id,index,source,body) for index,(source,body) in enumerate(chunks)],
                )
            conn.execute(
                "UPDATE documents SET state=%s,error=%s WHERE id=%s",
                ("failed" if message else "ready", message, document_id),
            )
            conn.execute(
                "UPDATE jobs SET state=%s,lease_id=NULL,lease_until=NULL WHERE id=%s",
                ("failed" if message else "done", job["id"]),
            )
    return True


def run_once(config):
    with transaction(config.database_url) as conn:
        workspaces = conn.execute("SELECT id FROM workspaces ORDER BY id").fetchall()
        conn.execute("DELETE FROM sessions WHERE expires_at<=now()")
        conn.execute("DELETE FROM account_links WHERE expires_at<now()-interval '7 days'")
        conn.execute("DELETE FROM rate_windows WHERE window_start<%s", (int(time.time()) - 86400,))
    worked = process_email(config)
    for workspace in workspaces:
        worked = process_one(config, workspace["id"]) or worked
        worked = execute_one(config, workspace["id"]) or worked
        workspace_id = workspace["id"]
        bot = configured_bot(config,workspace_id)
        if bot:
            offset_key = (workspace_id,bot.id)
            offset = TELEGRAM_OFFSETS.get(offset_key,0)
            next_offset = poll_updates(config,workspace_id,offset,bot=bot)
            TELEGRAM_OFFSETS[offset_key] = next_offset
            worked = next_offset != offset or worked
            worked = send_one(config,workspace_id) or worked
    return worked


def run():
    config = Settings.from_env()
    check_runtime(config.database_url)
    while True:
        try:
            if not run_once(config):
                time.sleep(2)
        except OperationalError:
            LOG.warning("Database temporarily unavailable")
            time.sleep(5)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run()
