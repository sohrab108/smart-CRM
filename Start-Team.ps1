param([switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

function New-Secret {
    $bytes = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    return ([BitConverter]::ToString($bytes)).Replace('-', '').ToLowerInvariant()
}

$envFile = Join-Path $PSScriptRoot '.env'
if (-not (Test-Path -LiteralPath $envFile)) {
    $lines = Get-Content -LiteralPath (Join-Path $PSScriptRoot '.env.example')
} else {
    $lines = Get-Content -LiteralPath $envFile
}
$changed = -not (Test-Path -LiteralPath $envFile)
foreach ($key in @('CRM_OWNER_PASSWORD','CRM_APP_PASSWORD','TELEGRAM_TOKEN_KEY')) {
    $existing = @($lines | Where-Object { $_ -match "^$key=" })
    if ($existing.Count -gt 1) { throw "Duplicate $key entries in .env. Keep a single configured value." }
    if ($existing.Count -eq 0) {
        $lines += "$key=$(New-Secret)"
        $changed = $true
    } elseif ($existing[0] -eq "$key=") {
        $lines = @($lines | ForEach-Object { if ($_ -eq "$key=") { "$key=$(New-Secret)" } else { $_ } })
        $changed = $true
    } elseif ($key -eq 'TELEGRAM_TOKEN_KEY' -and $existing[0] -notmatch '^TELEGRAM_TOKEN_KEY=[0-9a-fA-F]{64}$') {
        throw 'TELEGRAM_TOKEN_KEY must be 64 hexadecimal characters. Preserve the existing valid key across upgrades.'
    }
}
if ($changed) { [IO.File]::WriteAllLines($envFile, [string[]]$lines, [Text.UTF8Encoding]::new($false)) }

docker compose -f compose.release.yaml pull
if ($LASTEXITCODE -ne 0) { throw 'Image pull failed. Sign in to GHCR with a GitHub token that has package read access.' }
docker compose -f compose.release.yaml up --no-build -d --wait --wait-timeout 180
if ($LASTEXITCODE -ne 0) { throw 'Smart CRM did not start. Check docker compose -f compose.release.yaml logs.' }
$portLine = $lines | Where-Object { $_ -match '^CRM_HTTP_PORT=' } | Select-Object -First 1
$port = if ($env:CRM_HTTP_PORT) { $env:CRM_HTTP_PORT } elseif ($portLine) { $portLine.Split('=',2)[1] } else { '8000' }
if ($port -notmatch '^[0-9]+$') { throw 'CRM_HTTP_PORT must be a port number.' }
$url = "http://127.0.0.1:$port/"
Write-Host "Smart CRM is ready: $url" -ForegroundColor Green
if (-not $NoBrowser) { Start-Process $url }
