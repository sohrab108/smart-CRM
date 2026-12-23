# Smart CRM — new chat handoff

Open the canonical checkout: `D:\sohrab\AI\AI_vibeCode\Smart CRM`.

Read `AGENTS.md`, `PROJECT_GRAPH.md`, and `PROJECT_GUIDE.md` before working. They are the maintained project context; inspect only task-relevant code and verify current state as needed. Respond in Persian by default.

## Current checkpoint

- FastAPI + PostgreSQL 18 + HTML/CSS/JS + background worker. Browser interface is Persian RTL with common English technical labels; standalone English UI removed. Launch with `Start-Smart-CRM.cmd`; local URL `http://127.0.0.1:18080/`.
- Per-workspace Telegram setup now accepts masked bot tokens in Integrations, encrypts them with a private shared key, and enables dynamic worker polling/webhook; legacy mappings preserved.
- Telegram support bot `@Charm_Land_bot` and Gemini `gemini-3.1-flash-lite` configured locally. AI provides grounded drafts for human review and explicit sending. Demo workspace contains six products and four published knowledge documents. Credentials are in private local configuration.
- Latest automated verification: 20 passed including Edge, Telegram panel token setup and masked-input eye toggle. Real synthetic Gemini replies and simulated Telegram message/reply flow passed; actual customer delivery and full human UAT remain to be confirmed. See `docs/AI_TEST_SCENARIOS.md`.
- GitHub: `sohrab108/smart-CRM`; publishing workflow accepts `main` and `codex/publish-smart-crm`. Double-click `Start-Team.cmd` to start Docker Desktop and pull/start the prebuilt GHCR image; `Start-Team.ps1` handles existing secrets, cached images and a local source build when authorization is unavailable. Release commit `3caef4e` was pushed to `codex/publish-smart-crm`; GHCR build/smoke/push and both CI runs succeeded. Image `ghcr.io/sohrab108/smart-crm-team:team` digest `sha256:ba988806bceedd3820077e8d2a0c0d69cdf3de970a459f077cafa5b7472cd6d6`. A separate local pull without authenticated package access was denied as expected. PR #2 requires one collaborator approval to merge. Repo is Public; anonymous GHCR pull token request returns 401; individual package Read grants were not independently confirmed. Shared cloud hosting is not deployed.

Continue with the user's current request. Update the two project references and this checkpoint when relevant facts change; keep all three concise and never include passwords, API keys, or customer data.
