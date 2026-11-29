# Estado del prototipo

Verificación local del **29 de noviembre de 2026**. El prototipo arrancó con Docker Compose, ejecutó migraciones e inicializó el bucket privado de MinIO. La tienda queda disponible en [http://localhost:8080](http://localhost:8080) mientras los contenedores sigan levantados.

## Implementación local verificada

- React, TypeScript, FastAPI y PostgreSQL 16 con catálogo, registro, cinco roles, inventario, pedidos, administración y tablero. La semilla inicial contiene 200 productos, cinco sucursales, 50 clientes y cuatro cuentas de personal. Los flujos de navegador agregan datos ficticios.
- Pedidos de varias líneas y ajustes con bloqueo transaccional. La prueba observó dos conexiones PostgreSQL en espera por la última unidad. La API confirmó un pedido, rechazó el otro con 409 y registró una sola salida. El stock de otra sucursal conservó su valor.
- MinIO sirvió originales privados versionados. La API generó WebP con el procesador de Lambda y Chromium la mostró. Una carga inválida se rechazó y la lectura directa sin firma devolvió 403.
- 12 pruebas Pytest con Python 3.12, cuatro pruebas Vitest y tres flujos Chromium. Se ejecutaron linters, compilaciones, empaquetado Lambda y auditorías. La suite Python registra un aviso de obsolescencia de la integración Starlette con httpx en el entorno de pruebas.
- Los resultados de carga, recuperación, respaldo y pruebas individuales están en el [registro de pruebas](evidencias/Evidencia_08/resultados.md).

## Simulaciones

- El disparador de imágenes se simula en local. El evento se construye al confirmar una carga y procesa datos reales en MinIO con el mismo código que se empaqueta para Lambda.
- Terraform validó bootstrap, laboratorio y producción mediante un proveedor simulado. Las pruebas de reescritura de CloudFront ejecutaron el código de sus funciones localmente.
- La falla controlada se realizó sobre la API de Compose. La continuidad con ECS y dos tareas requiere un ensayo en AWS. El incidente de campaña es un ejercicio de análisis.

## Verificado en AWS (29 de noviembre de 2026)

- Terraform desplegó el perfil de laboratorio en `us-east-1`. Alembic y la semilla corrieron como tareas Fargate.
- PR-01 a PR-12 se ejecutaron contra la aplicación real. PR-04 se corrió a escala reducida: 50 usuarios durante 120 s, 5 251 solicitudes, cero fallas y p95 del catálogo de 130 ms. No se alcanzó el escenario de 200 usuarios durante 10 minutos.
- Se detuvo una tarea ECS y el servicio respondió siempre 200 mientras la reemplazaba. La restauración PITR de RDS se comparó contra la base original. Una prueba roja deliberada en GitHub Actions detuvo el flujo y omitió el despliegue (PR-12).
- Terminada la evidencia, el laboratorio se destruyó (93 recursos) y se verificó que la cuenta quedó sin recursos del proyecto, salvo el snapshot final de RDS.
- Los resultados, capturas y desviaciones están en [Evidencias en AWS](evidencias/aws/README.md). La cuenta tiene plan gratuito de AWS, por lo que el laboratorio usa 1 día de retención de respaldos.

## Pendientes de cuenta AWS y GitHub

- Configurar el entorno protegido `aws-deploy` y probar un despliegue real desde GitHub. PR-12 ya se demostró: el run con fallo controlado detuvo el flujo y omitió `deploy`.
- Medir disponibilidad mensual, RPO y RTO. PITR funcionó, pero no se cronometró. Provocar una alarma para ver llegar el correo de SNS.
- Contrastar la estimación de costos con el gasto observado, que Cost Explorer tarda hasta 24 horas en reflejar. Repetir la validación en el Learner Lab o la cuenta de la entrega, si son distintos.
- Ejecutar la carga completa de 200 usuarios durante 10 minutos si se requiere. El laboratorio ya se destruyó y habría que volver a desplegarlo.

Las decisiones técnicas y las diferencias con el expediente están en [decisiones](decisiones.md).
