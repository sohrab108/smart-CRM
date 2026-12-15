from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Request

from .auth import tenant

router = APIRouter(prefix="/api/stores/{workspace}")


@router.get("/analytics")
def analytics(request: Request, workspace: UUID, days: Literal["7","14","30","90"] = "14"):
    period = int(days)
    with tenant(request,workspace) as (conn,_):
        series = conn.execute(
            """WITH bounds AS (
                   SELECT current_date AS end_date,current_date-(%s-1)::int AS start_date
               ), daily_messages AS (
                   SELECT created_at::date AS day,count(*) FILTER (WHERE sender='customer') AS received,
                          count(*) FILTER (WHERE sender='agent') AS replies
                   FROM messages,bounds
                   WHERE created_at>=start_date AND sender IN ('customer','agent') GROUP BY 1
               ), daily_drafts AS (
                   SELECT created_at::date AS day,count(*) FILTER (WHERE state='ready') AS drafts,
                          sum(tokens) AS tokens
                   FROM ai_drafts,bounds WHERE created_at>=start_date GROUP BY 1
               )
               SELECT timeline::date AS day,coalesce(received,0) AS received,coalesce(replies,0) AS replies,
                      coalesce(drafts,0) AS drafts,coalesce(tokens,0) AS tokens
               FROM bounds CROSS JOIN generate_series(start_date,end_date,'1 day') AS timeline
               LEFT JOIN daily_messages m ON m.day=timeline::date
               LEFT JOIN daily_drafts a ON a.day=timeline::date ORDER BY day""",(period,),
        ).fetchall()
        service = conn.execute(
            """WITH first_customer AS (
                 SELECT DISTINCT ON (conversation_id) conversation_id,sequence,created_at FROM messages
                 WHERE sender='customer' ORDER BY conversation_id,sequence
               ), started AS (
                 SELECT f.*, reply.created_at AS first_reply
                 FROM first_customer f LEFT JOIN LATERAL(
                    SELECT created_at FROM messages
                    WHERE conversation_id=f.conversation_id AND sender='agent' AND sequence>f.sequence
                    ORDER BY sequence LIMIT 1
                 ) reply ON true
                 WHERE f.created_at>=current_date-(%s-1)::int
               )
               SELECT count(*) AS started,count(first_reply) AS responded,
                 round(percentile_cont(.5) WITHIN GROUP (
                   ORDER BY greatest(0,extract(epoch FROM first_reply-created_at))
                 ) FILTER (WHERE first_reply IS NOT NULL))::int AS median_seconds
               FROM started""",(period,),
        ).fetchone()
        events = conn.execute(
            """SELECT count(*) FILTER (WHERE action='inbox.handoff') AS handoffs,
                      count(*) FILTER (WHERE action='ticket.resolved') AS tickets_resolved
               FROM audit WHERE created_at>=current_date-(%s-1)::int""",(period,),
        ).fetchone()
    return {"series":series,"service":service,"events":events}
