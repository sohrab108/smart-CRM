# Smart CRM

Start with docs/MASTER_SPEC.md, docs/FEATURE_MATRIX.md, and docs/PROGRESS.md. The project is a modular FastAPI and PostgreSQL application with a same-origin browser client and a separate durable-job worker. SQL migrations are append-only. Every tenant operation uses a transaction-scoped tenant setting and a restricted PostgreSQL role. Verify membership before applying a merchant tenant scope. Keep public chat operations separate and bind them to a per-visitor capability. Never put secrets, provider payloads, or customer messages in application logs.

Run `python -m pytest -q`, `python -m compileall crm`, and `node --check crm/static/app.js`. Run database integration tests against a disposable migrated PostgreSQL database. Update the feature matrix and test report with actual results. Only use synthetic data in isolated tests.
