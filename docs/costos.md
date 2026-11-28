# Supuestos y presupuesto para AWS

El presupuesto académico es **$15 000 MXN al mes y $180 000 MXN al año**. La referencia de la sección 8 del expediente es un escenario de 730 h, pago por uso e insumos de `us-east-1`. La producción se diseña para `mx-central-1`. La siguiente tabla reproduce la estimación del expediente por grupos con su supuesto de 18.62 MXN/USD. El tipo de cambio y los precios quedan pendientes de confirmar en una estimación de la región elegida.

| Rubro | Unidad por mes normal | USD académicos | Tipo |
|---|---|---:|---|
| ECS base y picos | 2 tareas 0.5 vCPU / 1 GB × 730 h, más 2 × 150 h | 43.45 | Fijo y variable |
| Lambda | 50 000 invocaciones × 512 MB × 2 s | 0.20 | Variable |
| RDS, gp3 y backup adicional | db.t4g.small Multi-AZ × 730 h, 50 GB por copia y 30 GB adicionales | 61.07 | Fijo y variable |
| S3, archivo y ECR | 100 GB Standard, 2.1 M solicitudes, 50 GB archivo, 5 GB de imágenes | 4.30 | Fijo y variable |
| ALB, NAT, CDN, DNS y tránsito AZ | 730 h ALB/NAT, 1.5 LCU, 30 GB NAT, CDN 500 GB y 15 M solicitudes, 50 GB inter-AZ | 66.29 | Fijo y variable |
| Operación y protección | CloudWatch 15 GB logs, 10 alarmas, 1 dashboard, 3 secretos, WAF y GuardDuty de referencia | 36.15 | Fijo y variable |
| Soporte, dominio y staging | Soporte y dominio de referencia, 1 tarea + RDS micro durante 8 h × 22 días | 37.66 | Fijo y variable |
| **Mes normal** | Suma de escenario | **249.12** | **4 638.61 MXN** |
| **Año con campaña** | 10 × 249.12 + 2 × 347.53 | **3 186.26** | **59 328.16 MXN** |

El escenario financiero incluye servicios opcionales del expediente y una clase de archivo distinta de la regla Glacier del respaldo Terraform. Sirve como presupuesto de referencia. El costo observado en AWS y la cotización actual están pendientes. Al reproducir, elige la región, las horas y contadores de la tabla, agrega IPv4 pública y SNS cuando correspondan, revisa beneficios, impuestos y límites, y conserva enlace o PDF de la estimación. [AWS Pricing Calculator](https://calculator.aws/).

Opciones de ahorro para evaluar:

- Conservar el endpoint S3 gateway para evitar procesamiento NAT en tráfico S3.
- Usar Single-AZ en laboratorios de datos ficticios y limitar sus horas activas. El perfil de producción mantiene Multi-AZ.
- Revisar retención de logs, transiciones de backups y etiquetas de costo. Mantener los archivos necesarios para recuperación.
- Escalar dentro del rango de capacidad aprobado y reducir horas adicionales tras campaña.
- Cachear assets con hash y miniaturas versionadas. Medir tasa de aciertos antes de habilitar métricas adicionales de pago.
