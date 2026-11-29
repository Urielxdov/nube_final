# Evidencias de la ejecución en AWS (laboratorio)

Verificación del **29 de noviembre de 2026**. Todo lo que aparece aquí se ejecutó en una cuenta real de AWS y se observó. Lo que no se ejecutó está marcado como *pendiente*.

- **Cuenta y región:** cuenta 843750514173, `us-east-1` (ID visible por decisión del equipo para el reporte).
- **Perfil:** `lab` de Terraform. RDS PostgreSQL 16 `db.t3.micro` Single-AZ, un NAT, ALB HTTP y datos ficticios.
- **Aplicación:** `https://d7041wlk8rw3g.cloudfront.net`. **Ya no existe:** la infraestructura se destruyó el mismo día, después de capturar la evidencia (ver [Limpieza](#limpieza)).
- **Cómo se obtuvo:** Terraform (85 recursos), tareas Fargate para Alembic y semilla, `scripts/pruebas_aws.py`, la suite Playwright y capturas con `scripts/capturas_aws.mjs`. Los logs de texto están en [logs/](logs/) y las capturas en [capturas/](capturas/) y [capturas_app/](capturas_app/).
- **Convención de estado:** verificado · verificado a escala reducida · pendiente.

## Resumen

| Paso | Qué se logra | Estado | Evidencia |
|---|---|---|---|
| 1. Credenciales, ECR y presupuesto | Identidad de AWS confirmada, repositorio `tecno-api` (inmutable, escaneo al subir) y aviso de presupuesto de 50 USD | verificado | [log 01](logs/01_credenciales_ecr_imagen.txt), [captura 03](capturas/03-ecr.png) |
| 2. Imagen Docker | Imagen de la API (linux/amd64) publicada en ECR con el SHA de Git | verificado | [log 01](logs/01_credenciales_ecr_imagen.txt), [captura 03](capturas/03-ecr.png) |
| 3. Plataforma con Terraform | VPC, ALB, ECS, RDS, S3, Lambda, CloudFront, CloudWatch y SNS en 2 aplicaciones del plan | verificado, con un ajuste ([ver Hallazgos](#hallazgos-y-desviaciones)) | [log 05](logs/05_estado_plataforma.txt) |
| 4. Migración y datos ficticios | Alembic y semilla ejecutadas como tareas Fargate, código de salida 0 | verificado | [log 02](logs/02_migracion_alembic.txt), [log 03](logs/03_semilla.txt) |
| 5. Aplicación en línea (PR-01) | Tienda por HTTPS, HTTP redirige con 301, el ALB no responde en acceso directo | verificado | [log 04](logs/04_smoke_pr01.txt) |
| 6. Catálogo, pedido y roles (PR-02, 03, 06, 07, 08) | 24 comprobaciones sobre la API real, todas superadas | verificado | [log 06](logs/06_pruebas_funcionales.txt) |
| 7. Imágenes (PR-09) | Carga prefirmada a S3, miniatura WebP por Lambda y rechazo de archivo inválido | verificado | [log 06](logs/06_pruebas_funcionales.txt), [captura de la app](capturas_app/miniatura-catalogo.png) |
| 8. Falla de una tarea ECS (PR-05) | Se detiene una tarea, el servicio sigue respondiendo y la reemplaza | verificado | [log 07](logs/07_falla_tarea_ecs.txt), [captura 15](capturas/15-ecs-eventos.png) |
| 9. Red privada (PR-10) | RDS sin acceso desde Internet | verificado | [log 08](logs/08_red_privada_rds.txt), [captura 17](capturas/17-sg-base-datos.png) |
| 10. Respaldo PITR (PR-11) | Restauración a un punto en el tiempo en instancia aislada y datos comparados | verificado | [log 11](logs/11_pitr_restauracion.txt), [captura 21](capturas/21-rds-instancias-pitr.png) |
| 11. Carga (PR-04) | 50 usuarios durante 120 s, 0 fallas | verificado a escala reducida | [log 12](logs/12_locust_aws.txt), [captura 22](capturas/22-cloudwatch-dashboard-carga.png) |
| 12. Navegador (E04) | Tres flujos Playwright con Edge contra CloudFront | verificado | [log 09](logs/09_playwright_aws.txt), [capturas de la app](capturas_app/) |
| 13. Monitoreo (E05) | Dashboard con métricas reales, 11 alarmas en OK y suscripción SNS confirmada | verificado. Entrega real de una alerta: pendiente | [capturas 10 a 12](capturas/10-cloudwatch-dashboard.png) |
| 14. CI en GitHub (E06) | Ejecución real del workflow en verde con despliegue omitido | verificado | [log 10](logs/10_github_actions_run.txt), [captura 14](capturas/14-github-actions-ci.png) |
| 15. Pipeline bloqueado (PR-12) | Una prueba roja deliberada detiene el flujo y el despliegue no corre | verificado | [log 13](logs/13_pr12_pipeline_bloqueado.txt), [captura 24](capturas/24-github-actions-pr12-bloqueado.png) |
| 16. Limpieza | Buckets y ECR vaciados, `terraform destroy` de 93 recursos y borrado de los recursos creados fuera de Terraform | verificado ([ver Limpieza](#limpieza)) | [log 14](logs/14_limpieza.txt) |
| 17. Costo | Estimación con tiempos reales: ≈ 0.30 USD (≈ 6 MXN), cubierta por créditos. El cargo observado tarda hasta 24 h en aparecer | estimado, cargo real pendiente | [Costo de la ejecución](#costo-de-la-ejecución) |

## Capturas con su explicación

### Infraestructura (consola de AWS)

| Captura | Qué demuestra |
|---|---|
| [01 ECS, estado del servicio](capturas/01-ecs-servicio.png) | El servicio `tecno-api` está activo con 2 tareas en ejecución y 2 destinos sanos en el balanceador. |
| [02 ECS, tareas](capturas/02-ecs-tareas.png) | Las dos tareas Fargate están en ejecución con la revisión `tecno-api:1`. Sus IPs (10.0.11.138 y 10.0.12.153, en el [log 05](logs/05_estado_plataforma.txt)) pertenecen a las subredes de aplicación de las dos zonas. |
| [03 ECR](capturas/03-ecr.png) | La imagen de la API está publicada con el SHA del commit como etiqueta, así que cada despliegue es rastreable. |
| [04 VPC, mapa de recursos](capturas/04-vpc-mapa.png) | La red de tres capas existe: subredes públicas, de aplicación y de datos en dos zonas, con sus tablas de enrutamiento. |
| [05 ALB, grupo de destinos](capturas/05-alb-destinos.png) | El grupo `tecno-api-tg` tiene 2 destinos en buen estado en el puerto 8000. |
| [05b ALB](capturas/05b-alb-balanceador.png) | El balanceador `tecno-alb` está activo, es de tipo application, accesible desde Internet y abarca 2 zonas. CloudFront lo usa como origen de `/api/*`. |
| [06 RDS, configuración](capturas/06-rds-configuracion.png) | PostgreSQL 16 en `db.t3.micro`, una sola zona, cifrado habilitado, almacenamiento gp3 de 20 GiB y credenciales en Secrets Manager. |
| [06b RDS, respaldos](capturas/06b-rds-respaldos.png) | Respaldos automáticos activos. La retención es de 1 día por una limitación del plan gratuito. |
| [07 S3](capturas/07-s3-buckets.png) | Existen los tres buckets del proyecto: web, imágenes y respaldos. |
| [08 CloudFront](capturas/08-cloudfront.png) | Distribución con HTTPS, clase de precio de Norteamérica y Europa, y `index.html` como objeto raíz. |
| [18 CloudFront, comportamientos](capturas/18-cloudfront-comportamientos.png) y [19 orígenes](capturas/19-cloudfront-origenes.png) | Cuatro comportamientos: `/api/*` va al ALB sin caché, `/imagenes/*` al bucket de imágenes, `/assets/*` y la ruta por defecto al bucket web, todos con redirección de HTTP a HTTPS. |
| [09 Lambda](capturas/09-lambda.png) | La función `tecno-miniaturas` existe con su disparador de S3 y el código del procesador de imágenes. |
| [17 Seguridad de la base](capturas/17-sg-base-datos.png) | El grupo de seguridad de RDS tiene una única regla de entrada: PostgreSQL 5432. |
| [21 RDS, instancias](capturas/21-rds-instancias-pitr.png) | La instancia restaurada por PITR convivió con la original durante la prueba PR-11. |

### Operación y monitoreo

| Captura | Qué demuestra |
|---|---|
| [10 Dashboard](capturas/10-cloudwatch-dashboard.png) | `TecnoSoluciones-Operacion` muestra métricas reales de ALB, CloudFront, ECS, Lambda y RDS. |
| [22 Dashboard con carga](capturas/22-cloudwatch-dashboard-carga.png) | Tras las pruebas se ven picos de CPU y memoria de ECS, latencia del ALB, conexiones de RDS y los intentos de login fallidos de PR-06. |
| [11 Alarmas](capturas/11-cloudwatch-alarmas.png) | Las alarmas del expediente están creadas y en estado OK. |
| [12 SNS](capturas/12-sns-suscripcion.png) | El tema `tecno-alertas` tiene el correo del equipo con estado Confirmada. |
| [13 Budgets](capturas/13-budgets.png) | El presupuesto mensual `tecno-control-mensual` de 50 US$ existe y su gasto registrado es 0.00 US$ (el cargo tarda en reflejarse). Los avisos del 80 % y 100 % están definidos en Terraform, pero esta captura no los muestra. |
| [15 ECS, eventos](capturas/15-ecs-eventos.png) | Registro de la falla controlada: se retiró el destino, arrancó una tarea nueva y el servicio volvió a estado estable. |
| [16 CloudWatch Logs](capturas/16-cloudwatch-logs-api.png) | Los logs de la API están centralizados en `/ecs/tecno-api`. |
| [14 GitHub Actions](capturas/14-github-actions-ci.png) | El workflow corrió en el commit publicado: la prueba pasó y el despliegue se omitió. |

### Aplicación funcionando en AWS

| Captura | Qué demuestra |
|---|---|
| [Catálogo, escritorio](capturas_app/catalogo-escritorio.png) | La tienda carga desde CloudFront con los 200 productos del catálogo. |
| [Catálogo, móvil](capturas_app/catalogo-movil.png) | El diseño responsivo funciona a 390 px de ancho. |
| [Pedido confirmado](capturas_app/pedido-confirmado.png) | Un cliente registrado crea un pedido y la API lo guarda en RDS. |
| [Miniatura y stock por sucursal](capturas_app/miniatura-catalogo.png) | Un administrador subió una imagen desde el navegador a S3, Lambda generó la miniatura y el catálogo la muestra junto con el stock de cinco sucursales. |
| [Tablero gerencial](capturas_app/tablero-gerencial.png) | Ventas diarias, ventas por sucursal, productos más vendidos y existencias bajas, calculados desde PostgreSQL. |

## Resultados de las pruebas PR

| Prueba | Resultado observado en AWS | Estado |
|---|---|---|
| PR-01 Acceso | HTTPS operativo, HTTP redirige con 301 a HTTPS, ruta profunda de la SPA carga y el ALB no responde si se accede sin pasar por CloudFront | verificado |
| PR-02 Catálogo | 200 productos, páginas disjuntas, filtro por categoría, búsqueda y 5 sucursales | verificado |
| PR-03 Pedido | Pedido de 2 piezas: total calculado en servidor (199.00) y stock de 5 a 3. El reintento con la misma clave no duplicó. Un pedido de dos líneas sin stock dio 409 y la línea válida quedó intacta | verificado |
| PR-04 Carga | 50 usuarios, rampa de 5/s, 120 s: 5 251 solicitudes, 0 fallas, 43.88 req/s. Catálogo p95 de 130 ms y p99 de 180 ms desde un equipo en México hacia us-east-1 | verificado a escala reducida. El objetivo de 200 usuarios durante 10 min no se ejecutó |
| PR-05 Falla | Con una tarea detenida, los 43 sondeos de `/api/health` por CloudFront dieron 200. El servicio volvió a 2/2 tareas y 2 destinos sanos a los 78 s | verificado |
| PR-06 Login | JWT válido, 401 con contraseña incorrecta, 401 sin token y bloqueo comprobado en una cuenta limpia: la contraseña correcta se rechazó tras 5 fallos | verificado. La expiración del JWT quedó cubierta solo por Pytest local |
| PR-07 Autorización | Cliente: 403 al crear producto, listar usuarios o ver el tablero. Almacenista: 403 en otra sucursal. Sin sesión: 401. Un cliente no ve pedidos ajenos (404) | verificado |
| PR-08 Concurrencia | Dos pedidos simultáneos por la última pieza: un 201 y un 409. La existencia final fue 0 | verificado |
| PR-09 Imagen | Original subido con POST prefirmado, miniatura WebP de 1 104 bytes servida por CloudFront 4 s después y archivo no imagen rechazado con 422 | verificado |
| PR-10 Red | `PubliclyAccessible=false`, IP privada 10.0.21.224, una sola regla de entrada desde el grupo de la app, subredes de datos sin ruta a Internet y conexión TCP desde este equipo fallida | verificado |
| PR-11 Respaldo | PITR al 2026-11-29 18:03:37 UTC. La instancia restaurada tenía 100 pedidos y ninguno posterior al punto, mientras la original tenía 103 (3 posteriores). Cero diferencias entre stock y movimientos y entre totales y detalle | verificado |
| PR-12 Pipeline | Se lanzó el workflow manualmente con `verify_failure_gate`. El paso "Fallo controlado PR-12" falló, los siete pasos de pruebas posteriores y el job `deploy` quedaron en `skipped`. `main` no se modificó: fue un `workflow_dispatch`, no un commit | verificado |

## Hallazgos y desviaciones

1. **Plan gratuito de AWS y respaldos de RDS.** La cuenta rechazó 7 días de retención (`FreeTierRestrictionError`) y el apply se detuvo al crear la base. Se agregó la variable opcional `backup_retention_days` y el laboratorio usa 1 día. El valor por defecto no cambia (7 en lab, 35 en producción). Registrado en [decisiones](../../decisiones.md). La ventana de PITR es menor al objetivo del expediente.
2. **La semilla se ejecutó con la contraseña de demostración como variable de entorno** de la definición de tarea `tecno-migracion`, no desde Secrets Manager. El rol de ejecución solo puede leer los secretos del proyecto y no se amplió. Es una contraseña ficticia de laboratorio. Se deja registrada para borrar la definición al limpiar.
3. **El escenario Locust solo aceptaba localhost.** Se agregó la variable opcional `LOCUST_ALLOW_HOST` para permitir un host exacto autorizado. Sin ella, el comportamiento no cambia.
4. **Las pruebas dejaron datos ficticios en la base:** tres productos `PRAWS-*` (dados de baja lógica), tres pedidos y un usuario de prueba. Se ven en la comparación de PR-11.
5. **Captura inicial con ID enmascarado.** El ID de cuenta se muestra a propósito para el reporte. El script de capturas lo enmascara solo si se pide.

## Costo de la ejecución

**Es una estimación, no un cargo observado.** El 29 de noviembre de 2026, al terminar, el presupuesto de AWS seguía en 2.081 US$, la misma cifra previa a las pruebas, porque el gasto tarda hasta 24 horas en aparecer. Se calculó con los precios de la lista de AWS para `us-east-1` y los tiempos reales de cada recurso (en [costos](../../costos.md) están los supuestos de precio).

| Concepto | Tiempo activo | USD estimados |
|---|---|---:|
| NAT Gateway (hora y datos procesados) | ~1.4 h | 0.09 |
| ALB (hora y LCU mínima) | ~1.4 h | 0.04 |
| IPv4 públicas (3) | ~1.4 h | 0.02 |
| RDS `db.t3.micro`, almacenamiento y la instancia de la prueba PITR | ~1.25 h y ~0.3 h | 0.03 |
| Fargate: 2 tareas de la API y 5 tareas puntuales (migración, semilla, verificaciones) | ~1 h por tarea | 0.06 |
| Secrets Manager, CloudWatch, SNS, S3, Lambda y CloudFront (dentro de capas gratuitas o prorrateados) | — | 0.04 |
| **Total estimado** | ~1.4 h de laboratorio | **≈ 0.30 USD ≈ 6 MXN** |

- **Rango razonable:** 0.25 a 0.50 USD (5 a 10 MXN), a 19.63 MXN/USD, el tipo de cambio de [costos](../../costos.md).
- **Quién lo paga:** los créditos de la cuenta (177.92 USD). El gasto de bolsillo es 0.
- **Coherencia:** la estimación previa era de 3.3 MXN por hora de laboratorio, es decir, unos 4.6 MXN por 1.4 h más la instancia PITR.
- **Después de la limpieza:** solo queda el snapshot final de RDS, de almacenamiento mínimo. Si se quiere verificar el cargo real, revisar Cost Explorer del día 29 de noviembre a partir del 30.

## Limpieza

Tras documentar todo se destruyó el laboratorio. [Log 14](logs/14_limpieza.txt):

- Se vaciaron las versiones de los tres buckets y las imágenes de ECR, que bloquearían el destroy.
- `terraform destroy` eliminó **93 recursos** sin errores.
- Se dieron de baja la definición de tarea `tecno-migracion` (llevaba la contraseña de demostración) y el secreto `tecno/jwt-lab`, creados fuera de Terraform.
- Una consulta posterior a la cuenta confirma que no quedan VPC, NAT, IP elásticas, balanceadores, ECS, RDS, buckets, Lambda, CloudFront, secretos, alarmas, SNS ni roles del proyecto.
- **Permanecen:** el snapshot final de RDS `tecno-final-urielxdov-lab26` (por diseño del proyecto, con datos ficticios y un costo de almacenamiento pequeño), el snapshot automático retenido por 1 día, el presupuesto por defecto de la cuenta y el usuario IAM `prueba-demo` con `AdministratorAccess`. Conviene eliminar ese usuario y sus claves de acceso.
- Los datos de demostración y los resultados de este documento corresponden a esa ejecución. Reproducirla requiere volver a aplicar Terraform con `docs/evidencias/aws/` como guía.

## Pendiente

- **Disponibilidad, RPO y RTO:** no se midieron. PITR se demostró funcional, pero no se cronometró contra un RTO de una hora.
- **Costo real:** el cargo observado no estaba disponible al cierre. La [estimación](#costo-de-la-ejecución) (≈ 0.30 USD) debe contrastarse en Cost Explorer a partir del 30 de noviembre.
- **Alerta real:** la suscripción SNS está confirmada, pero no se provocó una alarma para ver llegar el correo.
