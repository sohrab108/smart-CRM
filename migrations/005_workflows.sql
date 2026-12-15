CREATE TABLE workflow_rules (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(), created_at timestamptz NOT NULL DEFAULT now(),
 name text NOT NULL, trigger text NOT NULL CHECK (trigger IN ('customer.created','lead.created','lead.changed','ticket.created','ticket.resolved','chat.message','order.created','order.fulfilled')),
 task_title text NOT NULL, enabled boolean NOT NULL DEFAULT true, needs_approval boolean NOT NULL,
 delay_minutes int NOT NULL CHECK (delay_minutes BETWEEN 0 AND 10080),
 PRIMARY KEY (tenant_id,id)
);
CREATE TABLE workflow_runs (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(), created_at timestamptz NOT NULL DEFAULT now(),
 rule_id uuid NOT NULL, event_id uuid NOT NULL, customer_id uuid NOT NULL,
 task_title text NOT NULL, task_id uuid,
 state text NOT NULL CHECK (state IN ('approval','queued','completed','failed','canceled')),
 scheduled_at timestamptz NOT NULL, finished_at timestamptz, error text,
 PRIMARY KEY (tenant_id,id), UNIQUE (tenant_id,rule_id,event_id),
 FOREIGN KEY (tenant_id,rule_id) REFERENCES workflow_rules(tenant_id,id),
 FOREIGN KEY (tenant_id,customer_id) REFERENCES customers(tenant_id,id),
 FOREIGN KEY (tenant_id,task_id) REFERENCES tasks(tenant_id,id)
);
ALTER TABLE workflow_rules ENABLE ROW LEVEL SECURITY;
ALTER TABLE workflow_rules FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON workflow_rules USING (tenant_id=current_tenant()) WITH CHECK (tenant_id=current_tenant());
ALTER TABLE workflow_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE workflow_runs FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON workflow_runs USING (tenant_id=current_tenant()) WITH CHECK (tenant_id=current_tenant());
CREATE INDEX workflow_due ON workflow_runs(tenant_id,state,scheduled_at,id);
CREATE INDEX workflow_matching ON workflow_rules(tenant_id,trigger) WHERE enabled;
GRANT SELECT, INSERT, UPDATE ON workflow_rules,workflow_runs TO crm_app;
