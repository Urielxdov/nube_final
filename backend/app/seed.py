from argparse import ArgumentParser
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from random import Random
from uuid import uuid4

from faker import Faker
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .auth import hash_password
from .config import settings
from .db import engine
from .models import Detalle, Inventario, Movimiento, Pedido, Producto, Sucursal, Usuario
from .schemas import Registro
from .storage import process_local_upload, s3_client

DEMO_ACCOUNTS = {
    "admin": "Administración Demo",
    "gerencia": "Gerencia Demo",
    "vendedor": "Ventas Demo",
    "almacenista": "Almacén Demo",
    "cliente": "Cliente Demo",
}
BRANCHES = [
    ("León Centro", "León"),
    ("León Norte", "León"),
    ("Irapuato", "Irapuato"),
    ("Celaya", "Celaya"),
    ("Querétaro", "Santiago de Querétaro"),
]
MODELS = {
    "Cómputo": ["Laptop", "Mini PC", "Estación de trabajo", "Chromebook", "Equipo de escritorio"],
    "Accesorios": ["Teclado mecánico", "Ratón inalámbrico", "Concentrador USB-C", "Alfombrilla", "Webcam"],
    "Audio": [
        "Audífonos Bluetooth",
        "Micrófono de escritorio",
        "Barra de sonido",
        "Bocina portátil",
        "Diadema",
    ],
    "Redes": ["Router Wi-Fi", "Punto de acceso", "Switch Ethernet", "Adaptador Wi-Fi", "Repetidor"],
    "Almacenamiento": ["SSD NVMe", "SSD SATA", "Disco portátil", "Unidad USB", "Tarjeta de memoria"],
    "Monitores": [
        "Monitor IPS",
        "Monitor 4K",
        "Monitor ultrapanorámico",
        "Monitor portátil",
        "Monitor gaming",
    ],
}


def populate(db, password):
    db.execute(select(func.pg_advisory_xact_lock(31260802)))
    if db.scalar(select(Producto.id).where(Producto.sku == "TEC-0001")) is not None:
        return False
    if db.scalar(select(func.count()).select_from(Usuario)) or db.scalar(
        select(func.count()).select_from(Sucursal)
    ):
        raise SystemExit("El seed requiere una base de demostración vacía.")
    rng = Random(2026)
    fake = Faker("es_MX")
    fake.seed_instance(2026)
    password_hash = hash_password(password)

    branches = [Sucursal(nombre=name, ciudad=city) for name, city in BRANCHES]
    db.add_all(branches)
    db.flush()
    demo = {
        role: Usuario(
            nombre=name,
            correo=f"{role}@example.com",
            hash_contrasena=password_hash,
            rol=role,
            sucursal_id=branches[0].id if role in {"vendedor", "almacenista"} else None,
        )
        for role, name in DEMO_ACCOUNTS.items()
    }
    customers = [demo["cliente"]] + [
        Usuario(
            nombre=fake.name(),
            correo=f"cliente{i:02d}@example.com",
            hash_contrasena=password_hash,
            rol="cliente",
        )
        for i in range(1, 50)
    ]
    db.add_all([*demo.values(), *customers[1:]])
    category_names = list(MODELS)
    products = []
    for index in range(200):
        category = category_names[index % len(category_names)]
        model = MODELS[category][index // len(category_names) % len(MODELS[category])]
        series = 100 + index
        price = Decimal(rng.randint(349, 28999) if category == "Cómputo" else rng.randint(179, 8499))
        products.append(
            Producto(
                sku=f"TEC-{index + 1:04d}",
                nombre=f"{model} Serie {series}",
                descripcion=f"{model} de la línea Serie {series}. Disponible para pedido por sucursal.",
                precio=price + Decimal("0.90"),
                categoria=category,
            )
        )
    db.add_all(products)
    db.flush()

    now = datetime.now(UTC).replace(microsecond=0)
    opening = now - timedelta(days=35)
    stocks = {}
    for product in products:
        for branch in branches:
            stock = rng.choices([0, 1, 4, rng.randint(8, 85)], weights=[5, 7, 9, 79])[0]
            row = Inventario(
                producto_id=product.id, sucursal_id=branch.id, existencia=stock, actualizado_en=opening
            )
            db.add(row)
            stocks[product.id, branch.id] = row
            if stock:
                db.add(
                    Movimiento(
                        producto_id=product.id,
                        sucursal_id=branch.id,
                        usuario_id=demo["admin"].id,
                        cantidad=stock,
                        tipo="apertura",
                        fecha=opening,
                    )
                )

    for index in range(100):
        branch = branches[index % len(branches)]
        customer = customers[index % len(customers)]
        when = now - timedelta(days=(99 - index) * 27 / 99, hours=3)
        selected = [
            product for product in rng.sample(products, 8) if stocks[product.id, branch.id].existencia >= 3
        ][:2]
        if not selected:
            continue
        order = Pedido(
            usuario_id=customer.id,
            sucursal_id=branch.id,
            estado="confirmado",
            total=Decimal("0.00"),
            detalle=[],
            creado_en=when,
        )
        for product in selected:
            quantity = rng.randint(1, 3)
            row = stocks[product.id, branch.id]
            row.existencia -= quantity
            row.actualizado_en = when
            order.total += product.precio * quantity
            order.detalle.append(
                Detalle(producto_id=product.id, cantidad=quantity, precio_unitario=product.precio)
            )
            db.add(
                Movimiento(
                    producto_id=product.id,
                    sucursal_id=branch.id,
                    usuario_id=customer.id,
                    cantidad=-quantity,
                    tipo="salida",
                    fecha=when,
                )
            )
        db.add(order)
    return True


def seed_product_image(db, config):
    product = db.scalar(select(Producto).where(Producto.sku == "TEC-0001").with_for_update())
    if product is None or product.imagen_key:
        return
    bucket = config.s3_bucket
    key = f"productos/originales/{product.id}/{uuid4().hex}"
    s3 = s3_client()
    obj = s3.put_object(
        Bucket=bucket, Key=key, Body=config.demo_product_image.read_bytes(), ContentType="image/png"
    )
    version = obj.get("VersionId")
    if not version or not process_local_upload(s3, bucket, key, version):
        raise SystemExit("No se pudo crear la miniatura de demostración.")
    product.imagen_key, product.imagen_version = key, version


def main():
    parser = ArgumentParser(description="Poblar PostgreSQL con datos ficticios.")
    parser.add_argument("--allow-lab", action="store_true")
    options = parser.parse_args()
    config = settings()
    if config.app_env == "prod" or (config.app_env == "lab" and not options.allow_lab):
        raise SystemExit("El seed solo se permite en desarrollo o en un laboratorio habilitado expresamente.")
    if config.demo_password is None:
        raise SystemExit("Configura DEMO_PASSWORD para el laboratorio.")
    password = config.demo_password.get_secret_value()
    Registro(nombre="Seed", correo="cliente@example.com", contrasena=password)
    with Session(engine()) as db, db.begin():
        created = populate(db, password)
        if config.app_env == "local" and config.s3_endpoint and config.demo_product_image:
            seed_product_image(db, config)
    print("Datos demo generados." if created else "Los datos demo ya existen.")


if __name__ == "__main__":
    main()
