# Elección de proveedor

El expediente corregido, sección 3, contiene la comparación AWS, Azure y Google Cloud, los criterios ponderados y la decisión académica. Los equivalentes de referencia son ECS Fargate / Azure Container Apps / Cloud Run, S3 / Blob Storage / Cloud Storage, RDS PostgreSQL / Azure Database for PostgreSQL / Cloud SQL y CloudWatch / Azure Monitor / Cloud Monitoring.

ECS Fargate permite desplegar la misma imagen de la API sin gestionar hosts. RDS ofrece aislamiento y PITR y S3 mantiene objetos separados y versionados. CloudFront distribuye recursos estáticos y Lambda procesa objetos sin un proceso adicional en ECS. GitHub Actions y Terraform automatizan pruebas y configuración con autorización de cuenta separada.

Documenta región, funciones habilitadas y restricciones observadas en Learner Lab antes de desplegar. La compatibilidad local de objetos se verifica mediante MinIO. [Manuales de AWS](https://docs.aws.amazon.com/).
