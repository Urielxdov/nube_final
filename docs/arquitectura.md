# Arquitectura de TecnoSoluciones

## Flujo lógico

```mermaid
flowchart LR
  U[Usuarios / cinco sucursales] -->|HTTPS| CF[CloudFront]
  CF -->|SPA y assets, OAC| WEB[(S3 frontend privado)]
  CF -->|Miniaturas, OAC| IMG[(S3 imágenes privado)]
  CF -->|API sin caché| ALB[ALB]
  ALB --> API[ECS Fargate / FastAPI]
  ECR[ECR] --> API
  API -->|TLS verificado| DB[(RDS PostgreSQL 16)]
  API -->|Autoriza el POST| U
  U -->|POST prefirmado y HTTPS| IMG
  IMG -->|ObjectCreated de originales| L[Lambda miniaturas]
  L -->|WebP| IMG
  DB -.-> B[(RDS PITR y S3 respaldo lógico)]
  API --> CW[CloudWatch]
  ALB --> CW
  DB --> CW
  L --> CW
  CW --> SNS[SNS]
```

Local usa Nginx como frontend y proxy de `/api` y `/imagenes`, con FastAPI, PostgreSQL 16 y MinIO en la red de Compose. Los uploads se firman con la URL pública de MinIO en loopback y el API usa el endpoint interno. Nginx sirve las rutas profundas y conserva los estados de la API.

## Red y entornos

```mermaid
flowchart TB
  CF[CloudFront] --> ALB
  subgraph VPC[tecno-vpc 10.0.0.0/16]
    subgraph PUB[Pública · A 10.0.1.0/24 · B 10.0.2.0/24]
      ALB[ALB en las dos AZ]
      IGW[Internet Gateway]
      NAT[NAT Gateway en A]
      NAT --> IGW
    end
    subgraph APP[Aplicación privada]
      A[ECS A · 10.0.11.0/24]
      B[ECS B · 10.0.12.0/24]
    end
    subgraph DATA[Datos privados sin ruta pública]
      DB[RDS A · 10.0.21.0/24]
      ST[RDS B · 10.0.22.0/24 · réplica en prod]
    end
    GS[Endpoint gateway S3]
    ALB -->|TCP 8000| A
    ALB -->|TCP 8000| B
    A -->|TCP 5432| DB
    B -->|TCP 5432| DB
    A --> GS
    B --> GS
    A -->|Otros destinos HTTPS| NAT
    B -->|Otros destinos HTTPS| NAT
    DB -.-> ST
  end
  GS --> S3[(S3 regional)]
```

| Capa VPC `10.0.0.0/16` | AZ A | AZ B | Ruta / acceso |
|---|---|---|---|
| Pública | 10.0.1.0/24 | 10.0.2.0/24 | IGW. ALB desde CloudFront y NAT en A |
| App privada | 10.0.11.0/24 | 10.0.12.0/24 | Entrada TCP 8000 desde SG ALB. Salida HTTPS por NAT o endpoint S3 y TCP 5432 a DB |
| Datos privada | 10.0.21.0/24 | 10.0.22.0/24 | Entrada TCP 5432 desde SG app y tareas autorizadas. Sin ruta pública |

Lab propone `us-east-1`, PostgreSQL Single-AZ y dos tareas ECS. Producción diseña `mx-central-1`, RDS Multi-AZ, dos a seis tareas y escalamiento al 60 % de CPU. El perfil de campaña de ocho a veinte tareas se configura de forma explícita. Verifica clases, AZ y recursos habilitados en la cuenta antes de aplicar.

## Modelo entidad relación

```mermaid
erDiagram
  SUCURSALES ||--o{ USUARIOS : asigna
  SUCURSALES ||--o{ INVENTARIO : contiene
  PRODUCTOS ||--o{ INVENTARIO : existe
  PRODUCTOS ||--o{ MOVIMIENTOS_INVENTARIO : afecta
  SUCURSALES ||--o{ MOVIMIENTOS_INVENTARIO : ubica
  USUARIOS ||--o{ MOVIMIENTOS_INVENTARIO : registra
  USUARIOS ||--o{ PEDIDOS : crea
  SUCURSALES ||--o{ PEDIDOS : atiende
  PEDIDOS ||--|{ DETALLE_PEDIDO : tiene
  PRODUCTOS ||--o{ DETALLE_PEDIDO : incluye
  INVENTARIO {
    int producto_id PK,FK
    int sucursal_id PK,FK
    int existencia
  }
  DETALLE_PEDIDO {
    int pedido_id PK,FK
    int producto_id PK,FK
    int cantidad
    numeric precio_unitario
  }
  PRODUCTOS {
    int id PK
    string sku UK
    numeric precio
    boolean activo
  }
```

Los importes se almacenan como `NUMERIC` y el API los serializa como cadenas decimales para evitar pérdida de precisión durante el transporte. Se auditan variaciones y salidas con actor y fecha UTC. Las relaciones y restricciones completas están en [la migración inicial](../backend/alembic/versions/0001_esquema_inicial.py).
