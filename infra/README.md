# Infraestructura AWS

Los archivos Terraform definen perfiles de laboratorio y producción. La configuración sin plataforma prepara ECR. Los valores de ejemplo usan nombres reservados para edición. Verifica costos, disponibilidad, etiquetas de presupuesto y permisos efectivos en la cuenta real antes de autorizar cambios.

## Validación sin cuenta

```sh
terraform -chdir=infra fmt -check -recursive
terraform -chdir=infra init -backend=false
terraform -chdir=infra validate
terraform -chdir=infra test
python scripts/package_lambda.py
```

Los tests de Terraform usan proveedores simulados. El ZIP instala ruedas Linux x86_64 para Python 3.12. La plataforma AWS activa Lambda solo con `enable_lambda=true` y con el ZIP disponible. La falta de Lambda en un laboratorio restringido deja la miniatura pendiente y la aplicación muestra el marcador de categoría.

## Secuencia de aprovisionamiento autorizada

1. Revisar con el responsable el alcance de AWS Academy, `iam:PassRole`, rol de ejecución de ECS, confianza de ECS y Lambda, lectura de Secrets Manager, restricciones de AWS Budgets, endpoints regionales y costos. En lab configura `existing_task_role_arn`. Puedes declarar roles preexistentes distintos con `existing_execution_role_arn` y `existing_lambda_role_arn`. El perfil de laboratorio conserva dos tareas y subredes separadas por capa y zona.
2. Preparar un estado remoto S3 versionado y cifrado, con acceso limitado y bloqueo con `use_lockfile=true` para entornos compartidos. Usar una cuenta y estado separados por perfil. Para inicializar el backend en una copia autorizada, agregar la declaración `backend "s3" {}` en un archivo local excluido y pasar parámetros no secretos por un archivo propio. La cabecera del origen está en el estado, aunque su variable sea sensible. Usar AWS CLI con sesión temporal en laboratorio.
3. Preparar el repositorio ECR con `enable_platform=false`. Publicar una primera imagen x86_64 etiquetada con el SHA Git. En el siguiente plan activar `enable_platform` y dejar `image_sha` vacío mientras se prepara RDS, ALB y S3. Inyectar `TF_VAR_origin_header_secret` con un valor aleatorio, configurar el ARN del JWT de Secrets Manager y generar el ZIP. Revisar cada plan y su presupuesto con el responsable.
4. Para preparar RDS, ejecutar una tarea Fargate aislada en subredes app, con `sg-app`, sin IP pública, usando la imagen ECR, el rol de ejecución autorizado y el secreto maestro de RDS como `DB_CREDENTIALS`. Inyectar `APP_ENV`, `JWT_SECRET`, `DB_HOST`, `DB_NAME`, `WEB_ORIGIN=https://<cloudfront>`, `S3_REGION`, `S3_BUCKET` y ejecutar `["alembic","upgrade","head"]`. Verificar código de salida 0 y logs. En lab los datos ficticios requieren una tarea separada `["python","-m","app.seed","--allow-lab"]` con `DEMO_PASSWORD` inyectada por Secrets Manager. En producción provisionar sucursales validadas por el operador e inicializar la primera cuenta administrativa en una sesión privada e interactiva con `python -m app.bootstrap_admin <correo>`.
5. En producción, aprovisionar el rol LOGIN PostgreSQL `tecno_app` desde una sesión autorizada en la red privada. Establecer la contraseña sin historial con `\\password tecno_app`, aplicar [los permisos SQL](../scripts/db_app_access.sql) y cargar JSON `{"username":"tecno_app","password":"…"}` en Secrets Manager por un canal aprobado. Pasar su ARN como `application_database_secret_arn`. Definir DNS público de `origin_hostname` apuntando al ALB y el ACM regional de ese hostname. El viewer usa HTTPS con el dominio administrado de CloudFront.
6. Activar `image_sha` con la etiqueta ya publicada. Revisar health y estabilidad del servicio, y después subir el frontend. Tomar un snapshot antes de migraciones. La aplicación usa `verify-full` con la CA de RDS. El tramo CloudFront→ALB usa HTTP en lab, restringido por lista administrada y cabecera de origen, y HTTPS en producción. ALB→ECS usa HTTP dentro de la red privada. [Restricción de origen ALB](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/restrict-access-to-load-balancer.html).

En AWS, OAC autoriza a la distribución para leer el frontend y únicamente el prefijo de miniaturas de imágenes. Las fechas de retención y clases de RDS están en `database.tf`. RDS usa un secreto maestro administrado por AWS. Al rotar el secreto o el JWT, inicia un nuevo despliegue de ECS para volver a inyectarlo. Evalúa el costo y disponibilidad de métricas CloudFront adicionales antes de activarlas.

## GitHub Actions

Crea un entorno protegido llamado `aws-deploy`, limita su rama a `main` y configura revisores requeridos cuando el plan de GitHub lo permita. Mantén `AWS_DEPLOY_ENABLED=false` hasta que el entorno esté protegido y aprobado. En producción el rol federado debe restringir la confianza al repositorio, la audiencia `sts.amazonaws.com` y el entorno `aws-deploy`. [Protección de entornos GitHub](https://docs.github.com/en/actions/concepts/workflows-and-actions/deployment-environments).

| Configuración | Valores |
|---|---|
| Variables del repositorio | `AWS_DEPLOY_ENABLED` |
| Variables de entorno comunes | `AWS_REGION`, `ECS_CLUSTER`, `ECS_SERVICE`, `PRIVATE_SUBNETS` separadas por coma, `APP_SECURITY_GROUP`, `MIGRATION_DB_SECRET_ARN`, `WEB_BUCKET`, `CLOUDFRONT_ID`, `BASE_URL` |
| Producción | `AWS_AUTH_MODE=oidc` y `AWS_DEPLOY_ROLE_ARN` |
| Lab | `AWS_AUTH_MODE=lab` y secretos `LAB_ACCESS_KEY`, `LAB_SECRET_KEY`, `LAB_SESSION_TOKEN` |

El rol de CI requiere permisos sobre el repositorio ECR, la familia/cluster de ECS, `iam:PassRole` limitado al rol específico de la tarea y ejecución, el prefijo de frontend en S3 y la distribución CloudFront. En producción aplica además la política de acceso correspondiente a KMS si se habilitan claves propias.

El flujo espera a Alembic antes de actualizar ECS. Espera estabilidad y comprueba que la revisión activa sea la nueva. Sube primero assets y luego `index.html`, e invalida CloudFront antes del smoke. No borra assets de versiones previas durante la publicación. Para revertir tras una prueba fallida, reutiliza la definición anterior y la versión previa de `index.html`, invalida CloudFront y repite el smoke. Usa migraciones expandir/contraer, dejando convivir ambas versiones de la API. La restauración de datos es un procedimiento separado.

Antes de limpiar un laboratorio revisa región, cuenta, etiquetas, plan, backups y dueño del estado. Mantén el snapshot final. Los buckets y ECR requieren una revisión manual de su contenido y autorización para modificaciones destructivas. En producción conserva la protección contra eliminación del ALB y la base de datos.
