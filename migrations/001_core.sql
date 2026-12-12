CREATE TABLE users (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), email text NOT NULL UNIQUE, name text NOT NULL,
 password_hash text NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE sessions (
 token_hash bytea PRIMARY KEY, user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 expires_at timestamptz NOT NULL
);
CREATE INDEX sessions_by_expiry ON sessions(expires_at);
CREATE TABLE rate_windows (
 bucket text NOT NULL, window_start bigint NOT NULL, hits int NOT NULL DEFAULT 1,
 PRIMARY KEY (bucket,window_start)
);
CREATE INDEX rate_windows_by_time ON rate_windows(window_start);
CREATE TABLE workspaces (id uuid PRIMARY KEY DEFAULT gen_random_uuid());

CREATE FUNCTION current_tenant() RETURNS uuid LANGUAGE sql STABLE AS $$
 SELECT nullif(current_setting('crm.tenant_id', true),'')::uuid
$$;

CREATE TABLE stores (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (tenant_id,id),
 name text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 100),
 locale text NOT NULL DEFAULT 'en' CHECK (locale IN ('en','fa')),
 chat_enabled boolean NOT NULL DEFAULT false, suspended boolean NOT NULL DEFAULT false,
 ai_enabled boolean NOT NULL DEFAULT false,
 FOREIGN KEY (tenant_id) REFERENCES workspaces(id) ON DELETE CASCADE
);
ALTER TABLE stores ENABLE ROW LEVEL SECURITY;
ALTER TABLE stores FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON stores USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());

CREATE TABLE memberships (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (tenant_id,id),
 user_id uuid NOT NULL REFERENCES users(id), role text NOT NULL CHECK (role IN ('owner','admin','sales','support')),
 UNIQUE (tenant_id,user_id)
);
ALTER TABLE memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE memberships FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON memberships USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());

CREATE TABLE customers (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (tenant_id,id),
 name text NOT NULL, email text NOT NULL DEFAULT '', notes text NOT NULL DEFAULT ''
);
ALTER TABLE customers ENABLE ROW LEVEL SECURITY;
ALTER TABLE customers FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON customers USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());

CREATE TABLE products (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (tenant_id,id),
 sku text NOT NULL, name text NOT NULL, description text NOT NULL DEFAULT '',
 category text NOT NULL DEFAULT '', price numeric(18,4) NOT NULL CHECK (price >= 0),
 currency text NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
 stock integer NOT NULL CHECK (stock >= 0), active boolean NOT NULL DEFAULT true,
 attributes jsonb NOT NULL DEFAULT '{}', updated_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE (tenant_id,sku)
);
ALTER TABLE products ENABLE ROW LEVEL SECURITY;
ALTER TABLE products FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON products USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());

CREATE TABLE imports (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (tenant_id,id),
 filename text NOT NULL, mapping jsonb NOT NULL, preview jsonb NOT NULL, state text NOT NULL CHECK (state IN ('preview','applied')),
 applied_at timestamptz
);
ALTER TABLE imports ENABLE ROW LEVEL SECURITY;
ALTER TABLE imports FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON imports USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());

CREATE TABLE documents (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (tenant_id,id),
 filename text NOT NULL, digest text NOT NULL, mime text NOT NULL, content bytea NOT NULL,
 state text NOT NULL CHECK (state IN ('pending','processing','ready','failed')),
 error text, published boolean NOT NULL DEFAULT false,
 UNIQUE (tenant_id,digest)
);
ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE documents FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON documents USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());

CREATE TABLE chunks (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (tenant_id,id),
 document_id uuid NOT NULL, ordinal int NOT NULL, source text NOT NULL, body text NOT NULL,
 search tsvector GENERATED ALWAYS AS (to_tsvector('simple',body)) STORED,
 UNIQUE (tenant_id,document_id,ordinal),
 FOREIGN KEY (tenant_id,document_id) REFERENCES documents(tenant_id,id) ON DELETE CASCADE
);
ALTER TABLE chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE chunks FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON chunks USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());

CREATE TABLE jobs (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (tenant_id,id),
 document_id uuid NOT NULL, state text NOT NULL DEFAULT 'queued' CHECK (state IN ('queued','leased','done','failed')),
 attempts int NOT NULL DEFAULT 0, lease_until timestamptz, lease_id uuid,
 UNIQUE (tenant_id,document_id),
 FOREIGN KEY (tenant_id,document_id) REFERENCES documents(tenant_id,id) ON DELETE CASCADE
);
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE jobs FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON jobs USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());

CREATE TABLE conversations (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (tenant_id,id),
 customer_id uuid NOT NULL, visitor_hash bytea NOT NULL, channel text NOT NULL DEFAULT 'website',
 status text NOT NULL DEFAULT 'open' CHECK (status IN ('open','waiting','closed')),
 ai_paused boolean NOT NULL DEFAULT false, assigned_to uuid, updated_at timestamptz NOT NULL DEFAULT now(),
 FOREIGN KEY (tenant_id,customer_id) REFERENCES customers(tenant_id,id),
 FOREIGN KEY (tenant_id,assigned_to) REFERENCES memberships(tenant_id,user_id)
);
ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE conversations FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON conversations USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());

CREATE TABLE messages (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (tenant_id,id),
 conversation_id uuid NOT NULL, sender text NOT NULL CHECK (sender IN ('customer','agent','note')),
 body text NOT NULL CHECK (char_length(body) BETWEEN 1 AND 4000),
 request_id uuid NOT NULL, sequence bigint GENERATED ALWAYS AS IDENTITY,
 UNIQUE (tenant_id,conversation_id,request_id),
 FOREIGN KEY (tenant_id,conversation_id) REFERENCES conversations(tenant_id,id) ON DELETE CASCADE
);
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON messages USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());

CREATE TABLE leads (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (tenant_id,id),
 customer_id uuid NOT NULL, title text NOT NULL, stage text NOT NULL DEFAULT 'new' CHECK (stage IN ('new','qualified','proposal','won','lost')),
 FOREIGN KEY (tenant_id,customer_id) REFERENCES customers(tenant_id,id)
);
ALTER TABLE leads ENABLE ROW LEVEL SECURITY;
ALTER TABLE leads FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON leads USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());

CREATE TABLE tasks (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (tenant_id,id),
 customer_id uuid NOT NULL, title text NOT NULL, due_at timestamptz, completed boolean NOT NULL DEFAULT false,
 assigned_to uuid, FOREIGN KEY (tenant_id,customer_id) REFERENCES customers(tenant_id,id),
 FOREIGN KEY (tenant_id,assigned_to) REFERENCES memberships(tenant_id,user_id)
);
ALTER TABLE tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE tasks FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON tasks USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());

CREATE TABLE tickets (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (tenant_id,id),
 customer_id uuid NOT NULL, title text NOT NULL, status text NOT NULL DEFAULT 'open' CHECK (status IN ('open','in_progress','resolved')),
 priority text NOT NULL DEFAULT 'normal' CHECK (priority IN ('low','normal','high')),
 FOREIGN KEY (tenant_id,customer_id) REFERENCES customers(tenant_id,id)
);
ALTER TABLE tickets ENABLE ROW LEVEL SECURITY;
ALTER TABLE tickets FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON tickets USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());

CREATE TABLE orders (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (tenant_id,id),
 customer_id uuid NOT NULL, reference text NOT NULL, total numeric(18,4) NOT NULL CHECK (total >= 0),
 currency text NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
 status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','confirmed','fulfilled','canceled')),
 UNIQUE(tenant_id,reference), FOREIGN KEY (tenant_id,customer_id) REFERENCES customers(tenant_id,id)
);
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE orders FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON orders USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());

CREATE TABLE audit (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL DEFAULT gen_random_uuid(),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (tenant_id,id),
 actor_id uuid REFERENCES users(id), action text NOT NULL, resource_id uuid
);
ALTER TABLE audit ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON audit USING (tenant_id = current_tenant()) WITH CHECK (tenant_id = current_tenant());
CREATE INDEX tenant_customer_created ON customers(tenant_id,created_at DESC,id DESC);
CREATE INDEX inbox_by_activity ON conversations(tenant_id,updated_at DESC,id DESC);
CREATE INDEX messages_by_sequence ON messages(tenant_id,conversation_id,sequence);
CREATE INDEX knowledge_search ON chunks USING gin(search);
CREATE INDEX queue_lookup ON jobs(tenant_id,state,created_at);
CREATE INDEX audit_timeline ON audit(tenant_id,created_at DESC,id DESC);
CREATE UNIQUE INDEX one_store_per_workspace ON stores(tenant_id);

GRANT SELECT, INSERT ON users, workspaces TO crm_app;
GRANT SELECT, INSERT, DELETE ON sessions TO crm_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON rate_windows TO crm_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON stores, memberships, customers, products, imports, documents, chunks, jobs, conversations, messages, leads, tasks, tickets, orders TO crm_app;
GRANT SELECT, INSERT ON audit TO crm_app;
GRANT USAGE, SELECT ON SEQUENCE messages_sequence_seq TO crm_app;
