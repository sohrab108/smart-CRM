from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field, StringConstraints, ValidationError
from psycopg import sql
from psycopg.errors import ForeignKeyViolation, UniqueViolation

from .auth import ALL, SALES, SUPPORT, Name, tenant
from .db import audit
from .workflows import enqueue

router = APIRouter(prefix="/api/stores/{workspace}")
Kind = Literal["customers", "leads", "tasks", "tickets", "orders"]
TicketStatus = Literal["open", "in_progress", "resolved"]


class Customer(BaseModel):
    name: Name
    email: Annotated[str, StringConstraints(strip_whitespace=True, max_length=254)] = ""
    notes: Annotated[str, StringConstraints(max_length=4000)] = ""


class Lead(BaseModel):
    customer_id: UUID
    title: Name
    stage: Literal["new", "qualified", "proposal", "won", "lost"] = "new"


class Task(BaseModel):
    customer_id: UUID
    title: Name
    due_at: datetime | None = None
    assigned_to: UUID | None = None
    completed: bool = False


class Ticket(BaseModel):
    customer_id: UUID
    title: Name
    status: TicketStatus = "open"
    priority: Literal["low", "normal", "high"] = "normal"


class Order(BaseModel):
    customer_id: UUID
    reference: Name
    total: Annotated[Decimal, Field(ge=0, max_digits=18, decimal_places=4)]
    currency: Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z]{3}$")]
    status: Literal["pending", "confirmed", "fulfilled", "canceled"] = "pending"


MODELS = {"customers": Customer, "leads": Lead, "tasks": Task, "tickets": Ticket, "orders": Order}
ROLES = {"customers": ALL, "leads": SALES, "tasks": ALL, "tickets": SUPPORT, "orders": SALES}


def validate(kind, raw):
    try:
        return MODELS[kind].model_validate(raw).model_dump()
    except ValidationError as error:
        raise HTTPException(422, "Invalid fields: " + ", ".join(
            ".".join(str(part) for part in item["loc"]) for item in error.errors()
        )) from None


def serialize(kind, row):
    if kind == "orders" and row:
        row["total"] = str(row["total"])
    return row


def save_record(kind, raw, request, workspace, record_id=None):
    data = validate(kind, raw)
    table = sql.Identifier(kind)
    columns = [sql.Identifier(field) for field in data]
    fields = sql.SQL(",").join([sql.Identifier("id"), sql.Identifier("created_at"), *columns])
    values = tuple(data.values())
    if record_id:
        assignments = sql.SQL(",").join(sql.SQL("{}=%s").format(field) for field in columns)
        query = sql.SQL("UPDATE {} SET {} WHERE id=%s RETURNING {}").format(table, assignments, fields)
        values += (record_id,)
    else:
        placeholders = sql.SQL(",").join(sql.Placeholder() for _ in columns)
        query = sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING {}").format(
            table, sql.SQL(",").join(columns), placeholders, fields,
        )
    try:
        with tenant(request, workspace, ROLES[kind]) as (conn, actor):
            previous = None
            tracked = {"leads": "stage", "tickets": "status", "orders": "status"}
            if record_id and kind in tracked:
                previous = conn.execute(
                    sql.SQL("SELECT {} AS step FROM {} WHERE id=%s FOR UPDATE").format(
                        sql.Identifier(tracked[kind]), table
                    ), (record_id,),
                ).fetchone()
            row = conn.execute(query, values).fetchone()
            if not row:
                raise HTTPException(404, "Record not found")
            audit(conn, actor, kind + (".update" if record_id else ".create"), row["id"])
            triggers = {"customers":"customer.created","leads":"lead.created",
                        "tickets":"ticket.created","orders":"order.created"}
            if not record_id and kind in triggers:
                enqueue(conn,triggers[kind],row["id"],row.get("customer_id",row["id"]))
            changed = {"leads":"lead.changed","tickets":"ticket.resolved","orders":"order.fulfilled"}
            terminal = {"tickets":"resolved","orders":"fulfilled"}
            if previous and previous["step"] != row[tracked[kind]]:
                if kind == "leads" or row[tracked[kind]] == terminal.get(kind):
                    event_id = audit(conn,actor,changed[kind],row["id"])
                    enqueue(conn,changed[kind],event_id,row["customer_id"])
            return serialize(kind, row)
    except ForeignKeyViolation:
        raise HTTPException(422, "Customer or assignee does not belong to this workspace") from None
    except UniqueViolation:
        raise HTTPException(409, "A record with that reference already exists") from None


@router.get("/records/{kind}")
def list_records(kind: Kind, request: Request, workspace: UUID,
                 q: Annotated[str, Query(max_length=200)] = "",
                 offset: Annotated[int, Query(ge=0, le=10000)] = 0):
    name = sql.Identifier({"customers":"name", "orders":"reference"}.get(kind, "title"))
    fields = sql.SQL(",").join(sql.Identifier(field) for field in ("id", "created_at", *MODELS[kind].model_fields))
    query = sql.SQL(
        "SELECT {} FROM {} WHERE (%s='' OR position(lower(%s) in lower({}))>0) "
        "ORDER BY created_at DESC,id DESC LIMIT 50 OFFSET %s"
    ).format(fields, sql.Identifier(kind), name)
    with tenant(request, workspace) as (conn, _):
        return [serialize(kind,row) for row in conn.execute(query, (q,q,offset)).fetchall()]


@router.post("/records/{kind}", status_code=201)
def create_record(kind: Kind, data: dict, request: Request, workspace: UUID):
    return save_record(kind, data, request, workspace)


@router.put("/records/{kind}/{record_id}")
def update_record(kind: Kind, data: dict, request: Request, workspace: UUID, record_id: UUID):
    return save_record(kind, data, request, workspace, record_id)


@router.get("/customers/{customer_id}/timeline")
def timeline(request: Request, workspace: UUID, customer_id: UUID):
    with tenant(request, workspace) as (conn, _):
        customer = conn.execute("SELECT id,name,email,notes FROM customers WHERE id=%s", (customer_id,)).fetchone()
        if not customer:
            raise HTTPException(404, "Customer not found")
        sources = (("conversations","channel"),("leads","title"),("tickets","title"),
                   ("tasks","title"),("orders","reference"))
        query = sql.SQL(" UNION ALL ").join(sql.SQL(
            "SELECT {} AS kind,id,{} AS label,created_at FROM {} WHERE customer_id=%s"
        ).format(sql.Literal(table),sql.Identifier(label),sql.Identifier(table)) for table,label in sources)
        events = conn.execute(query + sql.SQL(" ORDER BY created_at DESC,id LIMIT 100"),
                              [customer_id] * len(sources)).fetchall()
        return {"customer": customer, "events": events}


@router.get("/dashboard")
def overview(request: Request, workspace: UUID):
    with tenant(request, workspace) as (conn, _):
        metrics = conn.execute(
            """SELECT
               (SELECT count(*) FROM customers) AS customers,
               (SELECT count(*) FROM conversations WHERE status<>'closed') AS open_conversations,
               (SELECT count(*) FROM leads WHERE stage NOT IN ('won','lost')) AS open_leads,
               (SELECT count(*) FROM tickets WHERE status<>'resolved') AS open_tickets,
               (SELECT count(*) FROM tasks WHERE NOT completed) AS open_tasks,
               (SELECT count(*) FROM products WHERE active) AS active_products,
               (SELECT count(*) FROM messages WHERE sender='customer') AS inbound_messages,
               (SELECT count(*) FROM messages WHERE sender='agent') AS agent_replies,
               (SELECT count(*) FROM ai_drafts WHERE state='ready') AS ai_drafts,
               (SELECT coalesce(sum(tokens),0) FROM ai_drafts) AS ai_tokens"""
        ).fetchone()
        pipeline = conn.execute("SELECT stage,count(*) AS count FROM leads GROUP BY stage ORDER BY stage").fetchall()
        orders = conn.execute(
            """SELECT currency, count(*) AS orders, sum(total)::text AS total
               FROM orders WHERE status IN ('confirmed','fulfilled') GROUP BY currency ORDER BY currency"""
        ).fetchall()
        return {"metrics": metrics, "pipeline": pipeline, "order_totals": orders}


@router.get("/audit")
def audit_history(request: Request, workspace: UUID):
    with tenant(request, workspace, ("owner", "admin")) as (conn, _):
        return conn.execute(
            "SELECT action,resource_id,actor_id,created_at FROM audit ORDER BY created_at DESC,id LIMIT 100"
        ).fetchall()
