param(
    [string]$PgBin = "D:\PostgreSQL\9.2.4\pgsql\bin",
    [string]$DbHost = "127.0.0.1",
    [string]$DbPort = "5432",
    [string]$DbUser = "postgres",
    [string]$DbPassword = "score_sys",
    [string]$DbName = "score_sys_demo",
    [string]$SchemaSqlPath = ""
)

if ($DbName -ne "score_sys_demo") {
    throw "Safety stop: this script may only recreate score_sys_demo."
}

$backendRoot = Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")
if ([string]::IsNullOrWhiteSpace($SchemaSqlPath)) {
    $sqlFile = Join-Path $backendRoot "database\scoring_system_pgsql.sql"
}
else {
    $sqlFile = (Resolve-Path -LiteralPath $SchemaSqlPath).Path
}
if (-not (Test-Path -LiteralPath $sqlFile)) { throw "schema sql file not found: $sqlFile" }

$python = Join-Path $backendRoot ".venv\Scripts\python.exe"
$manage = Join-Path $backendRoot "manage.py"
$env:PGPASSWORD = $DbPassword

$pidColumnOutput = & (Join-Path $PgBin "psql.exe") -h $DbHost -p $DbPort -U $DbUser -d postgres -Atc "SELECT column_name FROM information_schema.columns WHERE table_schema = 'pg_catalog' AND table_name = 'pg_stat_activity' AND column_name IN ('pid', 'procpid') ORDER BY CASE WHEN column_name = 'pid' THEN 0 ELSE 1 END LIMIT 1;"
if ($LASTEXITCODE -ne 0) { throw "connect postgres failed; please start local PostgreSQL 9.2.4 first" }
$pidColumn = ($pidColumnOutput | Select-Object -First 1).Trim()
if ([string]::IsNullOrWhiteSpace($pidColumn)) { throw "detect pg_stat_activity pid column failed" }

& (Join-Path $PgBin "psql.exe") -h $DbHost -p $DbPort -U $DbUser -d postgres -v ON_ERROR_STOP=1 -c "SELECT pg_terminate_backend($pidColumn) FROM pg_stat_activity WHERE datname = '$DbName' AND $pidColumn <> pg_backend_pid();"
if ($LASTEXITCODE -ne 0) { throw "terminate existing demo database sessions failed" }

& (Join-Path $PgBin "dropdb.exe") -h $DbHost -p $DbPort -U $DbUser --if-exists $DbName
if ($LASTEXITCODE -ne 0) { throw "dropdb failed" }

& (Join-Path $PgBin "createdb.exe") -h $DbHost -p $DbPort -U $DbUser $DbName
if ($LASTEXITCODE -ne 0) { throw "createdb failed" }

& (Join-Path $PgBin "psql.exe") -h $DbHost -p $DbPort -U $DbUser -d $DbName -v ON_ERROR_STOP=1 -f $sqlFile
if ($LASTEXITCODE -ne 0) { throw "schema import failed" }

Push-Location $backendRoot
try {
    & $python $manage seed_demo_data
    if ($LASTEXITCODE -ne 0) { throw "demo seed failed" }
}
finally {
    Pop-Location
}

Write-Host "score_sys_demo recreated and seeded."
