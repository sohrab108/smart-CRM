param([switch]$NoBrowser)
$ErrorActionPreference = 'Stop'

$project = $PSScriptRoot
if (-not (Test-Path -LiteralPath (Join-Path $project '.local\launch.env'))) {
    $project = 'D:\sohrab\AI\AI_vibeCode\Smart CRM'
}
Set-Location -LiteralPath $project
$local = Join-Path $project '.local'
$python = Join-Path $project '.venv\Scripts\python.exe'
$pg = 'C:\Program Files\PostgreSQL\18\bin'
$cluster = Join-Path $local 'launch-pg'
$url = 'http://127.0.0.1:18080'

try {
    foreach ($path in @($python, $cluster, (Join-Path $local 'launch.env'), (Join-Path $pg 'pg_ctl.exe'))) {
        if (-not (Test-Path -LiteralPath $path)) { throw "Missing required file or directory: $path" }
    }
    foreach ($line in Get-Content -LiteralPath (Join-Path $local 'launch.env')) {
        if ($line -match '^([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
            [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], 'Process')
        }
    }
    if (-not $env:TELEGRAM_TOKEN_KEY) {
        $key = & $python -c "import secrets; print(secrets.token_hex(32))"
        if ($LASTEXITCODE -ne 0 -or $key -notmatch '^[0-9a-f]{64}$') { throw 'Could not generate Telegram encryption key.' }
        Add-Content -LiteralPath (Join-Path $local 'launch.env') -Value "`nTELEGRAM_TOKEN_KEY=$key" -Encoding ascii
        $env:TELEGRAM_TOKEN_KEY = $key
    }
    $env:APP_ORIGIN = $url
    $env:APP_INSECURE_LOCAL = '1'

    Write-Host 'Starting PostgreSQL...'
    & (Join-Path $pg 'pg_isready.exe') -h 127.0.0.1 -p 55433 -q
    if ($LASTEXITCODE -ne 0) {
        & (Join-Path $pg 'pg_ctl.exe') start -D $cluster -l (Join-Path $local 'launch-startup.log') -w
        if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL could not start. See .local\launch-startup.log.' }
    }

    & $python -m crm.migrate
    if ($LASTEXITCODE -ne 0) { throw 'Database migration failed.' }

    function Test-CrmHealth {
        try { return (Invoke-RestMethod "$url/health" -TimeoutSec 3).status -eq 'ok' }
        catch { return $false }
    }

    if (-not (Test-CrmHealth)) {
        Write-Host 'Starting Smart CRM API...'
        Start-Process -FilePath $python -ArgumentList @('-m','uvicorn','crm.serve:create_app','--factory','--host','127.0.0.1','--port','18080','--no-proxy-headers','--no-access-log') -WorkingDirectory $project -WindowStyle Hidden -RedirectStandardOutput (Join-Path $local 'launcher-api.out.log') -RedirectStandardError (Join-Path $local 'launcher-api.err.log') | Out-Null
    }
    $ready = $false
    for ($i = 0; $i -lt 30; $i++) {
        if (Test-CrmHealth) { $ready = $true; break }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) { throw 'API health check failed. See .local\launcher-api.err.log.' }

    $worker = Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" | Where-Object {
        $_.CommandLine -match '(?:^|\s)-m\s+crm\.worker(?:\s|$)' -and
        ($_.ExecutablePath -eq $python -or $_.CommandLine -like "*$python*")
    } | Select-Object -First 1
    if (-not $worker) {
        Write-Host 'Starting Smart CRM Worker...'
        $workerProcess = Start-Process -FilePath $python -ArgumentList @('-m','crm.worker') -WorkingDirectory $project -WindowStyle Hidden -RedirectStandardOutput (Join-Path $local 'launcher-worker.out.log') -RedirectStandardError (Join-Path $local 'launcher-worker.err.log') -PassThru
        Start-Sleep -Seconds 2
        $workerProcess.Refresh()
        if ($workerProcess.HasExited) { throw 'Worker could not start. See .local\launcher-worker.err.log.' }
    }
    Write-Host "Smart CRM is ready: $url" -ForegroundColor Green
    if (-not $NoBrowser) { Start-Process $url }
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
