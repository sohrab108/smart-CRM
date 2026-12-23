# Test report

## Passed

- Windows PowerShell 5 Docker launcher: when GHCR denied unauthenticated access, the source fallback built `smart-crm-local:team`, created the release database volume, applied migrations and started healthy API, database and worker containers on port 8000.

- Release `3caef4e`: both hosted verification runs (50621799558, 50621804310) passed. GHCR release run 50621799633 built and smoke-tested the image, checked Telegram key configuration and the token UI asset, and pushed `team` with digest `sha256:ba988806bceedd3820077e8d2a0c0d69cdf3de970a459f077cafa5b7472cd6d6`. Anonymous registry access returned HTTP 401; local Docker pull without package authorization was denied.

- Release commit `336ebe9`: all 20 local tests passed, team launcher secret generation/preservation and release Compose parsing passed; GitHub Actions image build, no-build smoke test and private GHCR push succeeded. Initial hosted CI stopped before tests because the runner moved to unsupported Ubuntu 26.04; pinning it to 24.04 restores the supported Playwright environment.

- Per-workspace Telegram panel setup: simulated token connection, encrypted credentials, cross-workspace access/duplicate rejection, incorrect key handling, polling, deduplication, reply delivery tracking and browser masked-input/eye toggle passed. Full suite: 20 passed with two existing dependency warnings.

- Persian-only RTL UI and common technical labels (including Import): full Windows/Edge suite passed 19 tests with two existing dependency warnings. The browser test covers the legacy English preference, removed language switch, product Import, knowledge upload, chat, dark theme and mobile width.

- `python -m crm.migrate` applied nine migrations on native PostgreSQL 18. The migration command was also exercised against disposable databases in the suite.
- `CRM_BROWSER=msedge python -m pytest -q --tb=short` passed 15 tests on the Windows host using the virtual environment and disposable PostgreSQL databases.
- The Edge workflow registered a merchant, created a store, enabled chat, uploaded and published a real PDF test fixture, searched it, mapped and imported a real XLSX test fixture, exchanged chat messages, persisted them through a reload, assigned a conversation, transferred it to human support, created a lead and checked the dashboard. The test also checked Persian RTL, theme switching, and mobile page width.
- PostgreSQL checks covered cross-tenant customer, order, product, document, chunk, conversation and workspace access. Additional API tests covered role authorization, signed visitor and provider access, password verification and reset, team link redemption and removal, export/deletion, duplicate message and import requests, document versions, workflow execution and actual reporting.
- A separate worker process processed a document and made its published evidence available to search. An independent PostgreSQL check confirmed a Persian search term matched the corresponding document text.
- `python -m pip_audit -r requirements.txt` found no known vulnerabilities after upgrades. `python -m pip check`, Python compile checks and JavaScript syntax checks passed.
- Native `pg_dump -Fc` and `pg_restore --exit-on-error` succeeded. The fresh restored database reported nine migrations and forced row security on stores.
- Docker Compose configuration, image build, migrations, application and worker startup passed. An isolated run on 127.0.0.1:18080 verified health, registration, workspace creation, file upload, asynchronous processing, publication and search through the actual HTTP service. The test stack and volume were removed after the check.
- Docker Hub blocked anonymous image access with HTTP 403 on this host. The passing rehearsal used the public mirror of the official Python image. Local port 8000 was already occupied, so the rehearsal used the configurable loopback port.

## Verification boundaries

- Charm Land demo: 6 catalog items and 4 published documents verified in the local connected workspace. Real Gemini queries retrieved the correct product price/stock, 7-day return rule and zero-stock scarf with matching citations. Simulated provider 429 returned a clear quota error and did not add or send a customer message; a subsequent draft and manual reply succeeded. Automated suite: 18 passed, 1 browser skipped.

- Gemini addition: 18 automated tests passed, one browser test skipped. Verified a real Gemini Flash-Lite structured policy reply with a correct source and a Persian order-status handoff without invented shipping status (after tightening the prompt). Simulated Telegram incoming message, grounded Gemini draft, separate human approval/send, and outgoing reply to the original chat ID in an isolated database. Real Telegram customer round-trip remains to be demonstrated. No real customer messages used in live model verification.

- Local Telegram polling was added and verified with a deterministic provider: duplicate updates yield one conversation message and an operator reply is sent to the original chat ID. The integration suite returned 15 passed and 1 skipped (browser not configured). The configured local bot successfully answered getMe and getWebhookInfo through the existing local proxy; real customer message and reply delivery are still awaiting an actual chat.

SMTP, OpenAI, Gemini and Telegram provider behavior was exercised with deterministic test adapters. Live mail delivery, live OpenAI inference, and Telegram delivery to an actual customer remain unverified. The automated app tests emitted two test-client deprecation warnings. Browser testing previously used Edge on this Windows host. An independent security audit and production load testing remain pending.

During an initial failed browser test the runner printed a disposable local PostgreSQL runtime credential. It was rotated. The settings class now redacts credentials in test and diagnostic representations.
