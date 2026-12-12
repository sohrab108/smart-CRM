ALTER TABLE documents ADD COLUMN family_id uuid NOT NULL DEFAULT gen_random_uuid(),
 ADD COLUMN version int NOT NULL DEFAULT 1 CHECK (version>=1);
CREATE UNIQUE INDEX document_family_revision ON documents(tenant_id,family_id,version);
CREATE UNIQUE INDEX document_published_revision ON documents(tenant_id,family_id) WHERE published;
CREATE TABLE document_families (
 tenant_id uuid NOT NULL DEFAULT current_tenant() REFERENCES workspaces(id),
 id uuid NOT NULL, last_version int NOT NULL CHECK (last_version>=2),
 PRIMARY KEY (tenant_id,id)
);
ALTER TABLE document_families ENABLE ROW LEVEL SECURITY;
ALTER TABLE document_families FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON document_families USING (tenant_id=current_tenant()) WITH CHECK (tenant_id=current_tenant());
GRANT SELECT, INSERT, UPDATE ON document_families TO crm_app;
