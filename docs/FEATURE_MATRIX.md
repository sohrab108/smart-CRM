# Feature matrix

This is the authoritative implementation coverage. VERIFIED refers to automated local verification listed in TEST_REPORT.md. EXTERNAL_CONFIGURATION_REQUIRED includes internally tested integrations whose live operation has not been verified.

| Area | Backend | Frontend | Integration or tests | Outstanding scope |
| --- | --- | --- | --- | --- |
| Registration, login, logout, onboarding, settings | VERIFIED | VERIFIED | API and browser | Profile editing, account suspension and lifecycle controls, configurable permission policies, ownership transfer |
| Session security and tenant isolation | VERIFIED | VERIFIED | Forced RLS, API checks, cross-tenant reads and relationships | Broader load testing and an independent security review |
| Email verification and password reset | VERIFIED | IMPLEMENTED | EXTERNAL_CONFIGURATION_REQUIRED. SMTP adapter tests | Live SMTP, production mail-domain configuration, browser coverage for emailed links |
| Team | VERIFIED | IMPLEMENTED | Email-bound manual invitation links, four roles, removal, audit | Invitation mail, role changes, customizable RBAC, team performance |
| Knowledge uploads | VERIFIED | VERIFIED for PDF upload and publication | PDF/XLSX/CSV/TXT/Markdown parsing, signatures and size checks, queue, processing states, deduplication, source references | OCR, dedicated object storage, rich PDF table extraction, downloadable version originals |
| Knowledge lifecycle | VERIFIED | IMPLEMENTED | Tenant-scoped publication, versioning, reprocess and deletion | Metered storage quotas |
| Retrieval and AI | VERIFIED for grounded draft pipeline with test adapter | IMPLEMENTED for search, review, and editing | EXTERNAL_CONFIGURATION_REQUIRED for live OpenAI inference | Embeddings, pgvector, hybrid retrieval, programmatic evaluation, merchant model selection, auto-answering, summaries, customer intent and preference extraction, order tools, speech and vision, advanced settings and specialized agents |
| Catalog | VERIFIED | VERIFIED for mapped XLSX import | CRUD with soft archive, exact prices and stock, preview and confirmation, SKU upserts, partial import and history | Normalized variants/categories, dedicated attribute form, per-product change history, catalog sync, more filters, multi-sheet import |
| Website chat and unified inbox | VERIFIED | VERIFIED | Visitor capability, reply/history polling, notes, assignment, statuses, reopening, AI pause and human handoff | Embeddable widget, WebSocket/SSE, attachments, read receipts, assigned-agent notifications |
| Telegram | VERIFIED with test provider | IMPLEMENTED | EXTERNAL_CONFIGURATION_REQUIRED for a bot and public HTTPS | Live provider operation, media, delivery receipts, connection observability beyond the last verification |
| WhatsApp, Instagram, general email inbox | NOT_STARTED | NOT_STARTED | EXTERNAL_CONFIGURATION_REQUIRED | Provider review, API credentials, webhook adapters, media and approval flows |
| Customers and privacy | VERIFIED | IMPLEMENTED | Profiles, notes, channel identity, timelines, order-aware export and deletion | Identity linking/merge, tags, preferences, sales owner, consent management, retention policy engine, export of historical AI drafts |
| Leads and pipeline | VERIFIED | VERIFIED for lead creation | Fixed stages, counts, stage events, customer linkage | Rule-based qualification and scoring, custom pipelines, deal values, ownership, notes, reminders, lost-deal reasons, Kanban |
| Tasks | VERIFIED | IMPLEMENTED | Assignment, dates, completion, customer linkage, workflow creation | Priority, notifications and calendar reminders |
| Orders and sales | VERIFIED for manual records | IMPLEMENTED | Order statuses, exact totals and per-currency aggregation | Provider order and stock sync, payment/shipping status, Shopify/WooCommerce, carts, abandoned-cart workflows, quotes, upsell and cross-sell |
| Support | VERIFIED for ticket records | IMPLEMENTED | Status, priority, event hooks and resolution counts | Ticket ownership, assignment and SLA rules, escalation policies, returns, warranty, CSAT and surveys |
| Automation | VERIFIED | IMPLEMENTED | Customer, message, lead, ticket and order triggers; task creation; delays, approvals, cancellation, retry and audit | Conditions, general scheduler, broader actions, delivery limits and third-party workflow triggers |
| Reporting | VERIFIED for measured activity | IMPLEMENTED | Dashboard counts, funnel counts, order totals, daily inbox, handoffs, resolution events, median reply and AI token usage | Attribution, conversion rates and cohorts, demand/inquiry insights, AI resolution rate/cost, revenue reconciliation, team/CSAT reporting |
| Predictive analytics and natural-language reporting | NOT_STARTED | NOT_STARTED | Needs validated data and evaluation | Training pipelines, forecasting and scoring, model versions, recommendation models, controlled natural-language analytics |
| Campaigns, segmentation, loyalty | NOT_STARTED | NOT_STARTED | No outbound campaign engine | Consent, opt-out enforcement, retention campaigns, segmentation, rewards and experimentation |
| Billing | NOT_STARTED except a fixed per-workspace AI draft cap | NOT_STARTED | Provider selection and production setup required | Plans, trials, entitlements, quotas, payment and invoice sync, billing administration |
| Localization and accessibility | VERIFIED for Persian RTL switch, dark theme and mobile chat | IMPLEMENTED | Desktop/mobile Edge browser suite | Complete translation of server errors and all secondary labels, extended keyboard and screen-reader audit |
| Deployment | VERIFIED for native PostgreSQL and Docker Compose | VERIFIED in Edge and container HTTP smoke | Container startup and worker ingestion, native backup and restore; CI workflow provided | Hosted deployment verification, monitored backups, CI run on a Git remote, independent security and load testing |

For the exact original requirements and acceptance gates, see [MASTER_SPEC.md](MASTER_SPEC.md).
