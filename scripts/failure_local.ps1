$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$endpoint = 'http://localhost:8080/api/health'
function Get-HealthCode {
    curl.exe --silent --max-time 8 --output NUL --write-out '%{http_code}' $endpoint
}
if ((Get-HealthCode) -ne '200') { throw 'La API debe responder antes del ejercicio.' }
Write-Output 'Antes de la falla: HTTP 200.'
$apiId = docker compose ps --all --quiet api
if ($LASTEXITCODE -or $apiId -notmatch '^[0-9a-f]{12,64}$') { throw 'No se encontró el contenedor local de API.' }
$timer = [Diagnostics.Stopwatch]::StartNew()
try {
    docker compose stop api
    if ($LASTEXITCODE) { throw 'No pudo detenerse la API local.' }
    $failed = Get-HealthCode
    if ($failed -notin @('502', '503', '504')) { throw "Código durante la falla inesperado: $failed" }
    Write-Output "Durante la falla: HTTP $failed desde el proxy."
} finally {
    docker start $apiId | Out-Null
    if ($LASTEXITCODE) { throw 'No se pudo iniciar la API. Revisa docker compose logs api.' }
}
for ($attempt = 0; $attempt -lt 30; $attempt++) {
    if ((Get-HealthCode) -eq '200') {
        $timer.Stop()
        Write-Output ("Después de reanudar: HTTP 200. Tiempo de ejercicio: {0:N1} s." -f $timer.Elapsed.TotalSeconds)
        exit 0
    }
    Start-Sleep -Seconds 1
}
throw 'La API no recuperó health dentro de la ventana local.'
