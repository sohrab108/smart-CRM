# Architecture

FastAPI serves a same-origin, dependency-free browser client and REST API. The API is a modular monolith organized into account, team, catalog, knowledge, inbox, CRM records, privacy, analytics, workflows, and provider adapters. PostgreSQL stores records, upload bytes, search indexes, and durable work. Migrations run through a separate owner connection. The app and worker must use a restricted, non-owner role.

## Main flows

- Registration creates an Argon2id password hash. When email verification is required, registration queues an email and withholds the session. The expiry and single-use state of links live in PostgreSQL.
- Merchant requests resolve the session, confirm membership, then set a transaction-local workspace identifier. RLS restricts business rows and composite foreign keys reject cross-workspace links.
- Document upload and job creation commit together. The worker leases a job, parses bytes outside the transaction, and commits the chunks and final state together. Merchants publish individual versions. Only published, ready revisions enter lexical search and AI evidence.
- Import preview validates a stored snapshot. Confirmation locks that snapshot and updates products by SKU in one transaction. Price and order values use numeric columns and decimal strings at the API.
- Website chat uses a private visitor capability. Telegram uses a workspace-specific bot and authenticated webhook. Both persist and deduplicate incoming text. The browser polls for changes. Telegram replies queue in the message transaction and the worker tracks the provider outcome.
- AI drafts use bounded conversation history, published knowledge, and structured catalog evidence. The provider has no write or send capability. The app checks output shape, source identifiers, and conversation freshness before saving a draft for human review.
- Workflow triggers and run creation share the business transaction. The worker locks runnable rows with skip-locked selection, then creates the task and records completion in a single transaction.

Manage deployment and provider boundaries using SECURITY.md, INTEGRATIONS.md, and DEPLOYMENT.md.
