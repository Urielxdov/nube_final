import os

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

TEST_PASSWORD = "Clave-Demo!2026"
TEST_URI = os.getenv("TEST_DATABASE_URL")
if not TEST_URI or not (make_url(TEST_URI).database or "").endswith("_test"):
    raise RuntimeError(
        "TEST_DATABASE_URL debe apuntar a una base PostgreSQL aislada cuyo nombre termine en _test."
    )
os.environ.update(APP_ENV="test", DATABASE_URL=TEST_URI, JWT_SECRET="solo-para-pytest-0000000000000000000000")


@pytest.fixture(scope="session", autouse=True)
def migrated():
    from app.db import engine

    with engine().connect() as connection:
        version = int(connection.scalar(text("SHOW server_version_num")))
        assert 160000 <= version < 170000, f"Las pruebas requieren PostgreSQL 16. Detectado: {version}"
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture
def clean():
    from app.db import engine

    with engine().begin() as connection:
        connection.execute(
            text(
                "TRUNCATE detalle_pedido, movimientos_inventario, pedidos, inventario, "
                "productos, usuarios, sucursales RESTART IDENTITY"
            )
        )


@pytest.fixture
def client(clean):
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def demo(client):
    from app.db import engine
    from app.seed import populate

    with Session(engine()) as db, db.begin():
        assert populate(db, TEST_PASSWORD)
    return client


@pytest.fixture
def tokens(demo):
    def login(role):
        response = demo.post(
            "/api/auth/login", json={"correo": f"{role}@example.com", "contrasena": TEST_PASSWORD}
        )
        assert response.status_code == 200, response.text
        return {"Authorization": "Bearer " + response.json()["access_token"]}

    return login
