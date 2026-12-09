CREATE UNIQUE INDEX workspace_visitor ON conversations(tenant_id,visitor_hash);
CREATE INDEX customers_by_name ON customers(tenant_id,name);
CREATE TABLE ai_drafts (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(), created_at timestamptz NOT NULL DEFAULT now(),
 conversation_id uuid NOT NULL, actor_id uuid NOT NULL REFERENCES users(id),
 state text NOT NULL CHECK (state IN ('pending','ready','failed','stale')),
 model text NOT NULL, body text, citations jsonb, tokens integer CHECK (tokens>=0), handoff boolean,
 PRIMARY KEY (tenant_id,id),
 FOREIGN KEY (tenant_id,conversation_id) REFERENCES conversations(tenant_id,id) ON DELETE CASCADE
);
ALTER TABLE ai_drafts ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_drafts FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON ai_drafts USING (tenant_id=current_tenant()) WITH CHECK (tenant_id=current_tenant());
CREATE INDEX ai_drafts_daily ON ai_drafts(tenant_id,created_at);
GRANT SELECT, INSERT, UPDATE ON ai_drafts TO crm_app;
