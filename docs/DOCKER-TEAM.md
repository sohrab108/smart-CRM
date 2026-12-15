# Run the private team image

Requires Docker Desktop with Linux containers. Clone the repository first and open
PowerShell in its root. Each teammate needs GitHub Package read access and
their own GitHub personal access token (classic) with `read:packages`.

```powershell
docker login ghcr.io -u YOUR_GITHUB_USERNAME
```

Paste the token at the password prompt. Create local passwords once:

```powershell
if (-not (Test-Path .env)) {
    $source = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $passwords = 1..2 | ForEach-Object {
            $bytes = New-Object byte[] 32
            $source.GetBytes($bytes)
            [BitConverter]::ToString($bytes).Replace('-', '').ToLowerInvariant()
        }
        (Get-Content .env.example) -replace '^CRM_OWNER_PASSWORD=$', "CRM_OWNER_PASSWORD=$($passwords[0])" -replace '^CRM_APP_PASSWORD=$', "CRM_APP_PASSWORD=$($passwords[1])" | Set-Content -Encoding ascii .env
    } finally { $source.Dispose() }
}
docker compose -f compose.release.yaml pull
docker compose -f compose.release.yaml up --no-build -d
```

Open http://127.0.0.1:8000/. Data remains in a local Docker volume after
`docker compose -f compose.release.yaml down`. The app image uses Linux x86-64.
The package owner must keep visibility Private and use inherited access only if
the linked repository is private and has the intended collaborators. Otherwise
disable inheritance and grant those teammates Read directly in Package settings.
