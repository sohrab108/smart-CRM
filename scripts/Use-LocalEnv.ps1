param([switch]$IncludeOwner)
$crmLocalEnv = Join-Path (Split-Path $PSScriptRoot) '.local\windows.env'
$crmOwnerKeys = @('POSTGRES_ADMIN_URL','MIGRATION_DATABASE_URL','CRM_APP_PASSWORD')
foreach ($crmLocalLine in Get-Content -LiteralPath $crmLocalEnv -ErrorAction Stop) {
    $crmLocalKey,$crmLocalValue = $crmLocalLine -split '=',2
    if (!$IncludeOwner -and $crmLocalKey -in $crmOwnerKeys) {
        [Environment]::SetEnvironmentVariable($crmLocalKey,$null,'Process')
    } else {
        [Environment]::SetEnvironmentVariable($crmLocalKey,$crmLocalValue,'Process')
    }
}
