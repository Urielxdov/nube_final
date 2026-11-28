# Incidente académico durante campaña

Escenario hipotético del manual, sin ejecución de carga externa. La campaña reporta 25 000 usuarios concurrentes, CPU al 95 %, latencia de 5 s, 8 % de HTTP 500, disponibilidad mensual de 99.70 % y costos 40 % mayores. El equipo usaría estos datos para formular hipótesis y contrastarlas en CloudWatch.

## 1. Problema principal

La hipótesis inicial es saturación del camino API–PostgreSQL bajo tráfico de campaña. Antes de ampliar capacidad, confrontar CPU, salud y colas de ECS con el p95 de ALB, conexiones y esperas de RDS. Un 500 generado por el destino y un 502 emitido por el balanceador requieren diagnósticos distintos. Revisar también el último despliegue y cambios de tráfico.

## 2. Servicios y métricas

| Orden | Verificación |
|---|---|
| CloudFront | RPS, 5xx, cache hit de estáticos, distribución de rutas y comparación con el origen |
| ALB | Health, p95, solicitudes, códigos de balanceador y destino, latencia por minuto |
| ECS | CPU, memoria, tareas deseadas/en ejecución, motivos de detención, logs y último SHA |
| RDS | CPU, conexiones, latencia/IO, transacciones abiertas, locks, consultas frecuentes, almacenamiento |
| Lambda y S3 | Errores, duración, throttling y carga de imágenes para descartar degradación secundaria |
| Cost Explorer | Desglose por servicio y etiqueta, horas de cómputo y NAT, transferencia y logs |
| Seguridad | Fallos de login, eventos de IAM y señales de tráfico automatizado |

## 3. Recuperación

1. Registrar inicio, declarar incidente y pausar cambios de aplicación. Confirmar health, catálogo y un pedido de prueba autorizado.
2. Comparar despliegue, métricas y errores. Si el cambio de versión explica el inicio, volver a una tarea previamente sana con esquema compatible.
3. Si ECS satura con DB estable, escalar dentro del máximo autorizado. Si la DB concentra esperas o conexiones, contener tráfico público, revisar consultas y pool antes de aumentar tareas.
4. Si hay corrupción confirmada, restaurar RDS a un punto anterior en una instancia aislada. Validar conteos, totales, auditoría y roles antes de cambiar la conexión.
5. Observar las métricas durante 15 minutos como criterio del procedimiento. Objetivos de recuperación para el ejercicio: tareas sanas, p95 de catálogo inferior a 800 ms, 5xx por debajo de 1 % y pedidos íntegros. Registrar tiempos y causa observada cuando se ejecute un incidente real.

## 4. Prevención

Probar capacidad progresivamente en un entorno aislado, mantener límites de pools y dimensionar según resultados. Programar escalamiento de campaña con capacidad máxima explícita. Mantener recuperación de ECS, health checks y migraciones compatibles. Evaluar caché breve solo para catálogo público y sus filtros, además de assets e imágenes. Los pedidos, datos de usuario y consultas privadas conservan respuestas sin caché compartida.

## 5. Costos

Activar avisos al 80 % y 100 % del límite aprobado. Medir el costo marginal de tareas, ALB, NAT y egreso por campaña. Reducir capacidad adicional tras volver a demanda normal. Ajustar retención de logs y ciclo de vida de respaldos. Confirmar impacto financiero con Facturación y Pricing Calculator del perfil que se vaya a usar.

## 6. Seguridad

Correlacionar tráfico anómalo y fallos de inicio sin exponer JWT ni datos del usuario. Revisar Activity/CloudTrail y cambios en IAM desde una sesión con MFA. Usar controles de origen, TLS, rate limits del entorno y accesos mínimos. Si se confirma exposición, rotar credenciales afectadas, preservar los eventos y activar el proceso de reporte del equipo. El post-mortem documenta impacto, causa, validación y responsables.
