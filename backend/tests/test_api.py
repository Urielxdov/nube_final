from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from threading import Barrier

import jwt
from app.auth import ISSUER
from app.config import settings
from app.db import engine
from app.models import Detalle, Inventario, Movimiento, Pedido, Producto, Sucursal, Usuario
from app.seed import populate
from conftest import TEST_PASSWORD
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

FIELDS = {
    "sku": "TEST-0001",
    "nombre": "Equipo de pruebas",
    "descripcion": "Ficticio",
    "precio": "42.50",
    "categoria": "Cómputo",
}


def post_order(api, headers, branches=1, items=((1, 1),), key=None):
    return api.post(
        "/api/pedidos",
        json={
            "sucursal_id": branches,
            "items": [{"producto_id": product, "cantidad": quantity} for product, quantity in items],
        },
        headers={**headers, **({"Idempotency-Key": key} if key else {})},
    )


def stock(product_id=1, branch_id=1, amount=None):
    with Session(engine()) as db, db.begin():
        row = db.get(Inventario, (product_id, branch_id))
        if amount is not None:
            row.existencia = amount
        return row.existencia


def audit_counts():
    with Session(engine()) as db:
        return tuple(
            db.scalar(select(func.count()).select_from(table)) for table in (Pedido, Detalle, Movimiento)
        )


def test_catalog_health_and_seed(demo):
    assert demo.get("/api/health").json()["estado"] == "ok"
    assert demo.get("/api/docs").status_code == 200
    assert "/api/pedidos" in demo.get("/api/openapi.json").json()["paths"]
    assert len(demo.get("/api/sucursales").json()) == 5
    first = demo.get("/api/productos?pagina=1&limite=6").json()
    second = demo.get("/api/productos?pagina=2&limite=6").json()
    assert first["total"] == second["total"] == 200
    assert {p["id"] for p in first["items"]}.isdisjoint(p["id"] for p in second["items"])
    assert demo.get("/api/productos?buscar=TEC-0001&categoria=Cómputo").json()["total"] == 1
    assert demo.get("/api/productos?buscar=%25").json()["total"] == 0
    assert len(demo.get("/api/inventario?producto_id=1").json()["items"]) == 5
    with Session(engine()) as db, db.begin():
        assert not populate(db, TEST_PASSWORD)
        assert db.scalar(select(func.count()).select_from(Sucursal)) == 5
        assert db.scalar(select(func.count()).select_from(Usuario).where(Usuario.rol == "cliente")) == 50
        inconsistent = db.scalar(
            text("""
            SELECT count(*) FROM inventario i
            WHERE i.existencia <> (SELECT coalesce(sum(cantidad), 0) FROM movimientos_inventario m
                WHERE (m.producto_id, m.sucursal_id) = (i.producto_id, i.sucursal_id))
        """)
        )
        assert inconsistent == 0


def test_register_and_login(demo):
    payload = {"nombre": "Cliente nuevo", "correo": "registro@example.com", "contrasena": TEST_PASSWORD}
    assert demo.post("/api/auth/registro", json={**payload, "rol": "admin"}).status_code == 422
    assert demo.post("/api/auth/registro", json={**payload, "contrasena": "Á7!" * 24}).status_code == 422
    first = demo.post("/api/auth/registro", json=payload)
    assert first.status_code == 202
    assert demo.post("/api/auth/registro", json=payload).json() == first.json()
    token = demo.post("/api/auth/login", json={k: payload[k] for k in ("correo", "contrasena")}).json()
    profile = demo.get("/api/auth/me", headers={"Authorization": "Bearer " + token["access_token"]}).json()
    assert profile["rol"] == "cliente" and profile["sucursal_id"] is None
    assert "hash_contrasena" not in profile


def test_lockout_and_token_expiration(demo):
    credentials = {"correo": "cliente@example.com", "contrasena": TEST_PASSWORD}
    wrong = demo.post("/api/auth/login", json={"correo": "ausente@example.com", "contrasena": "incorrecta"})
    for _ in range(5):
        invalid = demo.post("/api/auth/login", json={**credentials, "contrasena": "incorrecta"})
        assert invalid.status_code == 401 and invalid.json() == wrong.json()
    assert demo.post("/api/auth/login", json=credentials).status_code == 401
    now = datetime.now(UTC)
    with Session(engine()) as db, db.begin():
        user = db.scalar(select(Usuario).where(Usuario.correo == credentials["correo"]))
        assert user.intentos_fallidos == 5 and timedelta(
            minutes=14
        ) < user.bloqueado_hasta - now <= timedelta(minutes=15)
        user.bloqueado_hasta = now - timedelta(seconds=1)
        user_id = user.id
    assert demo.post("/api/auth/login", json=credentials).status_code == 200
    with Session(engine()) as db:
        assert db.get(Usuario, user_id).intentos_fallidos == 0
    expired = jwt.encode(
        {
            "sub": str(user_id),
            "iss": ISSUER,
            "aud": "web",
            "iat": now - timedelta(minutes=31),
            "exp": now - timedelta(minutes=1),
        },
        settings().jwt_secret.get_secret_value(),
        algorithm="HS256",
    )
    assert demo.get("/api/auth/me", headers={"Authorization": "Bearer " + expired}).status_code == 401


def test_scope_and_roles(demo, tokens):
    customer, seller, warehouse, manager, admin = (
        tokens("cliente"),
        tokens("vendedor"),
        tokens("almacenista"),
        tokens("gerencia"),
        tokens("admin"),
    )
    assert demo.post("/api/productos", headers=customer, json=FIELDS).status_code == 403
    assert demo.get("/api/usuarios", headers=manager).status_code == 403
    assert demo.get("/api/reportes/resumen", headers=customer).status_code == 403
    assert demo.patch("/api/inventario/1/2", headers=warehouse, json={"cantidad": 1}).status_code == 403
    assert post_order(demo, seller, branches=2).status_code == 403
    assert post_order(demo, manager).status_code == 403
    order = demo.get("/api/pedidos", headers=admin).json()["items"]
    own_id = demo.get("/api/auth/me", headers=customer).json()["id"]
    foreign_order = next(row for row in order if row["usuario_id"] != own_id and row["sucursal_id"] != 1)
    assert demo.get(f"/api/pedidos/{foreign_order['id']}", headers=customer).status_code == 404
    assert demo.get(f"/api/pedidos/{foreign_order['id']}", headers=warehouse).status_code == 404
    assert demo.get(f"/api/pedidos/{foreign_order['id']}", headers=manager).status_code == 200
    for headers in (seller, warehouse):
        assert all(o["sucursal_id"] == 1 for o in demo.get("/api/pedidos", headers=headers).json()["items"])
    assert all(o["usuario_id"] == own_id for o in demo.get("/api/pedidos", headers=customer).json()["items"])
    assert demo.patch(f"/api/usuarios/{own_id}", headers=admin, json={"rol": "gerencia"}).status_code == 200
    assert demo.get("/api/reportes/resumen", headers=customer).status_code == 200


def test_product_history_idempotency_and_archival(demo, tokens):
    admin, buyer = tokens("admin"), tokens("cliente")
    created = demo.post("/api/productos", headers=admin, json={**FIELDS, "sku": "test-0001"})
    assert created.status_code == 201, created.text
    product = created.json()
    pid = product["id"]
    assert product["sku"] == "TEST-0001"
    assert demo.post("/api/productos", headers=admin, json=FIELDS).status_code == 409
    assert demo.patch(f"/api/inventario/{pid}/1", headers=admin, json={"cantidad": 5}).status_code == 200
    key = "test-idempotente-1"
    order = post_order(demo, buyer, items=((pid, 1), (pid, 2)), key=key)
    assert order.status_code == 201, order.text
    assert order.json()["total"] == "127.50" and len(order.json()["detalle"]) == 1
    assert stock(pid) == 2
    repeated = post_order(demo, buyer, items=((pid, 3),), key=key)
    assert repeated.status_code == 200 and repeated.json() == order.json()
    assert post_order(demo, buyer, items=((pid, 2),), key=key).status_code == 409
    assert stock(pid) == 2
    assert (
        demo.put(f"/api/productos/{pid}", headers=admin, json={**FIELDS, "precio": "50.00"}).status_code
        == 200
    )
    assert demo.delete(f"/api/productos/{pid}", headers=admin).status_code == 204
    assert demo.get(f"/api/productos/{pid}").status_code == 404
    saved = demo.get(f"/api/pedidos/{order.json()['id']}", headers=buyer).json()
    assert saved["detalle"] == [{"producto_id": pid, "cantidad": 3, "precio_unitario": "42.50"}]
    with Session(engine()) as db:
        assert db.get(Producto, pid).activo is False
        movement = db.scalar(
            select(Movimiento).where(Movimiento.producto_id == pid, Movimiento.tipo == "salida")
        )
        assert movement and movement.cantidad == -3 and movement.usuario_id == order.json()["usuario_id"]


def test_multi_line_rollback_and_invalid_quantity(demo, tokens):
    buyer = tokens("cliente")
    stock(1, amount=10)
    stock(2, amount=0)
    before = audit_counts()
    assert post_order(demo, buyer, items=((1, 2), (2, 1))).status_code == 409
    for invalid in (0, -2, 1.2, True, "1"):
        assert post_order(demo, buyer, items=((1, invalid),)).status_code == 422
    assert stock() == 10
    assert audit_counts() == before


def test_last_piece_with_two_postgresql_connections(demo, tokens):
    buyer, seller = tokens("cliente"), tokens("vendedor")
    stock(amount=1)
    other_branch = stock(branch_id=2)
    before = audit_counts()
    barrier = Barrier(2)

    def attempt(headers):
        barrier.wait(timeout=8)
        return post_order(demo, headers)

    # Hold the same row temporarily to ensure both HTTP requests reach the DB lock queue.
    with ThreadPoolExecutor(max_workers=2) as pool:
        with engine().begin() as locked:
            locked.execute(text("SELECT * FROM inventario WHERE producto_id=1 AND sucursal_id=1 FOR UPDATE"))
            futures = [pool.submit(attempt, headers) for headers in (buyer, seller)]
            with engine().connect() as observer:
                deadline = datetime.now(UTC) + timedelta(seconds=8)
                while True:
                    observer.execute(text("SELECT pg_stat_clear_snapshot()"))
                    active = observer.scalar(
                        text("""
                        SELECT count(DISTINCT pid) FROM pg_stat_activity
                        WHERE datname=current_database() AND wait_event_type='Lock'
                          AND query LIKE 'SELECT inventario.%FOR UPDATE'
                    """)
                    )
                    if active == 2 or datetime.now(UTC) >= deadline:
                        break
                assert active == 2
        statuses = sorted(item.result(timeout=10).status_code for item in futures)
    assert statuses == [201, 409]
    assert stock() == 0 and stock(branch_id=2) == other_branch
    assert audit_counts() == tuple(value + 1 for value in before)


def test_concurrent_adjustments_have_one_audit_per_commit(demo, tokens):
    a, b = tokens("admin"), tokens("almacenista")
    stock(amount=2)
    before = audit_counts()
    barrier = Barrier(2)

    def adjust(headers):
        barrier.wait(timeout=8)
        return demo.patch("/api/inventario/1/1", headers=headers, json={"cantidad": -2}).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(adjust, (a, b))) == [200, 409]
    assert stock() == 0 and audit_counts()[-1] == before[-1] + 1


def test_report_aggregates(demo, tokens):
    summary = demo.get("/api/reportes/resumen", headers=tokens("gerencia")).json()
    assert len(summary["ventas_diarias"]) == 30
    assert len(summary["ventas_sucursal"]) == 5
    daily = sum(Decimal(row["total"]) for row in summary["ventas_diarias"])
    assert daily > 0 and daily == sum(Decimal(row["total"]) for row in summary["ventas_sucursal"])
    assert len(summary["top_productos"]) == 10 and len(summary["stock_bajo"]) <= 100
    assert summary["total_stock_bajo"] >= len(summary["stock_bajo"]) > 0
    assert all(row["existencia"] < 5 for row in summary["stock_bajo"])
