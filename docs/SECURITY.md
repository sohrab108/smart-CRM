# Security

The application uses Argon2id password hashes, hashed opaque sessions, HTTP-only SameSite cookies, exact Origin validation for unsafe browser methods, rate windows, request bounds, and restricted PostgreSQL runtime privileges. Production cookies require HTTPS. API validation errors exclude raw input. Configuration representations redact database and provider credentials.

Business tables use forced PostgreSQL RLS with transaction-local workspace scope. Merchant routes resolve membership before setting the tenant context. Public chat uses an independent visitor capability. Telegram routes authenticate a workspace-specific provider secret. Composite foreign keys restrict customer relationships and assignees to the same workspace. A fully compromised API process or database owner is a separate trust boundary because those identities can set the workspace context.

Catalog and document files are kept in PostgreSQL. The worker isolates document parsing from HTTP processing. Product import uses bounded files, ZIP expansion checks and hardened XML parsing. The worker container has a memory limit. Production operators must set resource caps and monitor parser failures. Use encrypted disks, protected backups, a trusted reverse proxy, an HTTPS public origin, dedicated provider credentials, and the least-privilege runtime URL.

Uploaded content, messages, and model output remain untrusted. The draft adapter supplies no privileged tools. Evidence identifiers are validated and replies require human review. Human review remains necessary to check the accuracy of the selected citations.

Customer export is audited. Owner deletion removes associated application records when the customer has no orders. Existing orders require a separate retention process. Backups, mail, Telegram, and AI providers can have independent data-retention rules. Workspace deletion, per-merchant retention schedules, external security assessment, and broader abuse and privacy controls remain open. See TEST_REPORT.md for actual checks.
