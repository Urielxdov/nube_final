# Roles, seguridad y datos

Consulta la [matriz de permisos y riesgos](../../operacion.md), [pruebas de API](../../../backend/tests/test_api.py), [configuración privada de S3](../../../infra/storage.tf), [separación IAM](../../../infra/iam.tf) y [red](../../../infra/network.tf). Para evidencia real de AWS, captura el historial de infraestructura, TLS y MFA o mecanismos del laboratorio, según los permisos de la cuenta. La auditoría transaccional local se respalda en los resultados de Pytest y restauración.

La [muestra de logs sanitizados](auditoria_local.jsonl) contiene eventos observados de pedidos e imágenes del ambiente ficticio. Los registros conservan el ID de solicitud, ruta parametrizada y actor numérico cuando está disponible.
