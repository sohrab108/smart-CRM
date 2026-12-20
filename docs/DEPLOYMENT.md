# Deployment

Project location on this host is `D:\sohrab\AI\AI_vibeCode\Smart CRM`.

## Native Windows development

Install Python 3.10 or newer and an available PostgreSQL 18 distribution. The setup script creates a dedicated password-authenticated cluster under .local, listening only on loopback port 55432 by default. Paths and database credentials stay in .local/windows.env.

```powershell
Set-Location -LiteralPath 'D:\sohrab\AI\AI_vibeCode\Smart CRM'
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\scripts\Start-Database.ps1
. .\scripts\Use-LocalEnv.ps1
.\.venv\Scripts\python.exe -m uvicorn crm.serve:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers --no-access-log
```

Run the worker from another PowerShell in the same directory.

```powershell
. .\scripts\Use-LocalEnv.ps1
.\.venv\Scripts\python.exe -m crm.worker
```

Open [Smart CRM on loopback](http://127.0.0.1:8000). Use [the health endpoint](http://127.0.0.1:8000/health) to verify database connectivity and runtime privileges. Stop the two processes with Ctrl+C. To stop the dedicated database, run:

```powershell
& 'C:\Program Files\PostgreSQL\18\bin\pg_ctl.exe' stop -D .local\pg -m fast -w
```

To run browser checks on Windows, load the disposable owner settings with . .\scripts\Use-LocalEnv.ps1 -IncludeOwner, install requirements-browser.txt, set `$env:CRM_BROWSER='msedge'`, and run `python -m pytest -q` using the project virtual environment. Use only disposable database credentials for the suite. It creates and drops a uniquely named test database.

If port 8000 is occupied, set the origin and Uvicorn port together before starting the app. Apply the same origin to the worker if it sends account email.

~~~powershell
$env:APP_ORIGIN = 'http://127.0.0.1:18080'
.\.venv\Scripts\python.exe -m uvicorn crm.serve:create_app --factory --host 127.0.0.1 --port 18080 --no-proxy-headers --no-access-log
~~~

## Docker Compose

1. Start the Linux Docker engine and install Docker Compose.
2. Copy .env.example to .env. Generate independent random hex values for CRM_OWNER_PASSWORD, CRM_APP_PASSWORD and TELEGRAM_TOKEN_KEY and put them in .env. Use `python -c "import secrets; print(secrets.token_hex(32))"` in your own terminal if needed. Restrict access to the resulting file.
3. Run `docker compose config --quiet`, then `docker compose up --build -d`.
4. Run `docker compose ps`, `docker compose logs migrate`, and `docker compose logs --tail=100 app worker`. Open `http://127.0.0.1:8000/health` and look for status ok.
5. Run future SQL migrations with `docker compose run --rm migrate` before restarting updated API and worker images. Never pass a migration or database-owner URL to the API or worker.

If port 8000 is occupied, set CRM_HTTP_PORT=18080 and APP_ORIGIN=http://127.0.0.1:18080 in .env before starting Compose. Use the same port in the browser and health check.

If Docker Hub is unavailable, set the Python base-image override before starting Compose. This changes only the source registry for the official Python image.

~~~powershell
$env:PYTHON_BASE_IMAGE = 'public.ecr.aws/docker/library/python:3.12-slim'
docker compose up --build -d
~~~

## Hosted deployment

1. Set a DNS name and configure a TLS reverse proxy on the deployment host. Forward to the app's loopback port 8000. Apply a request size ceiling of MAX_UPLOAD_BYTES plus multipart overhead. Configure the trusted proxy's exact address if enabling Uvicorn's forwarded IP support so public rate limits count individual peers. Reject direct public access to app, database, and health probes.
2. Put APP_ORIGIN on the public HTTPS origin and set APP_INSECURE_LOCAL=0 and REQUIRE_EMAIL_VERIFICATION=1. Set the SMTP variables and APP_ACCOUNT_SECRET on both processes. Keep database and provider credentials in deployment secrets. Restrict which roles and operators can access them.
3. Run the migration service, deploy app and worker, and test the health endpoint through the trusted network. Verify account email and recovery, tenant access, upload processing, and website chat on a dedicated staging workspace. Validate Telegram and OpenAI independently before enabling them for merchants.
4. Monitor job failures, expired leases, database capacity, rate limits, authentication errors, provider latency and TLS renewal. Provision operational backups before accepting merchant records.

## Environment variables

- Core runtime requires DATABASE_URL and the correct APP_ORIGIN. APP_INSECURE_LOCAL=1 is the documented loopback development mode. MAX_UPLOAD_BYTES defaults to 8388608.
- Compose requires CRM_OWNER_PASSWORD and CRM_APP_PASSWORD. Native provisioning generates both. The migration and bootstrap jobs use MIGRATION_DATABASE_URL and POSTGRES_ADMIN_URL.
- Hosted account email requires SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, SMTP_FROM, APP_ACCOUNT_SECRET and REQUIRE_EMAIL_VERIFICATION=1.
- Optional AI uses `AI_PROVIDER=openai|gemini` and the selected provider's `OPENAI_API_KEY`/`OPENAI_MODEL` or `GEMINI_API_KEY`/`GEMINI_MODEL`. `GEMINI_HTTPS_PROXY` is optional. Telegram panel connections use encrypted tenant-scoped credentials and a shared `TELEGRAM_TOKEN_KEY` on API and worker; legacy `TELEGRAM_BOTS_JSON` remains supported. See INTEGRATIONS.md.

## Backup and restore

Run a custom-format PostgreSQL dump. It includes private uploads. Copy it to encrypted storage and apply the retention policy. Securely retain the deployment secrets required for restoration.

```powershell
docker compose exec -T db pg_dump -U crm_owner -d smart_crm -Fc -f /tmp/smart-crm.dump
docker compose cp db:/tmp/smart-crm.dump .\smart-crm.dump
```

Rehearse restoring into a fresh database with the required runtime role present. Set the verification instance's DATABASE_URL to the rehearsal database after restore. Do not point tests at a live deployment.

```powershell
docker compose exec -T db createdb -U crm_owner smart_crm_restore
docker compose exec -T db pg_restore -U crm_owner --exit-on-error -d smart_crm_restore /tmp/smart-crm.dump
```

On an independent host, copy the verified dump into the restore environment first. Validate the migration ledger, row counts, RLS, authentication, and a representative document before cutover.
