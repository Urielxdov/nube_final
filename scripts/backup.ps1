param([string]$OutputPath = "")
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
if (-not $OutputPath) { $OutputPath = "respaldos/tecno-$(Get-Date -Format 'yyyyMMdd-HHmmss').dump" }
$target = [IO.Path]::GetFullPath($OutputPath)
if (Test-Path -LiteralPath $target) { throw 'El archivo de destino ya existe.' }
[void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target))
$id = [guid]::NewGuid().ToString('N')
$remote = "/tmp/tecno-backup-$id.dump"
try {
    docker compose exec -T db pg_dump -U tecno -d tecno --no-owner --no-privileges -Fc -f $remote
    if ($LASTEXITCODE) { throw 'Falló pg_dump.' }
    docker compose cp "db:${remote}" "$target"
    if ($LASTEXITCODE) { throw 'Falló la copia del respaldo.' }
    Get-FileHash -Algorithm SHA256 -LiteralPath $target
} finally {
    docker compose exec -T db rm -f $remote
}
