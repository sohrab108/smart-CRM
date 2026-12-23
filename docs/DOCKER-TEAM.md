# Run the private team image

Requires Docker Desktop with Linux containers. Clone the repository first and open
PowerShell in its root. Each teammate needs GitHub Package read access and
their own GitHub personal access token (classic) with `read:packages`.

```powershell
docker login ghcr.io -u YOUR_GITHUB_USERNAME
```

Paste the token at the password prompt. Double-click `Start-Team.cmd` in the repository root (or invoke the PowerShell launcher below). It starts Docker Desktop if needed. It preserves an existing `.env` and database volume, generates missing local secrets including the Telegram encryption key, pulls the newest team image, prompts for GHCR sign-in on first download if needed, and starts the services without building. If downloading an update fails, an already downloaded image can still be started. A complete source checkout can also build a separate local image automatically when GHCR access is unavailable, while preserving the same release database volume.

```powershell
powershell -ExecutionPolicy Bypass -File .\Start-Team.ps1
```

For a manual first-time installation instead:

```powershell
if (-not (Test-Path .env)) {
    $source = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $passwords = 1..3 | ForEach-Object {
            $bytes = New-Object byte[] 32
            $source.GetBytes($bytes)
            [BitConverter]::ToString($bytes).Replace('-', '').ToLowerInvariant()
        }
        (Get-Content .env.example) -replace '^CRM_OWNER_PASSWORD=$', "CRM_OWNER_PASSWORD=$($passwords[0])" -replace '^CRM_APP_PASSWORD=$', "CRM_APP_PASSWORD=$($passwords[1])" -replace '^TELEGRAM_TOKEN_KEY=$', "TELEGRAM_TOKEN_KEY=$($passwords[2])" | Set-Content -Encoding ascii .env
    } finally { $source.Dispose() }
}
docker compose -f compose.release.yaml pull
docker compose -f compose.release.yaml up --no-build -d
```

For an existing `.env`, the team launcher generates a missing independent 64-character hexadecimal `TELEGRAM_TOKEN_KEY` once. For manual startup, generate it yourself if absent. Keep it with deployment secrets, use the same value for API and worker, and retain it across upgrades and restores.

Each teammate can register a local account, create a workspace, connect their own Telegram bot in Integrations, and optionally set their own `GEMINI_API_KEY` in `.env` with `AI_PROVIDER=gemini` before recreating the app. No local account credentials, bot tokens, or demo database are shipped in the image.

Open http://127.0.0.1:8000/. Data remains in a local Docker volume after
`docker compose -f compose.release.yaml down`. The app image uses Linux x86-64.
The package owner must keep visibility Private and use inherited access only if
the linked repository is private and has the intended collaborators. Otherwise
disable inheritance and grant those teammates Read directly in Package settings.
