$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
function New-LabSecret {
    $bytes = New-Object byte[] 24
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    return [System.BitConverter]::ToString($bytes).Replace('-', '').ToLowerInvariant()
}
if (-not (Test-Path -LiteralPath '.env')) {
    $values = @(
        "POSTGRES_PASSWORD=$(New-LabSecret)"
        "JWT_SECRET=$(New-LabSecret)"
        "S3_ACCESS_KEY=tecno-local"
        "S3_SECRET_KEY=$(New-LabSecret)"
        "DEMO_PASSWORD=A9!$(New-LabSecret)"
        "WEB_PORT=8080"
        "MINIO_PORT=9000"
        "WEB_ORIGIN=http://localhost:8080"
        "S3_PUBLIC_ENDPOINT=http://localhost:9000"
    )
    [System.IO.File]::WriteAllLines((Join-Path (Get-Location) '.env'), $values, [System.Text.UTF8Encoding]::new($false))
    Write-Output 'Se creó .env. La contraseña exclusiva de demo está en DEMO_PASSWORD.'
}
docker compose up --build --wait
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Write-Output 'Tienda disponible en http://localhost:8080'
Write-Output 'API disponible en http://localhost:8080/api/docs'
