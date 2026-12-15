from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from psycopg import sql
from pydantic import BaseModel

from .auth import ADMINS, tenant
from .db import audit

router = APIRouter(prefix="/api/stores/{workspace}/customers")
MAX_EXPORT_ROWS = 10000
TABLES = {
    "conversations": "id,channel,status,assigned_to,created_at,updated_at",
    "orders": "id,reference,total::text,currency,status,created_at",
    "leads": "id,title,stage,created_at",
    "tasks": "id,title,due_at,assigned_to,completed,created_at",
    "tickets": "id,title,status,priority,created_at",
    "workflow_runs": "id,rule_id,task_id,state,scheduled_at,finished_at",
}


class Deletion(BaseModel):
    confirmation: Literal["DELETE"]


def customer(conn, customer_id, lock=False):
    suffix = " FOR UPDATE" if lock else ""
    row = conn.execute(
        "SELECT id,name,email,notes,created_at FROM customers WHERE id=%s" + suffix,
        (customer_id,),
    ).fetchone()
    if not row:
        raise HTTPException(404,"Customer not found")
    return row


@router.get("/{customer_id}/export")
def export_customer(request: Request, workspace: UUID, customer_id: UUID):
    with tenant(request,workspace,ADMINS) as (conn,actor):
        data = {"customer":customer(conn,customer_id)}
        for name,columns in TABLES.items():
            query = sql.SQL("SELECT {} FROM {} WHERE customer_id=%s ORDER BY created_at,id LIMIT %s").format(
                sql.SQL(columns),sql.Identifier(name),
            )
            rows = conn.execute(query,(customer_id,MAX_EXPORT_ROWS+1)).fetchall()
            if len(rows)>MAX_EXPORT_ROWS:
                raise HTTPException(413,"Customer export exceeds the interactive limit")
            data[name] = rows
        data["messages"] = conn.execute(
            """SELECT m.id,m.conversation_id,m.sender,m.body,m.created_at
               FROM messages m JOIN conversations v ON m.tenant_id=v.tenant_id AND m.conversation_id=v.id
               WHERE v.customer_id=%s ORDER BY m.sequence LIMIT %s""",(customer_id,MAX_EXPORT_ROWS+1),
        ).fetchall()
        if len(data["messages"])>MAX_EXPORT_ROWS:
            raise HTTPException(413,"Customer export exceeds the interactive limit")
        audit(conn,actor,"customer.export",customer_id)
    return JSONResponse(jsonable_encoder(data),headers={
        "Content-Disposition":f'attachment; filename="customer-{customer_id}.json"'
    })


@router.delete("/{customer_id}")
def delete_customer(data: Deletion, request: Request, workspace: UUID, customer_id: UUID):
    with tenant(request,workspace,("owner",)) as (conn,actor):
        customer(conn,customer_id,lock=True)
        if conn.execute("SELECT 1 FROM orders WHERE customer_id=%s LIMIT 1",(customer_id,)).fetchone():
            raise HTTPException(409,"This customer has order records. Follow your financial retention policy before deleting.")
        for name in ("workflow_runs","tasks","tickets","leads","conversations","customers"):
            field = "id" if name == "customers" else "customer_id"
            query = sql.SQL("DELETE FROM {} WHERE {}=%s").format(sql.Identifier(name),sql.Identifier(field))
            conn.execute(query,(customer_id,))
        audit(conn,actor,"customer.delete",customer_id)
    return {"deleted":True}
