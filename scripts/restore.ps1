param([Parameter(Mandatory)][string]$Backup)
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath $Backup).Path
Set-Location (Split-Path -Parent $PSScriptRoot)
$id = [guid]::NewGuid().ToString('N')
$name = "tecno-restore-$id"
$credential = [guid]::NewGuid().ToString('N')
$release = 'postgres:16-bookworm'
docker run --detach --rm --network none --name $name --env POSTGRES_USER=tecno --env POSTGRES_DB=recuperacion --env "POSTGRES_PASSWORD=$credential" $release | Out-Null
if ($LASTEXITCODE) { throw 'No se pudo iniciar PostgreSQL aislado.' }
try {
    $ready = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        docker exec $name pg_isready -h 127.0.0.1 -U tecno -d recuperacion | Out-Null
        if (-not $LASTEXITCODE) { $ready = $true; break }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) { throw 'PostgreSQL aislado no está disponible.' }
    docker cp "$source" "${name}:/tmp/backup.dump"
    if ($LASTEXITCODE) { throw 'Falló la copia del respaldo al entorno aislado.' }
    docker exec $name pg_restore -U tecno -d recuperacion --no-owner --no-privileges --exit-on-error --single-transaction /tmp/backup.dump
    if ($LASTEXITCODE) { throw 'Falló pg_restore.' }
    $sql = @"
SELECT (SELECT count(*) FROM sucursales) AS sucursales,
       (SELECT count(*) FROM productos) AS productos,
       (SELECT count(*) FROM usuarios) AS usuarios,
       (SELECT count(*) FROM inventario) AS inventarios,
       (SELECT count(*) FROM pedidos) AS pedidos,
       (SELECT count(*) FROM detalle_pedido) AS lineas,
       (SELECT count(*) FROM movimientos_inventario) AS movimientos,
       (SELECT count(*) FROM inventario i WHERE i.existencia <> (SELECT coalesce(sum(cantidad),0) FROM movimientos_inventario m WHERE (m.producto_id,m.sucursal_id)=(i.producto_id,i.sucursal_id))) AS diferencias_stock,
       (SELECT count(*) FROM pedidos p WHERE p.total <> (SELECT coalesce(sum(cantidad*precio_unitario),0) FROM detalle_pedido d WHERE d.pedido_id=p.id)) AS diferencias_totales;
"@
    docker exec $name psql -X -U tecno -d recuperacion -v ON_ERROR_STOP=1 -c $sql
    if ($LASTEXITCODE) { throw 'Falló la verificación de datos.' }
    $check = docker exec $name psql -X -A -t -U tecno -d recuperacion -v ON_ERROR_STOP=1 -c $sql
    if ($LASTEXITCODE -or $check -notmatch '\|0\|0$') { throw 'La restauración presenta diferencias de integridad.' }
} finally {
    docker stop $name | Out-Null
}
