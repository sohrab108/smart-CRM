import hashlib
import re
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, File, HTTPException, Query, Request, UploadFile
from pydantic import BaseModel
from psycopg.errors import UniqueViolation

from .auth import ADMINS, audit, settings, tenant
from .files import InvalidFile, name_and_kind

router = APIRouter(prefix="/api/stores/{workspace}")
METADATA = "id,filename,state,published,error,created_at,family_id,version"
MEDIA = {
    ".pdf": {"application/pdf"},
    ".xlsx": {"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/zip"},
    ".csv": {"text/csv", "application/csv", "application/vnd.ms-excel", "text/plain"},
    ".txt": {"text/plain"},
    ".md": {"text/markdown", "text/plain"},
}


class Publication(BaseModel):
    published: bool


def read_upload(file, request):
    payload = file.file.read(settings(request).max_upload + 1)
    if len(payload) > settings(request).max_upload:
        raise HTTPException(413, "File exceeds the configured upload limit")
    try:
        name, kind = name_and_kind(file.filename, payload)
    except InvalidFile as error:
        raise HTTPException(422, str(error)) from None
    media = (file.content_type or "").split(";", 1)[0].strip().lower()
    if media and media != "application/octet-stream" and media not in MEDIA[kind]:
        raise HTTPException(422, "File media type does not match its extension")
    return name, kind, payload


@router.get("/documents")
def list_documents(request: Request, workspace: UUID, offset: Annotated[int, Query(ge=0, le=10000)] = 0):
    with tenant(request, workspace) as (conn, _):
        return conn.execute(
            f"SELECT {METADATA} FROM documents ORDER BY created_at DESC,id LIMIT 50 OFFSET %s", (offset,),
        ).fetchall()


def lock_family(conn, document_id):
    row = conn.execute("SELECT family_id FROM documents WHERE id=%s",(document_id,)).fetchone()
    if not row:
        raise HTTPException(404,"Document not found")
    family = row["family_id"]
    conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,1829))",(str(family),))
    return family


def save_upload(request, workspace, file, revision_of=None):
    try:
        with tenant(request, workspace, ADMINS) as (conn, actor):
            name, kind, payload = read_upload(file, request)
            values = (name,kind,payload,hashlib.sha256(payload).hexdigest())
            if revision_of:
                family = lock_family(conn,revision_of)
                if not conn.execute("SELECT 1 FROM documents WHERE id=%s",(revision_of,)).fetchone():
                    raise HTTPException(404,"Document not found")
                version = conn.execute(
                    """INSERT INTO document_families(id,last_version) VALUES (%s,2)
                       ON CONFLICT (tenant_id,id) DO UPDATE SET last_version=document_families.last_version+1
                       RETURNING last_version""",(family,),
                ).fetchone()["last_version"]
                row = conn.execute(
                    f"""INSERT INTO documents(filename,mime,content,digest,state,family_id,version)
                        VALUES (%s,%s,%s,%s,'pending',%s,%s) RETURNING {METADATA}""",
                    (*values,family,version),
                ).fetchone()
            else:
                row = conn.execute(
                    f"""INSERT INTO documents(filename,mime,content,digest,state)
                        VALUES (%s,%s,%s,%s,'pending') RETURNING {METADATA}""",values,
                ).fetchone()
            conn.execute("INSERT INTO jobs(document_id) VALUES (%s)", (row["id"],))
            audit(conn, actor, "document.upload", row["id"])
        return row
    except UniqueViolation:
        raise HTTPException(409, "This workspace already has the same file") from None


@router.post("/documents",status_code=202)
def upload_document(request: Request, workspace: UUID, file: Annotated[UploadFile,File()]):
    return save_upload(request,workspace,file)


@router.post("/documents/{document_id}/versions",status_code=202)
def upload_version(request: Request,workspace: UUID,document_id: UUID,file: Annotated[UploadFile,File()]):
    return save_upload(request,workspace,file,document_id)


@router.patch("/documents/{document_id}")
def publish(data: Publication, request: Request, workspace: UUID, document_id: UUID):
    with tenant(request, workspace, ADMINS) as (conn, actor):
        family = lock_family(conn,document_id)
        current = conn.execute("SELECT state FROM documents WHERE id=%s FOR UPDATE", (document_id,)).fetchone()
        if not current:
            raise HTTPException(404, "Document not found")
        if data.published and current["state"] != "ready":
            raise HTTPException(409, "Only processed documents can be published")
        if data.published:
            conn.execute("UPDATE documents SET published=false WHERE family_id=%s AND published AND id<>%s",
                         (family,document_id))
        row = conn.execute(
            f"UPDATE documents SET published=%s WHERE id=%s RETURNING {METADATA}", (data.published, document_id),
        ).fetchone()
        audit(conn, actor, "document.publication", document_id)
        return row


@router.post("/documents/{document_id}/retry", status_code=202)
def retry(request: Request, workspace: UUID, document_id: UUID):
    with tenant(request, workspace, ADMINS) as (conn, actor):
        job = conn.execute("SELECT id,state FROM jobs WHERE document_id=%s FOR UPDATE", (document_id,)).fetchone()
        if not job:
            raise HTTPException(404, "Document not found")
        if job["state"] not in ("done", "failed"):
            raise HTTPException(409, "Processing is already queued or running")
        conn.execute("DELETE FROM chunks WHERE document_id=%s", (document_id,))
        conn.execute("UPDATE jobs SET state='queued',attempts=0 WHERE id=%s", (job["id"],))
        conn.execute("UPDATE documents SET state='pending',error=NULL,published=false WHERE id=%s", (document_id,))
        audit(conn, actor, "document.retry", document_id)
        return {"state": "pending"}


@router.delete("/documents/{document_id}")
def delete(request: Request, workspace: UUID, document_id: UUID):
    with tenant(request, workspace, ADMINS) as (conn, actor):
        lock_family(conn,document_id)
        # Worker and deletion acquire the job lock before the document lock.
        conn.execute("SELECT id FROM jobs WHERE document_id=%s FOR UPDATE", (document_id,))
        result = conn.execute("DELETE FROM documents WHERE id=%s RETURNING id", (document_id,)).fetchone()
        if not result:
            raise HTTPException(404, "Document not found")
        audit(conn, actor, "document.delete", document_id)
        return {"deleted": True}


def retrieve(conn, query, limit=6):
    terms = sorted(set(re.findall(r"[^\W_]{2,}", query.lower())))[:16]
    if not terms:
        return []
    return conn.execute(
        """WITH term AS (SELECT websearch_to_tsquery('simple',%s) AS q)
           SELECT d.id AS document_id,d.filename,c.source,c.body,
                  ts_rank(c.search,term.q) AS rank
           FROM chunks c JOIN documents d ON d.tenant_id=c.tenant_id AND d.id=c.document_id
           CROSS JOIN term
           WHERE d.published AND d.state='ready' AND c.search @@ term.q
           ORDER BY rank DESC,c.id LIMIT %s""", (" OR ".join(terms), limit),
    ).fetchall()


@router.get("/knowledge/search")
def search(request: Request, workspace: UUID, q: Annotated[str, Query(min_length=2, max_length=400)]):
    with tenant(request, workspace) as (conn, _):
        return retrieve(conn, q)
