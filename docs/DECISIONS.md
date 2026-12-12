# Decisions

- ADR 01. Use PostgreSQL from the first migration, with separate owner and runtime roles. Never run the application under the migration owner.
- ADR 02. Use explicit versioned SQL with psycopg instead of an ORM because RLS, job claiming, and full-text search require SQL-level review.
- ADR 03. Use a same-origin browser client requiring no frontend package installation. The host has Node but does not expose npm. Keep the frontend and API on the same origin for cookie and Origin enforcement.
- ADR 04. Store small private files in PostgreSQL for transactional ingestion. Start with indexed lexical search and an independent database-backed worker. Semantic indexing and object storage retain separate acceptance criteria.
