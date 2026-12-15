# Implementation plan

1. Foundation. Apply SQL migrations, provision separate roles, implement session auth, store settings, and RLS. Verify sign-up, store creation, membership, and direct database isolation.
2. Merchant data. Add queued extraction, knowledge search, catalog mapping and confirmation. Verify real PDF/XLSX fixtures and invalid file handling.
3. Messaging. Bind conversations to visitor capabilities. Add chronological history, inbox polling, assignment, replies, handoff, and sourced AI drafts. Verify idempotency and conversation isolation.
4. CRM. Add customer, lead, task, order, and ticket workflows with tenant-linked records and actual dashboard counts. Verify the workflows through API and UI.
5. Expansion. Implement and verify further connectors, permission and lifecycle workflows, marketing, automation, advanced analytics, and billing independently. The feature matrix records coverage.
