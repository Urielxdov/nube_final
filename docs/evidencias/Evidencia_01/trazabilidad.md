# Trazabilidad de requisitos

La sección 5.10 del expediente corregido agrupa las funciones demostrables de la tienda. La tabla vincula los nueve requisitos detallados con código y pruebas. Los manuales de Servicios en la Nube también evalúan la operación, la seguridad, la automatización y el análisis de costos.

| Funcional | Módulos | Comprobación |
|---|---|---|
| RF-01 Registro y acceso | `app/routers/auth.py`, `app/auth.py`, `frontend/src/access.tsx` | PR-06 y flujo de registro Playwright |
| RF-02 Catálogo e imágenes | `app/routers/catalog.py`, `frontend/src/catalog.tsx` | PR-02 y PR-09 |
| RF-03 Existencias por sucursal | `app/routers/inventory.py`, catálogo y panel inventario | PR-02, ER y consulta móvil |
| RF-04 Ajuste auditable | `app/routers/inventory.py`, `frontend/src/staff.tsx` | PR-07, PR-08 y comprobación de respaldo |
| RF-05 Pedido completo | `app/routers/orders.py`, `frontend/src/orders.tsx` | PR-03, PR-08 y rollback de varias líneas |
| RF-06 Carga y miniatura | `app/routers/images.py`, `lambda/miniaturas/handler.py`, frontend de administración | PR-09 |
| RF-07 Tablero | `app/routers/management.py` y `frontend/src/dashboard.tsx` | Agregación SQL verificada con Pytest y visualización en Chromium |
| RF-08 Administración de productos | `app/routers/catalog.py`, `frontend/src/staff.tsx` | Altas, edición, SKU duplicado y baja en Pytest |
| RF-09 Historial | `app/routers/orders.py`, `frontend/src/orders.tsx` | PR-03, PR-07 y scopes por rol |

| Objetivo no funcional | Control y verificación |
|---|---|
| 99.9 % mensual | Health, destinos y tareas distribuidas. Requiere monitoreo mensual de AWS. |
| p95 catálogo inferior a 800 ms | Informe de carga local. Se necesita medición a la escala aprobada por el equipo. |
| RPO ≤ 5 minutos y RTO ≤ 1 hora | Configuración PITR y procedimiento. Restauración lógica local verificada por separado. |
| Escalamiento | Terraform con política CPU, mínimo y máximo. Simulación de perfiles y verificación real pendiente. |
| Seguridad | JWT, bcrypt, RBAC, RDS privado y TLS verificado, S3 privado. Pruebas de permisos y objetos locales. |
| Despliegue inferior a 15 minutos | Pipeline reproducible. Medición AWS pendiente. |
| Logs centralizados | Logs de aplicación y definición de CloudWatch, con exportación de evidencia local. |
| Respaldo y auditoría | Dump aislado, movimientos y precios históricos. Verificación real de RDS y S3 pendiente. |
