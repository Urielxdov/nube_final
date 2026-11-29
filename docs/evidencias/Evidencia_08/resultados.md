# Resultados PR-01 a PR-12

Ejecución local del **29 de noviembre de 2026**. Docker Desktop ejecutó FastAPI en Python 3.12, PostgreSQL 16, Nginx y MinIO Community compilado desde fuente. Se usaron datos ficticios y Chromium local.

| Prueba | Procedimiento y criterio esperado | Resultado observado | Estado y archivo |
|---|---|---|---|
| PR-01 Acceso | `python scripts/smoke.py` y Chromium. SPA, ruta profunda y health 200 | La SPA y `/inventario` respondieron desde el proxy. Health incluyó identificador de instancia | Verificado local. HTTPS de CloudFront pendiente |
| PR-02 Catálogo | `docker compose run --rm tests` y navegador de 390 px. Buscar, filtrar, paginar y ver stock | 200 productos iniciales, cinco sucursales, páginas disjuntas, búsqueda por SKU y filtro de categoría | Verificado. [Pytest](pytest.txt), [móvil](../Evidencia_04/catalogo-movil.png) |
| PR-03 Pedido | Registrar con dos líneas consolidadas y confirmar persistencia | 201, importe calculado, detalle, descuento de existencia y salida auditada. Reintento con misma clave obtuvo 200. Un pedido multirrenglón sin stock obtuvo 409 sin cambios parciales | Verificado. [Pytest](pytest.txt), [pedido en Chromium](../Evidencia_04/pedido-confirmado.png) |
| PR-04 Carga | Locust en loopback. 25 usuarios, rampa 5/s, duración 60 s | 1 368 solicitudes, cero fallas, 23.02 req/s. Catálogo p95 de 11 ms y p99 de 2 100 ms | Verificado a escala local. [Cierre de ejecución](locust.txt), [último muestreo CSV](locust_stats.csv) |
| PR-05 Falla | `powershell -NoProfile -File scripts/failure_local.ps1`. Detener y reanudar API | Health 200 antes, proxy 502 durante falla y 200 después. Ejercicio completo de 5.0 s | Simulación local verificada. [Salida](falla_local.txt). Reemplazo de tareas ECS pendiente |
| PR-06 Login | Usuario válido, inválido, bloqueo y JWT vencido | JWT válido. 401 uniforme en intentos inválidos, bloqueo tras cinco fallos, desbloqueo simulado ajustando el reloj de la cuenta y 401 con JWT vencido | Verificado. [Pytest](pytest.txt) |
| PR-07 Autorización | Probar productos, usuarios, reportes e inventario con roles cruzados | 403 para mutación o consulta sin permiso. 404 para pedidos fuera de alcance. Cambios de rol efectivos con la misma credencial JWT | Verificado. [Pytest](pytest.txt) |
| PR-08 Concurrencia | Dos peticiones a la última pieza. Confirmar dos sesiones PostgreSQL esperando lock | Un 201 y un 409. Un solo pedido, detalle y salida adicionales. Stock final cero, sucursal distinta intacta. Dos ajustes simultáneos tuvieron solo un cambio auditado | Verificado. [Pytest](pytest.txt) |
| PR-09 Imagen | Cargar original por POST firmado, confirmar y consultar WebP en la app | Archivo inválido rechazado. Chromium mostró la miniatura. GET directo sin firma devolvió 403. El procesador verifica proporción y eventos duplicados | Verificado MinIO con disparador local simulado. [Captura](../Evidencia_04/miniatura-catalogo.png), [Pytest](pytest.txt) |
| PR-10 Red | `terraform test`, comprobar acceso público deshabilitado y SG. Ensayo cloud autorizado después | Las pruebas lab/prod simularon RDS privado en subredes de datos. Prueba desde Internet y permisos efectivos pendientes | Simulado. [Pruebas Terraform](../../../infra/tests/profiles.tftest.hcl) |
| PR-11 Respaldo | `scripts/backup.ps1` y `scripts/restore.ps1` en PostgreSQL aislado | 5 sucursales, 200 productos, 57 usuarios, 1 000 inventarios, 102 pedidos, 202 líneas, 1 151 movimientos y cero diferencias de stock o totales | Verificado. [Salida](restauracion.txt). RDS PITR pendiente |
| PR-12 Pipeline | Actionlint local, luego correr `verify_failure_gate` en GitHub con entorno protegido | Actionlint pasó. El flujo define una prueba roja controlada y la dependencia del despliegue del job `test` | Revisión estática verificada. Run GitHub pendiente |

Las pruebas independientes confirmaron bloqueo de cinco intentos, rechazos de cantidades inválidas, unicidad de SKU, precio histórico, rollback, consistencia de la semilla y agregación de ventas. Resultados de suite: **12 Pytest**, **4 Vitest**, **3 Playwright** y **3 planes Terraform simulados**. Se repitió el flujo del tablero después de ajustar los ejes del gráfico. [Ejecución posterior](playwright-tablero.txt).

El ensayo de carga de un minuto limita el impacto sobre el equipo de desarrollo. Empezó después de reanudar la API y conserva los percentiles de cola. La consola registró el cierre de la ejecución. El último muestreo periódico del CSV capturó 1 364 solicitudes. El escenario de 200 usuarios durante diez minutos, la disponibilidad y los tiempos de recuperación de AWS requieren ensayos separados.

## Ejecución en AWS

El mismo día se repitieron las pruebas contra el laboratorio desplegado en AWS. El detalle, los comandos y las capturas están en [Evidencias en AWS](../aws/README.md). Resumen: PR-01 a PR-03 y PR-05 a PR-11 verificados en AWS, PR-04 a escala reducida (50 usuarios, 120 s, 0 fallas, p95 del catálogo 130 ms) y PR-12 verificado en GitHub Actions: un fallo controlado detuvo el flujo y el despliegue quedó omitido. El laboratorio se destruyó al terminar.

El caso de 25 000 usuarios está analizado en el [incidente simulado](../../incidente_simulado.md).
