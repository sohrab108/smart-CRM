ALTER TABLE users ADD COLUMN verified_at timestamptz;
CREATE TABLE account_links (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 purpose text NOT NULL CHECK (purpose IN ('verify','reset')),
 expires_at timestamptz NOT NULL, consumed_at timestamptz,
 mail_state text NOT NULL DEFAULT 'queued' CHECK (mail_state IN ('queued','leased','sent','failed')),
 mail_attempts int NOT NULL DEFAULT 0, due_at timestamptz NOT NULL DEFAULT now(), lease_id uuid
);
CREATE INDEX account_mail_due ON account_links(mail_state,due_at);
CREATE INDEX account_links_by_user ON account_links(user_id,purpose,expires_at);
GRANT SELECT,INSERT,UPDATE,DELETE ON account_links TO crm_app;
GRANT UPDATE (password_hash,verified_at) ON users TO crm_app;
