# Smart CRM

Smart CRM is a multi-tenant workspace for online stores. Its implemented workflows cover onboarding, workspace membership, website chat, customer history, products, leads, tasks, tickets, manually recorded orders, knowledge uploads, AI drafts for human review, and follow-up automations.

For the prebuilt team Docker image, see [Team installation and update](docs/DOCKER-TEAM.md) and double-click `Start-Team.cmd` (the first download needs GHCR Read access). For Windows setup, Docker Compose, environment settings, and backup procedures, see [Deployment](docs/DEPLOYMENT.md). Check [Feature matrix](docs/FEATURE_MATRIX.md) for scope and [Test report](docs/TEST_REPORT.md) for observed results.

## Repository commands

From the project root after configuring a disposable local cluster:

```powershell
. .\scripts\Use-LocalEnv.ps1 -IncludeOwner
.\.venv\Scripts\python.exe -m crm.migrate
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall -q crm
Get-ChildItem crm/static -Filter '*.js' | ForEach-Object { node --check $_.FullName }
```
