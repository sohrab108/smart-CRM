CREATE TABLE invitations (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(), created_at timestamptz NOT NULL DEFAULT now(),
 email text NOT NULL, role text NOT NULL CHECK (role IN ('admin','sales','support')),
 token_hash bytea NOT NULL, expires_at timestamptz NOT NULL,
 state text NOT NULL DEFAULT 'pending' CHECK (state IN ('pending','accepted','revoked')),
 PRIMARY KEY (tenant_id,id), UNIQUE (tenant_id,token_hash)
);
ALTER TABLE invitations ENABLE ROW LEVEL SECURITY;
ALTER TABLE invitations FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON invitations USING (tenant_id=current_tenant()) WITH CHECK (tenant_id=current_tenant());
CREATE INDEX invite_by_email ON invitations(tenant_id,email);
GRANT SELECT, INSERT, UPDATE ON invitations TO crm_app;
