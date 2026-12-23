CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE telegram_credentials (
 tenant_id uuid PRIMARY KEY REFERENCES workspaces(id) ON DELETE CASCADE,
 bot_id bigint NOT NULL UNIQUE CHECK (bot_id > 0),
 token_ciphertext bytea NOT NULL,
 secret_ciphertext bytea NOT NULL,
 username text NOT NULL DEFAULT '',
 updated_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE telegram_credentials ENABLE ROW LEVEL SECURITY;
ALTER TABLE telegram_credentials FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON telegram_credentials USING (tenant_id=current_tenant()) WITH CHECK (tenant_id=current_tenant());
GRANT SELECT,INSERT,UPDATE ON telegram_credentials TO crm_app;
