# Test report

## Passed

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

SMTP, OpenAI, and Telegram provider behavior was exercised with deterministic test adapters. Live mail delivery, live AI inference, and Telegram operation with a real bot remain unverified. The automated app tests emitted two test-client deprecation warnings. Browser testing used Edge on this Windows host. An independent security audit, production load testing, and a CI run on a Git remote remain pending.

During an initial failed browser test the runner printed a disposable local PostgreSQL runtime credential. It was rotated. The settings class now redacts credentials in test and diagnostic representations.
