param([string]$PgBin = 'C:\Program Files\PostgreSQL\18\bin', [int]$Port = 55432)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path $PSScriptRoot)
$local = Join-Path (Get-Location) '.local'
$pgData = Join-Path $local 'pg'
$envFile = Join-Path $local 'windows.env'
$python = Join-Path (Get-Location) '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python -PathType Leaf)) {
    throw 'Create and install the project virtual environment first.'
}
function Invoke-Checked([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed with exit code $LASTEXITCODE" }
}
function New-Secret {
    $bytes = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    return ([BitConverter]::ToString($bytes)).Replace('-', '').ToLowerInvariant()
}
[void](New-Item -ItemType Directory -Path $local -Force)
if (!(Test-Path -LiteralPath $envFile)) {
    $ownerSecret = New-Secret
    $appSecret = New-Secret
    [IO.File]::WriteAllLines($envFile, @(
        "POSTGRES_ADMIN_URL=postgresql://crm_owner:$ownerSecret@127.0.0.1:$Port/postgres",
        "MIGRATION_DATABASE_URL=postgresql://crm_owner:$ownerSecret@127.0.0.1:$Port/smart_crm",
        "DATABASE_URL=postgresql://crm_app:$appSecret@127.0.0.1:$Port/smart_crm",
        "CRM_APP_PASSWORD=$appSecret",
        "TELEGRAM_TOKEN_KEY=$(New-Secret)",
        'APP_ORIGIN=http://127.0.0.1:8000',
        'APP_INSECURE_LOCAL=1'
    ))
}
foreach ($line in Get-Content -LiteralPath $envFile) {
    $key,$value = $line -split '=',2
    [Environment]::SetEnvironmentVariable($key,$value,'Process')
}
if (-not $env:TELEGRAM_TOKEN_KEY) {
    $env:TELEGRAM_TOKEN_KEY = New-Secret
    Add-Content -LiteralPath $envFile -Value "`nTELEGRAM_TOKEN_KEY=$env:TELEGRAM_TOKEN_KEY" -Encoding ascii
}
$Port = ([uri]$env:POSTGRES_ADMIN_URL).Port
if (!(Test-Path -LiteralPath (Join-Path $pgData 'PG_VERSION'))) {
    $ownerSecret = ([uri]$env:POSTGRES_ADMIN_URL).UserInfo.Split(':',2)[1]
    $passwordFile = Join-Path $local 'initdb-password'
    [IO.File]::WriteAllText($passwordFile, $ownerSecret)
    try {
        Invoke-Checked (Join-Path $PgBin 'initdb.exe') @('-D',$pgData,'-U','crm_owner','-E','UTF8','--no-locale','-A','scram-sha-256',"--pwfile=$passwordFile")
        Add-Content -LiteralPath (Join-Path $pgData 'postgresql.conf') -Value @("listen_addresses = '127.0.0.1'", "port = $Port")
    } finally {
        Remove-Item -LiteralPath $passwordFile -Force -ErrorAction SilentlyContinue
    }
}
& (Join-Path $PgBin 'pg_ctl.exe') status -D $pgData | Out-Null
if ($LASTEXITCODE -ne 0) {
    Invoke-Checked (Join-Path $PgBin 'pg_ctl.exe') @('start','-D',$pgData,'-l',(Join-Path $local 'postgres.log'),'-w')
}
if (!(Test-Path -LiteralPath (Join-Path $local 'bootstrapped'))) {
    Invoke-Checked $python @('scripts/bootstrap-db.py')
    [IO.File]::WriteAllText((Join-Path $local 'bootstrapped'), 'ok')
}
Invoke-Checked $python @('-m','crm.migrate')
Write-Output "Smart CRM PostgreSQL is ready on loopback port $Port."
