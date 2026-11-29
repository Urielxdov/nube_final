# TecnoSoluciones Global

Prototipo académico de comercio electrónico para Servicios en la Nube del Instituto Tecnológico de León. El catálogo, el inventario de cinco sucursales, el carrito, los pedidos y el tablero consultan la API. Los pedidos son ficticios y la aplicación usa pesos mexicanos.

## Arranque local

Requisitos: Docker Desktop o Docker Engine con Compose v2, acceso a los registros públicos para el primer build y los puertos locales 8080 y 9000 disponibles. La primera compilación incluye MinIO Community desde su código fuente.

**Windows**

```powershell
powershell -NoProfile -File scripts/setup.ps1
```

**Linux o macOS**

```bash
bash scripts/setup.sh
```

El script genera `.env` si el archivo aún no existe. Compose espera a PostgreSQL 16 y a MinIO, luego ejecuta Alembic, activa el versionado del bucket privado y prepara los datos de demostración. Los datos persisten en dos volúmenes. Puedes volver a ejecutar la inicialización sin duplicarlos.

| Acceso | Dirección |
|---|---|
| Tienda | [http://localhost:8080](http://localhost:8080) |
| Swagger interactivo | [http://localhost:8080/api/docs](http://localhost:8080/api/docs) |
| OpenAPI | [http://localhost:8080/api/openapi.json](http://localhost:8080/api/openapi.json) |
| Estado de API | [http://localhost:8080/api/health](http://localhost:8080/api/health) |
| Endpoint local de objetos firmados | `http://localhost:9000` |

Las cuentas ficticias son `cliente@example.com`, `vendedor@example.com`, `almacenista@example.com`, `admin@example.com` y `gerencia@example.com`. Usa el valor local de `DEMO_PASSWORD` de `.env`. Para cambiar de rol, cierra sesión y vuelve a entrar. Abre la app como `localhost` para que coincida con el origen configurado de la carga de imágenes. Si cambias puertos, actualiza también `WEB_ORIGIN` y `S3_PUBLIC_ENDPOINT`. Mantén `.env` fuera de Git.

## Comprobaciones

```powershell
python scripts/smoke.py
docker compose run --build --rm tests
Set-Location frontend
npm ci
npm run lint
npm run build
npm test
Set-Location ..
terraform -chdir=infra fmt -check -recursive
terraform -chdir=infra init -backend=false
terraform -chdir=infra validate
terraform -chdir=infra test
```

Para Playwright, copia `DEMO_PASSWORD` al entorno desde `.env` sin imprimirlo. Parte de datos de desarrollo. Los flujos escriben un cliente, un pedido y una imagen en los contenedores locales.

```powershell
$env:DEMO_PASSWORD = ((Get-Content .env | Where-Object { $_.StartsWith('DEMO_PASSWORD=') }) -split '=',2)[1]
Set-Location frontend
npx playwright install chromium
npm run test:e2e
Set-Location ..
```

Los tests de API crean y limpian datos dentro de una base aislada cuyo nombre termina en `_test`. Para detener el laboratorio, usa `docker compose down` y deja los volúmenes disponibles para el próximo arranque.

## Implementación y documentación

- [Decisiones y diferencias con el expediente](docs/decisiones.md)
- [Arquitectura, entidades y rutas de red](docs/arquitectura.md)
- [Procedimientos operativos, respaldo y demo](docs/operacion.md)
- [Pruebas, mediciones y evidencias](docs/evidencias/README.md)
- [Escenario académico de incidente](docs/incidente_simulado.md)
- [Estimación y supuestos de costos](docs/costos.md)
- [Terraform y despliegue AWS](infra/README.md)
- [Estado verificado y pendientes](docs/estado_final.md)
