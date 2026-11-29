# Capturas de aplicación e infraestructura

Las capturas locales se obtienen con Playwright y el origen de Docker Compose. Antes de capturar, usa exclusivamente cuentas y archivos ficticios. Las capturas de AWS quedan pendientes del laboratorio autorizado.

- [Catálogo de escritorio](catalogo-escritorio.png) y [catálogo móvil](catalogo-movil.png).
- [Pedido confirmado](pedido-confirmado.png).
- [Miniatura y existencia por sucursal](miniatura-catalogo.png).
- [Tablero gerencial](tablero-gerencial.png).

| Recurso | Pantalla para documentar | Confirmación |
|---|---|---|
| Aplicación | Catálogo móvil, detalle con disponibilidad y miniatura, pedido confirmado, inventario, gerencia | Resultado visible y respuesta de API consistente |
| ECS y ALB | Servicio, tareas por zona, revisión de imagen, destinos y health | Dos tareas sanas. Diagnóstico al detener una tarea de laboratorio permitida |
| ECR | Tags y estado de escaneo | SHA exacto usado por ECS |
| VPC | Subredes, rutas y relaciones entre grupos de seguridad | Subredes de RDS privadas y SG acotados |
| S3 | Block Public Access, versionado, prefijo de originales y miniaturas | Lectura por CloudFront limitada y objetos presentes |
| RDS | Clase, Multi-AZ según perfil, acceso público deshabilitado, backups | Estado, retención y prueba autorizada |
| Lambda | Runtime, memoria, notificación y logs | Procesa original y ofrece WebP |
| CloudWatch y SNS | Dashboard, historial de alarma y confirmación de suscripción | Métricas reales de la cuenta y notificación confirmada |
| CloudFront | Distribución, comportamientos, OAC y HTTPS | Ruta profunda carga y errores API conservan su código |

Conserva fecha, región, servicio y estado de verificación junto a cada captura. Oculta datos de cuenta, correos, claves y URLs firmadas. Las imágenes de tienda son datos de demostración.
