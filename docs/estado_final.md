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

## Pendientes de cuenta AWS y GitHub

- Validar permisos de Learner Lab, costos regionales, secretos, redes y roles. Ejecutar el bootstrap y verificar los recursos y la conectividad en una sesión autorizada.
- Capturar CloudWatch, SNS, ECR, ECS, ALB, RDS, S3, CloudFront y la invocación real de Lambda. Ensayar reemplazo de una tarea, recuperación PITR y acceso de red con permiso.
- Configurar el repositorio y el entorno protegido de GitHub, ejecutar CI y demostrar con PR-12 que un fallo bloquea despliegue. Los tiempos de despliegue en AWS, disponibilidad mensual, RPO y RTO quedan por medir.
- Completar una estimación actual en la región elegida y el paquete de evidencias de la entrega académica.

Las decisiones técnicas y las diferencias con el expediente están en [decisiones](decisiones.md).
