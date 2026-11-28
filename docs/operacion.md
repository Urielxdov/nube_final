# Operación y demostración

## Guion de 10 a 15 minutos

| Minuto | Acción y verificación |
|---|---|
| 0–2 | Expón el problema, la arquitectura y los límites de lab. Muestra `/api/health`. |
| 2–5 | Filtra el catálogo, abre un producto y compara dos sucursales. Registra un cliente ficticio, agrega productos y confirma un pedido. Muestra historial y disminución de la existencia. |
| 5–8 | Entra como almacenista y ajusta su sucursal. Muestra un rechazo al intentar ajustar otra por la API. Con admin, crea un producto y carga un PNG, JPEG o WebP. Abre la miniatura del catálogo. |
| 8–10 | Entra como gerencia y revisa ventas diarias, ventas por sucursal, top 10 y stock bajo. Explica riesgos de IAM y diferencias del entorno. |
| 10–13 | Presenta la prueba de concurrencia, restauración, Terraform, pipeline y configuración de alertas. Consulta el índice para las evidencias de cada ambiente. |
| 13–15 | Expón costos, qué queda pendiente en AWS y las acciones del incidente simulado. |

## Respaldo y restauración local

```powershell
powershell -NoProfile -File scripts/backup.ps1 -OutputPath .local/demo.dump
powershell -NoProfile -File scripts/restore.ps1 -Backup .local/demo.dump
```

El respaldo usa `pg_dump -Fc`. La restauración crea un PostgreSQL 16 temporal sin red, muestra conteos y comprueba stock contra movimientos y totales contra el detalle. Conserva el archivo fuera de repositorios, con acceso limitado. El dump contiene hashes y correos ficticios incluso en la demo. Las imágenes están en MinIO y requieren su propio respaldo si se quiere recuperar catálogo y medios juntos.

## Recuperación AWS

1. **Detectar y delimitar.** Usa el tablero TecnoSoluciones-Operacion. Recorre CloudFront, ALB, ECS y RDS. Correlaciona el minuto del incidente y los identificadores de solicitud. Revisa por separado 5xx de CloudFront y de destinos ALB.
2. **Contener.** Si una tarea falla, verifica retirada del target y el reemplazo; si ocurre tras una publicación, espera el circuit breaker o recupera la task definition anterior. Limita capacidad a lo aprobado en el perfil.
3. **Recuperar.** Si hubo corrupción, congela las mutaciones y restaura RDS por PITR a una instancia aislada. Valida integridad e historial, rota o repunta el secreto y cambia el destino tras aprobación. Antes de migraciones conserva snapshot. [Restauración PITR de RDS](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PIT.html).
4. **Verificar.** Ejecuta health, catálogo, un pedido controlado, filtra los 5xx y registra nueva capacidad. Mide desde detección hasta recuperación. Valida el correo de SNS tras confirmar su suscripción.
5. **Aprender.** Registra impacto, cronología, causa confirmada, acciones y responsables.

El respaldo automático de RDS conserva siete días en lab y 35 en producción. Programa una exportación lógica semanal desde un cliente PostgreSQL 16 autorizado en la red privada, con credenciales de respaldo, certificado de RDS y `sslmode=verify-full`. Deposítala bajo `s3://<bucket-respaldos>/postgres/` por un rol limitado al prefijo. El ciclo de vida prepara Glacier tras 30 días y expiración a 180. El RPO del respaldo semanal puede ser de hasta siete días. El objetivo RPO de cinco minutos corresponde a PITR y requiere medición. El objetivo RTO de una hora requiere un ensayo del ambiente cloud.

## Seguridad y controles

| Rol | Catálogo y stock | Pedidos | Cambios | Tablero |
|---|---|---|---|---|
| Cliente | Lectura | Crear y ver los propios | — | — |
| Vendedor | Lectura de todas las sucursales | Crear y ver los de la suya | — | — |
| Almacenista | Lectura | Ver los de la suya | Ajustar su inventario | — |
| Admin | Lectura y catálogo completo | Ver todos | Productos, imágenes, roles y ajustes | Lectura |
| Gerencia | Lectura | Ver todos | — | Lectura |

Los logs registran ruta parametrizada, estado, duración, ID de solicitud y actor cuando se autentica. Usa solo consultas conocidas en una sesión autorizada. Omite correos, tokens, claves, políticas firmadas y hosts internos sensibles al preparar capturas.

| Riesgo académico | Prob. / impacto sobre 5 | Tratamiento |
|---|---|---|
| Exposición de datos | 3 / 5 | SGs de flujo acotado, RDS privado, S3 con OAC, pruebas de permisos |
| Fuga de credenciales | 3 / 5 | Secrets Manager, OIDC o sesión corta, MFA humano, excluir `.env` |
| Pérdida de pedidos | 2 / 5 | Transacciones, auditoría, PITR, respaldo y ensayo aislado |
| Degradación en campaña | 3 / 4 | Alarmas y capacidad acotada, pruebas progresivas de laboratorio |
| Dependencias vulnerables | 3 / 3 | Versiones fijadas y bloqueos de auditoría antes de desplegar |
| Crecimiento de costos | 3 / 3 | Etiquetado, avisos, revisar NAT, soporte y retención |

CI bloquea vulnerabilidades conocidas detectadas por pip-audit, npm de severidad alta o crítica y Trivy alta/crítica con solución publicada. Estudia los hallazgos sin solución y el soporte de las herramientas antes de una publicación. Los controles se vuelven a correr en cada PR. La operación real requiere revisar IAM, retención y aviso de privacidad con el equipo responsable.
