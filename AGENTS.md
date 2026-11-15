AGENTS.md — TecnoSoluciones Global | Proyecto integrador de Servicios en la Nube
1. Misión y fuentes de verdad
Actúa como ingeniero full-stack, cloud y DevOps. Implementa un prototipo funcional, reproducible y demostrable de comercio electrónico para TecnoSoluciones Global, S.A. de C.V., caso ficticio del Instituto Tecnológico de León (Servicios en la Nube, AGO–DIC 2026). No te limites a generar un plan, un esqueleto o una maqueta: escribe el código, intégralo, ejecuta las comprobaciones disponibles y documenta los resultados reales.

El proyecto representa una empresa mexicana con 5 sucursales, 120 empleados, 15 000 clientes registrados y 8 000 productos. Su problema principal es la infraestructura local limitada y la falta de consistencia del inventario, disponibilidad, respaldos, seguridad, monitoreo y automatización de despliegues. El prototipo usará datos ficticios reducidos; no necesita reproducir toda esa escala.

Fuentes, en orden de prioridad:
1. RESUMIDO_Manual_Proyecto_Final_Servicios_en_la_Nube (1).docx y EXPLICADO_PROYECTO FINAL AGO-DIC 2026 (1).docx: alcance académico, cinco unidades y diez evidencias.
2. TecnoSoluciones_Proyecto_Academico_Corregido.zip, particularmente 01_Documentacion/Expediente_Tecnico.docx (apartados 1, 4–10), Arquitectura_Empresarial.docx, Informe_de_Seguridad.docx, Manual_de_Administracion.docx, 02_Diagramas/Modelo_ER.dot y 04_Evidencias/Registro_de_Evidencias.docx.
3. Expediente_Tecnico_TecnoSoluciones.docx: expediente inicial, como referencia complementaria.
Si los documentos están disponibles en el workspace, léelos antes de modificar el código. Este AGENTS.md resume las decisiones necesarias para comenzar aun sin ellos. No utilices la rúbrica externa de Programación Web ni impongas MVC, UML, patrones de diseño o un número de servicios debido a ella. Tampoco traslades la arquitectura de SaludConecta (EKS, multi-región, datos clínicos). Mantén el expediente corregido intacto salvo autorización expresa; registra discrepancias en docs/decisiones.md, indicando cómo resolverlas. No afirmes que una característica está implementada solo porque aparece descrita en los documentos.
2. Alcance y restricciones
- Una aplicación web en español, moneda MXN, diseño limpio y sencillo, usable en escritorio y móvil; un único backend modular REST, no microservicios.
- Integrar presentación, aplicación y datos. Demostrar siete capacidades del manual y los nueve RF del expediente. No implementar pagos reales, facturación electrónica, logística externa, ERP, integraciones bancarias ni funcionalidades ajenas al alcance.
- Prioriza una ejecución local completa con Docker Compose antes de preparar la infraestructura AWS. Usa adaptadores o configuración por ambiente para reutilizar el mismo código.
- Usa datos ficticios, sin credenciales reales en código, capturas ni repositorio. No contrates servicios, no ejecutes terraform apply, terraform destroy, despliegues, compras ni pruebas de carga contra recursos externos sin autorización explícita del responsable. Sí puedes generar y validar código/configuración, ejecutar pruebas locales y producir planes cuando existan permisos y no se expongan secretos.
- No agregues costos recurrentes o servicios no contemplados sin justificar y documentar la decisión. El presupuesto ilustrativo es $15 000 MXN/mes y $180 000 MXN/año (la moneda sigue el expediente). No presentes estimaciones como cotizaciones ni metas como resultados.
3. Stack obligatorio para mantener coherencia
Capa	Tecnología
Frontend	React, TypeScript, Vite, Recharts
Backend	Python 3.12, FastAPI, Pydantic, Uvicorn
Persistencia	PostgreSQL 16, SQLAlchemy, Alembic
Autenticación	JWT Bearer, bcrypt, autorización por roles
Objetos	Amazon S3, boto3; compatible local mediante MinIO (propuesta de implementación local)
Procesamiento	AWS Lambda Python 3.12, Pillow
Contenedores	Docker, Docker Compose, Amazon ECR, ECS Fargate
Infraestructura	Terraform, AWS
Automatización	GitHub Actions
Monitoreo	CloudWatch, SNS; logs locales estructurados
Pruebas	Pytest, pruebas frontend, Locust


Fija versiones compatibles de las dependencias y genera lockfiles cuando corresponda. No sustituyas PostgreSQL por SQLite en las pruebas transaccionales. No cambies el stack por Django, NestJS, Next.js, Kubernetes ni otro framework sin autorización.
4. Funcionalidades y criterios de aceptación
ID	Requisito	Criterio verificable
RF-01	Registro e inicio de sesión	Registro de cliente, login válido con JWT, rechazo de credenciales inválidas.
RF-02	Catálogo	Productos activos, imágenes, búsqueda por texto, filtro por categoría y paginación.
RF-03	Inventario	Consulta de existencias por producto y por sucursal; cinco sucursales.
RF-04	Actualización de existencias	Ajuste autorizado de stock con movimiento auditado en la misma transacción.
RF-05	Pedido	Registro de uno o varios productos, validación de existencias, descuento y total calculado en servidor, todo en una transacción.
RF-06	Imágenes	Administrador sube original a almacenamiento de objetos mediante URL prefirmada; se genera miniatura y se visualiza en catálogo.
RF-07	Tablero	Ventas diarias, ventas por sucursal, top 10 productos vendidos y existencias menores a 5 unidades.
RF-08	Administración de productos	Crear, editar y dar de baja lógicamente; SKU único; no borrar historial.
RF-09	Historial de pedidos	Cada cliente consulta exclusivamente sus propios pedidos.


Pantallas mínimas: catálogo, registro/login, detalle o consulta de producto y stock, formulario/carrito básico de pedido, historial, inventario/ajustes, administración de productos y usuarios, tablero gerencial. Proporciona navegación según rol, indicadores de carga, mensajes de error claros y confirmaciones de acciones. No utilices datos estáticos para fingir que funciona una integración: todas las pantallas funcionales deben consultar la API.
Roles de aplicación (no confundir con IAM de AWS)
Rol	Acceso
cliente	Consultar catálogo y existencias; crear pedidos y consultar solo los propios.
vendedor	Consultar productos e inventario de todas las sucursales; crear y consultar pedidos de su sucursal.
almacenista	Consultar productos, actualizar existencias de su sucursal, consultar pedidos de su sucursal.
admin	Administrar productos, imágenes y usuarios; ajustar inventario; consultar todos los pedidos y tablero.
gerencia	Consultar catálogo, inventario, todos los pedidos y tablero; sin modificaciones.


Registro público siempre asigna cliente; no aceptar roles privilegiados del cliente HTTP. Asignar sucursal y permisos de personal desde administración. Aplicar autorización en el servidor y filtros de propiedad/sucursal, no solo ocultar botones en frontend. El alcance de consulta de pedidos del almacenista se restringe a su sucursal como decisión conservadora; documentarlo.
5. Modelo de datos: conservar las siete tablas del expediente
Tabla	Campos principales
usuarios	id, nombre, correo único, hash_contrasena, rol, sucursal_id (FK nullable para clientes), creado_en
sucursales	id, nombre, ciudad
productos	id, sku único, nombre, descripcion, precio, categoria, imagen_key, activo
inventario	producto_id FK, sucursal_id FK, existencia, actualizado_en; PK compuesta (producto_id, sucursal_id)
movimientos_inventario	id, producto_id FK, sucursal_id FK, cantidad, tipo, usuario_id FK, fecha
pedidos	id, usuario_id FK, sucursal_id FK, total, estado, creado_en
detalle_pedido	pedido_id FK, producto_id FK, cantidad, precio_unitario; PK compuesta propuesta (pedido_id, producto_id)


Conservar nombres y relaciones del modelo original. No crear tablas de categorías o roles innecesarias: son campos en el modelo original. Se permite agregar columnas técnicas justificadas (p. ej., contador de login fallido, fecha de bloqueo o clave de idempotencia) sin cambiar la estructura de siete entidades. Alembic debe crear el esquema desde cero y permitir migraciones controladas; evitar create_all como mecanismo de producción.

Usa NUMERIC/`Decimal` para dinero, cantidades enteras positivas en pedidos, restricciones CHECK para existencias no negativas y claves foráneas e índices para consultas comunes. Fecha/hora en UTC, presentación en America/Mexico_City. Las columnas de precios históricos del detalle no deben modificarse al editar productos.
Regla crítica: consistencia transaccional del inventario
1. Recibir sucursal y productos/cantidades, consolidando líneas duplicadas. Validar permisos y datos.
2. Iniciar una transacción PostgreSQL y bloquear las filas de inventario con SELECT ... FOR UPDATE en orden determinista por producto y sucursal.
3. Verificar productos activos, existencia suficiente y precios actuales; si alguna línea falla, rollback de TODO el pedido y devolver 409 Conflict por stock insuficiente.
4. Crear encabezado, detalle, calcular el total en servidor y descontar existencias. Registrar movimientos de salida en la misma transacción.
5. Commit único. Responder al cliente con el pedido persistido. Prevenir doble procesamiento por reintentos (idempotencia propuesta, si se implementa documentar su contrato).
Los ajustes manuales deben bloquear la fila, validar que el resultado no sea negativo y registrar el movimiento con usuario y fecha. Prueba obligatoria con dos conexiones reales a PostgreSQL solicitando simultáneamente la última pieza de la misma sucursal: solo un pedido debe confirmarse. El otro debe rechazarse sin registros parciales ni stock negativo. Inventarios de sucursales distintas son independientes.
Datos semilla
Script idempotente de desarrollo/demo con Faker y semilla reproducible: 5 sucursales, 200 productos tecnológicos, 50 clientes ficticios, usuarios de demostración por cada rol, inventarios variados y pedidos históricos coherentes con sus movimientos. Incluir casos de stock bajo y agotado. No generar 15 000 usuarios reales. Configurar contraseñas de demo mediante variables locales o generación en setup; identificarlas como exclusivas del laboratorio y no usarlas en producción. El seed debe negarse a ejecutarse en producción por defecto.
6. Contrato de API
Mantener el prefijo /api y los endpoints documentados. Rutas adicionales de esta tabla son propuestas para completar el flujo; mantenerlas coherentes con OpenAPI y frontend.
Método y ruta	Función
GET /api/health	Health check para ALB; incluir identificador no sensible de instancia/tarea. 503 si la comprobación crítica falla; sin volcar detalles internos.
GET /api/docs	Documentación OpenAPI interactiva para demo; esquema en /api/openapi.json.
POST /api/auth/registro	Crear cliente.
POST /api/auth/login	Retornar access_token y token_type: bearer.
GET /api/auth/me	Perfil autenticado y permisos (propuesto).
GET /api/productos?buscar=&categoria=&pagina=	Catálogo paginado.
GET /api/productos/{id}	Detalle (propuesto).
POST /api/productos	Alta de producto.
PUT /api/productos/{id}	Edición.
DELETE /api/productos/{id}	Baja lógica.
GET /api/sucursales	Lista de sucursales (propuesto).
GET /api/inventario?producto_id=&sucursal_id=	Existencias filtradas.
PATCH /api/inventario/{producto}/{sucursal}	Ajuste de existencia auditado.
POST /api/pedidos	Registrar pedido.
GET /api/pedidos	Historial según rol (propuesto).
GET /api/pedidos/{id}	Detalle autorizado (propuesto).
POST /api/productos/{id}/imagen/presign	Emitir URL prefirmada de carga para administrador (propuesto).
POST /api/productos/{id}/imagen/confirmar	Verificar objeto y asociarlo al producto (propuesto).
GET /api/reportes/resumen	Agregados de ventas y stock para gerencia/admin.
GET/PATCH /api/usuarios[/{id}]	Consultar usuarios y administrar rol/sucursal, solo admin (propuesto).


Usar esquemas Pydantic para entrada/salida, manejo de errores consistente (401, 403, 404, 409, 422), paginación acotada y documentación de payloads reales. No devolver hashes o secretos. Evitar consultas N+1. Diseñar el formulario de pedidos y sus tipos frontend a partir del contrato real, no de supuestos.
7. Seguridad y auditoría
- Hash bcrypt con biblioteca compatible y límite de longitud en bytes conforme a la implementación elegida; nunca truncar silenciosamente. Política del expediente: mínimo 12 caracteres, mayúscula, número y símbolo. Bloqueo temporal 15 minutos tras 5 intentos fallidos; mecanismo persistente y compartido entre tareas ECS (usar columnas técnicas en usuarios o mecanismo equivalente documentado). Evitar enumeración de cuentas; aplicar límites y validar el desbloqueo.
- JWT con secreto seguro externo al código, algoritmo explícito, expiración y verificación de firma, identidad y permisos vigentes. Propuesta: tokens cortos, sesión en memoria del navegador, reautenticación al expirar; no almacenar tokens en URLs ni logs. Desactivar credenciales demo en producción.
- Validar entradas, consultas parametrizadas con ORM, CORS limitado, cabeceras de seguridad, sin datos privados en cachés compartidas. Publicar un aviso de privacidad académico; no afirmar certificación o cumplimiento legal efectivo sin revisión.
- Logs estructurados con identificador de solicitud, estado, duración y usuario/acción cuando proceda; excluir contraseñas, JWT, claves AWS, URL prefirmadas y datos sensibles. No emitir stack traces al cliente. Auditoría de movimientos en PostgreSQL.
- TLS hacia usuario mediante CloudFront; RDS sin IP pública, conexiones cifradas en AWS y cifrado de datos en reposo. El expediente permite ALB HTTP en laboratorio: identificar explícitamente el tramo CloudFront→ALB no cifrado, limitar origen y no tratarlo como cumplimiento TLS extremo a extremo. Producción requiere HTTPS con ACM y controles del origen. IAM/MFA de infraestructura son distintos del RBAC de la aplicación.
8. Almacenamiento e imágenes (integración real)
- S3 privado: tecno-web-<sufijo>, tecno-imagenes-<sufijo>, tecno-respaldos-<sufijo>. Nombres únicos configurables, Block Public Access, cifrado y versionado según el expediente.
- Administrador solicita URL prefirmada válida por 5 minutos. Generar clave única bajo productos/originales/, restringir formato, tamaño y tipo MIME; comprobar contenido real con Pillow, no confiar solo en extensión. Para límites de tamaño, preferir presigned POST con política de longitud o validación posterior y cuarentena según corresponda. Confirmar que el objeto pertenece al flujo/producto autorizado antes de asociarlo; no permitir claves arbitrarias.
- Lambda tecno-miniaturas, runtime Python 3.12, 512 MB, Pillow empaquetado o layer compatible. Evento s3:ObjectCreated:* filtrado a productos/originales/. Leer objeto, validar imagen, generar miniatura de hasta 300×300 conservando proporción, escribir en productos/miniaturas/ con nombre determinista. Idempotente y sin bucle de invocación. Capturar errores sin revelar secretos. Mostrar fallback hasta que miniatura esté disponible.
- En AWS, CloudFront con OAC para bucket privado y ruta de lectura de imágenes públicas de catálogo; originales y respaldos no deben exponerse indiscriminadamente. CORS del bucket limitado al origen de frontend para cargas firmadas.
- En local, MinIO con bucket privado y un ejecutor de eventos o comando de procesamiento que invoque el mismo handler real con evento S3 reproducible. Si no se automatiza la notificación local, documentar que se simula el disparador; demostrar la generación real de la miniatura. Resolver endpoints internos vs externos de S3 para que el navegador pueda usar las URLs firmadas.
9. Arquitectura AWS y perfiles de despliegue
Flujo objetivo
Usuarios / cinco sucursales
    │ HTTPS
CloudFront ── / (frontend SPA) ── S3 privado + OAC
    ├──────── /imagenes/* ─────── S3 imágenes privadas + OAC
    └──────── /api/* ──────────── ALB ── ECS Fargate (FastAPI)
                                            ├─ RDS PostgreSQL 16 privado
                                            └─ S3 originales → Lambda → miniaturas
ECR → imágenes Docker para ECS
CloudWatch + SNS → métricas, logs, alertas
GitHub Actions + Terraform → automatización
Configurar SPA para rutas profundas sin interceptar errores /api/*. Por defecto no cachear API privada ni respuestas autenticadas. Si se habilita caché del catálogo público (60 s según manual), crear comportamiento separado solo para GET públicos, respetar query strings, no cookies/JWT y garantizar que no se cachean datos de inventario privados. No sacrificar consistencia por caché. Health check directo ALB y API sin caché.
Perfiles
Parámetro	Laboratorio (propuesta documentada)	Producción (diseño, no desplegar por defecto)
Región	us-east-1	mx-central-1
ECS	tecno-cluster, tecno-api, 2 tareas, 0.5 vCPU / 1 GB por tarea	2–6 tareas; hasta 20 en campaña
RDS	db.t3.micro o db.t4g.micro, 20 GB gp3, Single-AZ, 7 días de backup	db.t4g.small, 50 GB gp3, Multi-AZ, 35 días de backup
ALB	tecno-alb, listener HTTP 80, target IP tecno-api-tg, puerto 8000	HTTPS 443 con ACM, acceso restringido al origen
IAM	Reusar LabRole si existe y tiene permisos para ECS/Lambda	Roles separados de mínimo privilegio, MFA humano, federación OIDC CI/CD
NAT	1 NAT para ahorrar (documentar punto único de falla), endpoint S3 gateway	Evaluar NAT redundante o VPC endpoints y su costo


Validar restricciones reales de Learner Lab antes de usar recursos: las del expediente son supuestos y pueden variar. No crear usuarios/roles nuevos en lab por defecto; no pedir permisos excesivos. Si falta un servicio, preparar configuración reproducible y registrar limitación y alternativa local. Dominio propio, Route 53, ACM para dominio, WAF, GuardDuty y trail dedicado son diseño opcional; no requisitos de despliegue de laboratorio.
Red (VPC tecno-vpc 10.0.0.0/16)
Capa	AZ A	AZ B
Pública (ALB/NAT)	10.0.1.0/24	10.0.2.0/24
Privada app	10.0.11.0/24	10.0.12.0/24
Privada datos	10.0.21.0/24	10.0.22.0/24


AZ configurables (expediente: us-east-1a, us-east-1b). IGW para subredes públicas, salida NAT para app, sin ruta Internet para datos. sg-alb entrada 80/443 según perfil, preferir lista administrada de origen CloudFront y control adicional de origen; sg-app entrada 8000 únicamente desde ALB; sg-db 5432 únicamente desde app y tareas de migración autorizadas; Lambda sin entrada pública. RDS publicly_accessible=false. No abrir PostgreSQL a Internet para resolver problemas de conexión.

ECS rolling update, deployment circuit breaker/rollback, logs /ecs/tecno-api, GET /api/health cada 15 s, healthy threshold 2. Escalamiento target tracking CPU 60 %, 2–6 tareas; perfil campaña configurable 8–20 según expediente, no activarlo en laboratorio sin autorización. Usar nombres, etiquetas, límites y outputs para documentación y limpieza.
Terraform
Implementar infra/ con variables, outputs, módulos o archivos por recurso; proveedores fijados, ejemplo de variables sin secretos, perfiles lab/prod. Incluir VPC, rutas, SG, ECR, ECS/ALB, RDS, S3, Lambda/disparador, CloudFront/OAC, CloudWatch y SNS; feature flags para componentes restringidos. Documentar dependencias y bootstrap (p. ej., crear ECR y publicar primera imagen antes del servicio ECS), empaquetado Lambda, migraciones como tarea one-off previa al despliegue y verificación post-deploy. No colocar contraseñas en tfvars versionados ni outputs visibles; estado local protegido/ignorado y backend remoto seguro para producción. sensitive=true no elimina secretos del estado.

Definir procedimiento de respaldo y limpieza, sin borrado destructivo automático de producción. Laboratorio puede usar recursos desechables solo con aprobación; proteger snapshots y datos no ficticios. No ejecutar destroy ni vaciar buckets sin comprobar alcance y permiso.
10. Administración, observabilidad y recuperación
Componente	Métrica / objetivo del expediente
ECS	CPU >75 % 5 min; memoria >80 % 5 min; autoescalado 60 % CPU
ALB	p95 TargetResponseTime >0.8 s 5 min; 5xx >1 % (metric math con denominador); destino no sano ≥1 durante 2 min
RDS	CPU >80 %, conexiones >80, espacio libre <2 GB
CloudFront	5xx >1 %, CacheHitRate <70 % (según métricas disponibles)
Lambda	Errors ≥1 en 5 min
Aplicación	>50 logins fallidos en 5 min (filtro de logs)
Costos	alertas de presupuesto al 80 % y 100 %, cuando sean permitidas


Tablero TecnoSoluciones-Operacion, SNS tecno-alertas, suscripción por correo configurable y confirmación manual. Crear métricas/alarmas con dimensiones correctas y validar disponibilidad; si una métrica requiere habilitación adicional o costo, documentarlo. No asegurar que una alerta enviada llegó sin confirmación.

Objetivos RNF del expediente (no garantías demostradas): disponibilidad 99.9 % mensual (~43.2 min de caída en 30 días), p95 catálogo <800 ms bajo carga de prueba, RPO ≤5 min y RTO ≤1 h, despliegue <15 min, logs centralizados. Medir lo posible; no extrapolar resultados de laboratorio a producción.

RDS PITR y backups automáticos (7/35 días lab/prod), snapshots antes de migraciones según procedimiento; pg_dump semanal y recuperación lógica, S3 versionado y ciclo de vida a Glacier para respaldos. Implementar scripts locales de backup/restore con datos de prueba; comprobar registros restaurados en base aislada. El RPO de un dump semanal no es 5 minutos: distinguir cada mecanismo. Documentar runbook: detectar → diagnosticar CloudFront/ALB/ECS/RDS → contener → recuperar → verificar → registrar causa.
11. Estructura del repositorio
tecnosoluciones-cloud/
├── AGENTS.md
├── README.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── backend/
│   ├── app/                 # main.py, routers/, models/, schemas/, auth.py, lógica de negocio
│   ├── alembic/             # migraciones
│   ├── alembic.ini
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   ├── tests/              # o ubicación convencional del framework
│   ├── Dockerfile
│   ├── package.json
│   └── package-lock.json
├── lambda/miniaturas/
│   ├── handler.py
│   ├── requirements.txt
│   └── tests/
├── infra/
│   ├── main.tf
│   ├── variables.tf
│   ├── outputs.tf
│   └── README.md
├── loadtest/locustfile.py
├── scripts/                # bootstrap, seed, backup, restore, smoke test
├── .github/workflows/ci-cd.yml
└── docs/                   # decisiones, procedimientos, pruebas, evidencias
Si existe código previo, inspecciónalo y reutiliza lo compatible, sin sobrescribir trabajo ajeno. Compose debe iniciar API, PostgreSQL, frontend y almacenamiento compatible S3, con health checks y volúmenes persistentes. Frontend local con proxy /api (Vite dev o servidor estático) para reproducir el mismo origen. Documenta un comando reproducible de inicialización y arranque, migraciones, seed, URLs y credenciales ficticias configurables; no presupongas que docker compose up ejecuta migraciones si no está configurado.
12. CI/CD
GitHub Actions: PR → instalación reproducible → lint y compilación frontend → Pytest con PostgreSQL de servicio → pruebas frontend/Lambda → revisión de dependencias (pip-audit, npm audit según política documentada) → build Docker → escaneo Trivy → validación Terraform (fmt -check, init -backend=false, validate, y Checkov si se integra). Bloquear despliegue si falla un control. Versionar imágenes con SHA del commit, no solo latest.

Workflow de despliegue: publicar ECR, actualizar task definition, ejecutar migración Alembic controlada, actualizar servicio ECS y esperar estabilidad, sincronizar frontend a S3, invalidar caché CloudFront, smoke test. Definir rollback de aplicación y estrategia de compatibilidad de migraciones; no asumir rollback de datos automático. El diseño del expediente usa merge a main; por seguridad académica preparar el job real con entorno protegido y aprobación manual o workflow_dispatch, opt-in de despliegue, secretos configurados y permisos mínimos. En laboratorio credenciales temporales de sesión (incluido session token), en producción OIDC. Sin credenciales, CI debe poder ejecutarse sin despliegue y mostrar explícitamente que se omitió. No crear repositorio remoto ni push sin autorización.
13. Plan de pruebas obligatorio
Implementa y ejecuta lo viable, mantén el identificador del expediente:
ID	Prueba	Resultado esperado
PR-01	Acceso web	Aplicación operativa; redirección HTTPS en cloud.
PR-02	Catálogo	Búsqueda, categoría, paginación y datos consistentes.
PR-03	Pedido	Pedido/detalle/movimiento guardados y stock descontado.
PR-04	Carga Locust	Escenario documentado: 200 usuarios / 10 min, p95 catálogo <800 ms como meta; medir RPS y errores.
PR-05	Falla	Detener una tarea ECS de demo autorizada y verificar reemplazo/continuidad; alternativa local documentada.
PR-06	Login	JWT válido; contraseña incorrecta 401; bloqueo y expiración probados.
PR-07	Autorización	Cliente que intenta crear producto recibe 403; otros accesos cruzados también rechazados.
PR-08	Concurrencia	Dos pedidos simultáneos de última pieza: solo uno exitoso, otro 409.
PR-09	Imagen	Original + miniatura en objetos y visible en catálogo; rechazo de archivo inválido.
PR-10	Red	RDS inaccesible desde Internet; verificar configuración y prueba autorizada.
PR-11	Respaldo	Restauración en entorno aislado y datos verificados.
PR-12	Pipeline	Una prueba fallida impide despliegue; demostrar sin romper main.


Añade pruebas de rollback en pedido con varias líneas, cantidades inválidas, SKU duplicado, actualización concurrente, permisos por sucursal y propiedad, precios históricos, indicadores del dashboard y seeds. Usa PostgreSQL real en integración, no mocks para validar locks. Pruebas de UI básicas de flujos principales (herramienta a elegir, sin añadir exigencias de la rúbrica errónea). Ejecuta primero smoke tests locales; carga progresiva según capacidad del equipo y autorización, datos aislados, no enviar tráfico a terceros. PR-04 puede realizarse a menor escala si se justifica; registrar los parámetros reales y no declarar cumplido el objetivo sin medición.
Incidente académico (simulación, NO generar esta carga real)
25 000 usuarios concurrentes, CPU 95 %, latencia 5 s, HTTP 500 8 %, disponibilidad mensual 99.70 %, costos +40 %. En docs/incidente_simulado.md, responder las seis preguntas del manual: problema principal (hipótesis a verificar), servicios/métricas a revisar, recuperación, prevención, control de costos, seguridad. Incluir acciones ordenadas, criterios de éxito, revisión de DB/ALB/ECS, caché solo pública, escalamiento acotado, presupuestos, verificación y post-mortem. No inventar tiempos ni mejoras observadas; identificar toda cifra hipotética.
14. Evidencias y entregables de Codex
Crear docs/evidencias/README.md con índice E01–E10, y subcarpetas numeradas o rutas compatibles con el ZIP corregido. No crear imágenes falsas de AWS, logs inventados, resultados hipotéticos marcados como reales ni declarar un despliegue no realizado. El código y las pruebas reales deben poder relacionarse con el expediente.
Evidencia	Qué preparar
E01	Mapeo RF/RNF a módulos y pruebas; diagnóstico ya en expediente.
E02	Justificación de stack AWS y limitaciones reales; comparación ya documentada.
E03	Diagrama lógico/físico reproducible y ER coherente con código; registrar diferencias.
E04	Guía de capturas de app, ECS, ECR, VPC, S3, RDS, dashboard, Lambda, ALB y CloudFront; incluir capturas locales si herramienta disponible.
E05	Configuración de monitoreo, alarmas, recuperación y escalamiento; resultados reales o instrucciones pendientes.
E06	Código Git, Dockerfiles, Terraform, pipeline y logs de ejecución disponibles.
E07	Matriz de permisos, pruebas de autorización, cifrado y respaldos, logs de auditoría sin secretos; IAM cloud pendiente si restringido.
E08	PR-01–12, reportes Pytest/Locust, prueba de falla/recuperación, incidente simulado.
E09	Supuestos de recursos, región, horas, costos fijos/variables y enlaces a calculadora AWS; no inventar cotización; mínimo 3 propuestas de ahorro.
E10	README reproducible, instrucciones de demostración de 10–15 min, estado final y limitaciones.


Cada evidencia: ID, fecha, ambiente (local/lab/prod diseñado), comando o procedimiento, resultado esperado, resultado observado, archivo/captura y estado (verificado, simulado, pendiente, bloqueado o fallido). Generar reportes de pruebas desde ejecuciones reales cuando estén disponibles; guardar logs sanitizados. docs/estado_final.md debe distinguir claramente qué se implementó, qué se ejecutó, qué se simuló y qué queda pendiente de que el equipo use su cuenta AWS/GitHub. No certificar las metas de disponibilidad/RTO/RPO sin pruebas.
15. Orden de trabajo y definición de terminado
1. Inspeccionar repositorio y fuentes. Identificar capacidades y restricciones de ejecución. Registrar decisiones adicionales.
2. Construir backend y migraciones, seed, autenticación y RBAC; comprobar transacciones y pedidos.
3. Construir frontend completo integrado con API; verificar los nueve RF.
4. Integrar objetos, Lambda y dashboard. Verificar pruebas de imágenes.
5. Completar Compose y README. Ejecutar pruebas de integración y smoke tests locales cuando sea posible.
6. Preparar Terraform, CI/CD, monitorización, backup/restore y Locust. Validar estáticamente y ejecutar pruebas locales disponibles. No desplegar servicios facturables sin autorización.
7. Documentar evidencias, simulación de incidente, pasos de despliegue y limpieza, y resultados reales. Reportar comandos ejecutados y fallos pendientes.
No detenerte en el primer plan: entrega archivos funcionales. Si el entorno no permite Docker, PostgreSQL, internet, navegador, AWS o GitHub, continúa con los componentes que sí puedes implementar y validar; no ocultes el bloqueo. No reportes pruebas exitosas sin haberlas ejecutado. El prototipo se considera listo localmente solo cuando puede arrancar de forma reproducible y se comprueban las funciones; el despliegue AWS y la entrega académica se consideran verificados únicamente con sus evidencias correspondientes.

Al finalizar, presenta un resumen conciso: archivos creados/modificados, comandos de arranque y pruebas, resultados reales, limitaciones, riesgos, decisiones tomadas sin instrucciones explícitas y pasos manuales pendientes. Prioriza calidad, seguridad y coherencia con TecnoSoluciones, no la cantidad de servicios.