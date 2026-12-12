from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from psycopg import IntegrityError
from pydantic import BaseModel, Field

from .auth import ADMINS, Name, tenant
from .db import audit, scope, transaction

router = APIRouter(prefix="/api/stores/{workspace}")
Event = Literal["customer.created", "lead.created", "lead.changed", "ticket.created",
                "ticket.resolved", "chat.message", "order.created", "order.fulfilled"]
RULE = "id,name,trigger,task_title,enabled,needs_approval,delay_minutes"
RUN = "id,rule_id,customer_id,task_id,state,scheduled_at,finished_at,error"


class Rule(BaseModel):
    name: Name
    trigger: Event
    task_title: Name
    enabled: bool = True
    needs_approval: bool = False
    delay_minutes: Annotated[int, Field(ge=0, le=10080)] = 0


class Transition(BaseModel):
    action: Literal["approve", "cancel", "retry"]


def enqueue(conn, trigger, event_id, customer_id):
    conn.execute(
        """INSERT INTO workflow_runs(rule_id,event_id,customer_id,task_title,state,scheduled_at)
           SELECT id,%s,%s,task_title,CASE WHEN needs_approval THEN 'approval' ELSE 'queued' END,
                 now()+make_interval(mins=>delay_minutes)
           FROM workflow_rules WHERE trigger=%s AND enabled
           ON CONFLICT (tenant_id,rule_id,event_id) DO NOTHING""", (event_id,customer_id,trigger),
    )


def execute_one(config, workspace):
    with transaction(config.database_url) as conn:
        scope(conn,workspace)
        if not conn.execute("SELECT 1 FROM stores WHERE NOT suspended").fetchone():
            return False
        run = conn.execute(
            """SELECT id,customer_id,task_title FROM workflow_runs
               WHERE state='queued' AND scheduled_at<=now()
               ORDER BY scheduled_at,id FOR UPDATE SKIP LOCKED LIMIT 1"""
        ).fetchone()
        if not run:
            return False
        try:
            with conn.transaction():
                task = conn.execute(
                    "INSERT INTO tasks(customer_id,title) VALUES (%s,%s) RETURNING id",
                    (run["customer_id"],run["task_title"]),
                ).fetchone()
                conn.execute(
                    """UPDATE workflow_runs SET task_id=%s,state='completed',finished_at=now(),error=NULL
                       WHERE id=%s""", (task["id"],run["id"]),
                )
                audit(conn,None,"workflow.complete",run["id"])
        except IntegrityError:
            conn.execute(
                """UPDATE workflow_runs SET state='failed',finished_at=now(),
                   error='The workflow could not create its task.' WHERE id=%s""", (run["id"],),
            )
            audit(conn,None,"workflow.fail",run["id"])
        return True


@router.get("/workflows")
def workflows(request: Request, workspace: UUID):
    with tenant(request,workspace,ADMINS) as (conn,_):
        return conn.execute(f"SELECT {RULE} FROM workflow_rules ORDER BY created_at DESC,id LIMIT 100").fetchall()


def put_rule(data, request, workspace, rule_id=None):
    with tenant(request,workspace,ADMINS) as (conn,actor):
        args = (data.name,data.trigger,data.task_title,data.enabled,data.needs_approval,data.delay_minutes)
        if rule_id:
            row = conn.execute(
                f"""UPDATE workflow_rules SET name=%s,trigger=%s,task_title=%s,enabled=%s,
                    needs_approval=%s,delay_minutes=%s WHERE id=%s RETURNING {RULE}""", (*args,rule_id),
            ).fetchone()
            if not row:
                raise HTTPException(404,"Workflow not found")
        else:
            row = conn.execute(
                f"""INSERT INTO workflow_rules(name,trigger,task_title,enabled,needs_approval,delay_minutes)
                   VALUES (%s,%s,%s,%s,%s,%s) RETURNING {RULE}""", args,
            ).fetchone()
        audit(conn,actor,"workflow.update" if rule_id else "workflow.create",row["id"])
    return row


@router.post("/workflows",status_code=201)
def create(data: Rule, request: Request, workspace: UUID):
    return put_rule(data,request,workspace)


@router.put("/workflows/{rule_id}")
def update(data: Rule, request: Request, workspace: UUID, rule_id: UUID):
    return put_rule(data,request,workspace,rule_id)


@router.get("/workflow-runs")
def runs(request: Request, workspace: UUID):
    with tenant(request,workspace,ADMINS) as (conn,_):
        return conn.execute(
            f"SELECT {RUN},task_title FROM workflow_runs ORDER BY created_at DESC,id LIMIT 100"
        ).fetchall()


@router.patch("/workflow-runs/{run_id}")
def change(data: Transition, request: Request, workspace: UUID, run_id: UUID):
    rules = {"approve":({"approval"},"queued"),"cancel":({"approval","queued"},"canceled"),
             "retry":({"failed"},"queued")}
    allowed,state = rules[data.action]
    with tenant(request,workspace,ADMINS) as (conn,actor):
        row = conn.execute("SELECT state FROM workflow_runs WHERE id=%s FOR UPDATE",(run_id,)).fetchone()
        if not row:
            raise HTTPException(404,"Workflow run not found")
        if row["state"] not in allowed:
            raise HTTPException(409,"This workflow state does not permit the action")
        row = conn.execute(
            f"""UPDATE workflow_runs SET state=%s,error=NULL,
                 finished_at=CASE WHEN %s='canceled' THEN now() ELSE NULL END
                 WHERE id=%s RETURNING {RUN}""", (state,state,run_id),
        ).fetchone()
        audit(conn,actor,"workflow."+data.action,run_id)
        return row
