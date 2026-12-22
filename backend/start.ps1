param([switch]$DatabaseOnly)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$base = Join-Path $env:LOCALAPPDATA "CodeDocAI"
$data = Join-Path $base "postgres"
if ((Test-Path "$data/PG_VERSION") -and (Select-String -Quiet -Path .env -Pattern "^DATABASE_URL=.*@127\.0\.0\.1:55439/codedocai\b")) {
    pg_ctl -D $data status | Out-Null
    if ($LASTEXITCODE -ne 0) {
        pg_ctl -D $data -l (Join-Path $base 'postgres.log') -w start
        if ($LASTEXITCODE -ne 0) { throw "PostgreSQL could not start." }
    }
    Write-Host "Local PostgreSQL is running."
}
if (!$DatabaseOnly) {
    .\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
}
