ALTER TABLE conversations ADD COLUMN telegram_peer bigint, ADD COLUMN telegram_bot_id bigint;
CREATE UNIQUE INDEX telegram_conversation_peer ON conversations(tenant_id,telegram_bot_id,telegram_peer) WHERE telegram_peer IS NOT NULL;
ALTER TABLE messages ADD COLUMN delivery_state text NOT NULL DEFAULT 'local'
 CHECK (delivery_state IN ('local','queued','sending','sent','failed','unknown'));
ALTER TABLE messages ADD COLUMN telegram_message bigint;
ALTER TABLE messages ADD COLUMN send_after timestamptz;
ALTER TABLE messages ADD COLUMN send_attempts int NOT NULL DEFAULT 0;
CREATE INDEX outgoing_telegram ON messages(tenant_id,delivery_state,send_after,sequence) WHERE delivery_state IN ('queued','sending');
CREATE TABLE telegram_status (
 tenant_id uuid PRIMARY KEY REFERENCES workspaces(id), bot_id bigint,
 state text NOT NULL CHECK (state IN ('connected','error','disconnected')),
 checked_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE telegram_status ENABLE ROW LEVEL SECURITY;
ALTER TABLE telegram_status FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON telegram_status USING (tenant_id=current_tenant()) WITH CHECK (tenant_id=current_tenant());
GRANT SELECT,INSERT,UPDATE ON telegram_status TO crm_app;
