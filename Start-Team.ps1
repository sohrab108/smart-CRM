param([switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw 'Install Docker Desktop first.'
}
function Test-DockerReady {
    # Windows PowerShell 5 treats native stderr as an error record even when redirected.
    $ErrorActionPreference = 'Continue'
    docker info --format '{{.ServerVersion}}' 2>$null | Out-Null
    return $LASTEXITCODE -eq 0
}
if (-not (Test-DockerReady)) {
    $desktop = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
    if (-not (Test-Path -LiteralPath $desktop)) { throw 'Start Docker Desktop first.' }
    Write-Host 'Starting Docker Desktop...'
    Start-Process -FilePath $desktop -WindowStyle Hidden
    $ready = $false
    for ($i = 0; $i -lt 90; $i++) {
        if (Test-DockerReady) { $ready = $true; break }
        Start-Sleep -Seconds 2
    }
    if (-not $ready) { throw 'Docker Desktop did not become ready. Check its status and try again.' }
}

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

$imageLine = $lines | Where-Object { $_ -match '^CRM_IMAGE=' } | Select-Object -First 1
$image = if ($env:CRM_IMAGE) { $env:CRM_IMAGE } elseif ($imageLine) { $imageLine.Split('=',2)[1] } else { 'ghcr.io/sohrab108/smart-crm-team:team' }
$localImage = 'smart-crm-local:team'
$revision = 'source'
if ((Test-Path -LiteralPath '.git') -and (Get-Command git -ErrorAction SilentlyContinue)) {
    $resolved = git rev-parse HEAD
    if ($LASTEXITCODE -eq 0 -and $resolved) { $revision = $resolved }
}
$localCached = docker image ls --quiet --filter "reference=$localImage" --filter "label=org.opencontainers.image.revision=$revision"
if ($LASTEXITCODE -ne 0) { throw 'Could not check the local source image.' }
$cached = docker image ls --quiet --filter "reference=$image"
if ($LASTEXITCODE -ne 0) { throw 'Could not check the local Docker image cache.' }
$useLocal = $image -eq 'ghcr.io/sohrab108/smart-crm-team:team' -and -not $cached -and $localCached
if ($useLocal) {
    Write-Host 'Starting the cached local Smart CRM image.'
    $env:CRM_IMAGE = $localImage
} else {
    docker compose -f compose.release.yaml pull
}
if (-not $useLocal -and $LASTEXITCODE -ne 0) {
    $cached = docker image ls --quiet --filter "reference=$image"
    if ($LASTEXITCODE -ne 0) { throw 'Could not check the local Docker image cache.' }
    if ($cached) {
        Write-Warning 'Could not download an update. Starting the previously downloaded image.'
    } elseif ($image -eq 'ghcr.io/sohrab108/smart-crm-team:team' -and (Test-Path -LiteralPath 'Dockerfile')) {
        # A complete source checkout can run the exact same application without GHCR credentials.
        if (-not $localCached) {
            Write-Host 'Private image unavailable. Building Smart CRM from this checkout...'
            docker build --label "org.opencontainers.image.revision=$revision" --tag $localImage .
            if ($LASTEXITCODE -ne 0) { throw 'Local image build failed. Check Docker output and internet access.' }
        } else {
            Write-Host 'Private image unavailable. Starting the cached local build.'
        }
        $env:CRM_IMAGE = $localImage
    } else {
        Write-Host 'The private team image requires GHCR sign-in. Enter your GitHub username and a personal access token with read:packages.'
        docker login ghcr.io
        if ($LASTEXITCODE -ne 0) { throw 'GHCR sign-in failed.' }
        docker compose -f compose.release.yaml pull
        if ($LASTEXITCODE -ne 0) { throw 'Image pull failed. Check package Read permission and internet connectivity.' }
    }
}
docker compose -f compose.release.yaml up --no-build -d --wait --wait-timeout 180
if ($LASTEXITCODE -ne 0) { throw 'Smart CRM did not start. Check docker compose -f compose.release.yaml logs.' }
$portLine = $lines | Where-Object { $_ -match '^CRM_HTTP_PORT=' } | Select-Object -First 1
$port = if ($env:CRM_HTTP_PORT) { $env:CRM_HTTP_PORT } elseif ($portLine) { $portLine.Split('=',2)[1] } else { '8000' }
if ($port -notmatch '^[0-9]+$') { throw 'CRM_HTTP_PORT must be a port number.' }
$url = "http://127.0.0.1:$port/"
Write-Host "Smart CRM is ready: $url" -ForegroundColor Green
if (-not $NoBrowser) { Start-Process $url }
