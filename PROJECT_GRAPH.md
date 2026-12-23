# Smart CRM — architecture and dependency graph

Read with `PROJECT_GUIDE.md` before investigating a task. Paths are relative to the repository. Arrows mean calls, data flow or runtime dependency, not necessarily a direct import.

```mermaid
flowchart TD
  Browser[Browser: Persian RTL index.html + styles.css] --> App[static/app.js + ui.js]
  App --> Account[account.js + admin.js team]
  App --> Chat[chat.js + integrations.js]
  App --> Data[data-views.js + analytics.js]
  App --> Admin[admin.js workflows]
  Account --> Auth[auth.py + account.py + team.py]
  Chat --> Inbox[inbox.py + telegram.py]
  Chat --> AI[ai.py]
  Data --> Records[records.py + privacy.py + analytics.py]
  Data --> Catalog[catalog.py]
  Data --> Knowledge[knowledge.py]
  Admin --> Rules[workflows.py]
  AI --> Inbox
  AI --> Catalog
  AI --> Knowledge
  AI --> OpenAI[OpenAI draft API]
  AI --> Gemini[Google Gemini structured draft API]
  Catalog --> Files[files.py]
  Knowledge --> Files
  Inbox --> Rules
  Records --> Rules
  API[serve.py: router registration + middleware] --> Auth
  API --> Inbox
  API --> AI
  API --> Records
  API --> Catalog
  API --> Knowledge
  API --> Rules
  Auth --> DB[db.py: transactions + tenant RLS]
  Inbox --> DB
  AI --> DB
  Records --> DB
  Catalog --> DB
  Knowledge --> DB
  Rules --> DB
  Worker[worker.py: background loop] --> Files
  Worker --> Rules
  Worker --> Inbox
  Worker --> Account
  Worker --> DB
  Inbox <--> Telegram[Telegram Bot API: polling locally / webhook HTTPS]
  Account --> SMTP[SMTP]
  DB --> PG[(PostgreSQL 18)]
  Bootstrap[bootstrap-db.py + migrate.py + migrations/] --> PG
  Config[config.py + environment] --> API
  Config --> Worker
  Launch[Local launcher or Docker Compose] --> Bootstrap
  Launch --> API
  Launch --> Worker
```

## Critical data paths

- Identity: `ui.api → /api/register|login|me → auth.identity/tenant → db.scope → memberships/stores`.
- Website chat: `chat.publicView → /chat/conversations → inbox.add_message → messages → inboxView` (website chat is currently disabled for the bot-connected local workspace).
- Telegram setup: `integrations.js → telegram.connect/getMe/getWebhookInfo → encrypted telegram_credentials + telegram_status → worker.configured_bot`; tenant owner/admin only, distinct bot ID, no token in responses.
- Telegram incoming: `worker.run_once → telegram.poll_updates (local) OR authenticated HTTPS webhook → ingest_update → inbox.add_message → conversations/messages → inboxView`. Incoming dedup uses deterministic message request ID; poll offset advances only after ingestion.
- Telegram outgoing: `inboxView → POST /conversations/{id}/messages → queued message → worker.run_once → telegram.send_one → sendMessage(chat_id) → sent/failed/unknown`. Never blindly retry unknown delivery.
- Customer lifecycle: `recordsView → records.py → customer/ticket/lead/task/order`; privacy export/delete in `privacy.py`; analytics reads persisted rows in `analytics.py`.
- Catalog: `catalogView → catalog.py → files.spreadsheet/knowledge.read_upload → import preview/confirm → products`.
- Knowledge: `knowledgeView → knowledge.py → documents/jobs → worker.process_one → files.chunk_document → chunks → publish → retrieve`.
- AI draft: `chat.inboxView → ai.create_draft → supported_evidence (knowledge.retrieve + catalog.product_search) → selected OpenAI/Gemini adapter → persisted draft + citations → Use draft → explicit Reply`. Telegram replies use the existing outgoing queue. Local provider is Gemini Flash-Lite.
- AI failures: upstream HTTP 429 → failed draft audit state + localized quota error, 401/403 → access error, 5xx/timeout → temporary unavailable; customer message and manual reply remain available.
- Demo fixture: `demo/charm-land/` → `scripts.seed_demo` → six catalog products and four processed/published knowledge files in the single connected Telegram workspace; `docs/AI_TEST_SCENARIOS.md` is the manual test checklist.
- Automation: `records.py|inbox.py → workflows.enqueue → workflow_runs → worker.execute_one → tasks`; UI in `admin.workflowView`.
- Team: `admin.teamView → team.py → invitations/memberships`, account links via `account.py`, SMTP via `worker.process_email`.

## Storage and migration map

- `001_core.sql`: users, sessions, workspaces, stores, memberships, customers, products, imports, documents, chunks, jobs, conversations, messages, leads, tasks, tickets, orders, audit and isolation policies.
- `002_identity.sql`: identity-related schema changes; `003_messaging.sql`: messaging and AI drafts; `004_team.sql`: invitations; `005_workflows.sql`: rules and runs; `006_accounts.sql`: account links/email; `007_privacy.sql`: privacy; `008_telegram.sql`: Telegram status and delivery; `009_document_versions.sql`: knowledge versions; `010_telegram_credentials.sql`: tenant-scoped encrypted Telegram bot credentials and global bot uniqueness.
- Migrations are append-only. Runtime role `crm_app` must be restricted and `FORCE ROW LEVEL SECURITY` preserved. Tenant selection is transaction-local.

## Deployment graph

- Native Windows: `Start-Smart-CRM.cmd` → `Start-Smart-CRM.ps1` → existing PostgreSQL `.local/launch-pg` (55433), API (18080), worker. Launcher applies pending migrations and generates the separate Telegram encryption key in `.local/launch.env` (private).
- Docker source: `Dockerfile` + `compose.yaml` → db → migrate → app + worker. Release: `Start-Team.cmd` → `Start-Team.ps1` or `compose.release.yaml` → prebuilt GHCR image + PostgreSQL, with a separate local source-image fallback when private pull fails; launcher preserves `.env` and generates missing local secrets.
- `.github/workflows/ci.yml` (Ubuntu 24.04) → isolated tests; `publish-image.yml` → build + encrypted-token configuration smoke test + GHCR. See `PROJECT_GUIDE.md` for release status and test routing.
