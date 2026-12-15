# Progress

The local core is implemented at the requested D: path. Nine SQL migrations cover PostgreSQL tenant isolation, account lifecycle, knowledge and catalog, web and Telegram messaging, basic CRM, workflows and privacy. The browser frontend supports English and Persian, dark mode, and mobile chat. Real activity reports use stored messages and audit events.

## Latest verification

- PostgreSQL 18 native migrations and health check passed.
- The full suite passed 15 tests, including Edge and a separate worker process.
- Runtime requirements audit reported no known vulnerabilities.
- Native backup and restore passed against a fresh disposable database. The restored migration ledger had nine entries and forced RLS was intact.
- Docker Compose built and ran the API, worker, migrations, and PostgreSQL. The container rehearsal passed registration, upload, publication, and search on port 18080 using the public mirror of the official Python image.

## Resume order

1. Review FEATURE_MATRIX.md and use the staging checklist in DEPLOYMENT.md.
2. Configure SMTP, OpenAI and Telegram in an isolated staging workspace. Run live provider acceptance checks before enabling them for merchants.
3. Select an embedding provider and enable pgvector in a pinned PostgreSQL build. Add explicit merchant consent before sending document text to an embedding provider. Add per-tenant embedding versioning and regression tests before enabling semantic retrieval.
4. Implement a tenant-scoped commerce connector with signed callback checks and idempotent order and stock synchronization.
5. Complete messaging providers and the business areas recorded in the feature matrix. Update the matrix with the implementation, UI, external prerequisites, and tests.
