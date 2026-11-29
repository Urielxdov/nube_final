# Registro de evidencias

Fecha de la verificación local: **29 de noviembre de 2026**. Los números coinciden con el registro del expediente corregido. Las mediciones locales corresponden a Docker Desktop y datos ficticios. Consulta los procedimientos de AWS pendientes después de autorizar la cuenta y el presupuesto.

| ID | Ambiente | Procedimiento y criterio esperado | Resultado observado | Evidencia y estado |
|---|---|---|---|---|
| E01 | Documental y local | Vincular RF, RNF y requisitos del manual con código y pruebas | Los nueve RF tienen módulos y comprobaciones. Las metas cloud se registran como objetivos | [Trazabilidad](Evidencia_01/trazabilidad.md) · verificado |
| E02 | Diseño | Contrastar proveedores del expediente y seleccionar servicios compatibles | Stack desplegable descrito y equivalentes documentados. Permisos reales del laboratorio pendientes | [Justificación](Evidencia_02/LEEME.md) · verificado como diseño |
| E03 | Diseño y local | Comparar diagramas, migración y perfiles | Modelo con siete entidades, VPC de tres capas y perfiles comprobados con proveedor simulado | [Red, flujo y ER](Evidencia_03/LEEME.md) · verificado local y simulado AWS |
| E04 | Local y lab | Arranque, navegación, stock, pedidos, imágenes, tablero y recursos cloud | Compose sano, 200 productos y 5 sucursales. Chromium operó en móvil y escritorio | [Capturas](Evidencia_04/LEEME.md) · verificado local, lab pendiente |
| E05 | Local y diseño AWS | Evaluar alarma, escalamiento y recuperación | Configuración de CloudWatch, SNS y escalamiento preparada. El ejercicio local comprueba recuperación de API | [Operación y monitoreo](Evidencia_05/LEEME.md) · verificado local y simulado AWS |
| E06 | Local y GitHub | Instalar con lockfiles, compilar, validar Terraform, auditar y revisar workflow | Build y escaneos locales completados. Actionlint validó el workflow. GitHub requiere ejecutar el run | [Validaciones](Evidencia_06/LEEME.md) · verificado local, GitHub pendiente |
| E07 | Local y diseño AWS | Verificar RBAC, auditoría, objetos privados y respaldo | Rechazo 403 por rol y S3 local sin firma. Consulta de pedidos limitada por usuario/sucursal | [Matriz y registros](Evidencia_07/LEEME.md) · verificado local, IAM cloud pendiente |
| E08 | Local y simulación | Ejecutar PR-01 a PR-12 según ambiente, y resolver el caso de campaña | Pruebas, carga y recuperación registrados. Incidente analizado con cifras hipotéticas | [Resultados PR-01 a PR-12](Evidencia_08/resultados.md) · verificado local y simulado |
| E09 | Estimación | Documentar presupuesto, recursos, moneda, variables y ahorro | Estimación original reconciliada con el expediente. Pendiente cotizar en la región real y medir gasto | [Supuestos y cálculo](Evidencia_09/LEEME.md) · documental |
| E10 | Local y documental | Validar README y preparar demostración académica | Arranque reproducible y guion de 10–15 minutos. Entrega formal en la cuenta del equipo pendiente | [Informe y demo](Evidencia_10/LEEME.md) · verificado local |
