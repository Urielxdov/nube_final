# Operación y monitoreo

Revisa [monitoring.tf](../../../infra/monitoring.tf), [compute.tf](../../../infra/compute.tf) y el [procedimiento operativo](../../operacion.md). El perfil simulado valida la topología. Adjunta posteriormente el dashboard CloudWatch, estados de tareas, métricas, configuración de escalamiento, una alarma visible y confirmación de suscripción SNS. Configura la alerta dentro de la cuenta autorizada. El indicador CacheHitRate requiere métricas adicionales del CDN si se habilita.
