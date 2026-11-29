import os
from urllib.parse import urlsplit

from locust import HttpUser, between, events, task
from locust.exception import StopUser


@events.test_start.add_listener
def local_only(environment, **_kwargs):
    host = urlsplit(environment.host or "")
    # Solo local por defecto. Un laboratorio autorizado se habilita nombrando su host exacto en LOCUST_ALLOW_HOST.
    permitidos = {"localhost", "127.0.0.1", "::1", os.environ.get("LOCUST_ALLOW_HOST") or None}
    if host.scheme not in {"http", "https"} or host.hostname not in permitidos:
        if environment.runner:
            environment.runner.quit()
        environment.process_exit_code = 2
        raise StopUser("El escenario de este repositorio utiliza únicamente el entorno local.")


class CatalogUser(HttpUser):
    wait_time = between(0.5, 1.5)

    @task(6)
    def catalog(self):
        with self.client.get(
            "/api/productos?pagina=1&limite=12", name="Catálogo", catch_response=True, allow_redirects=False
        ) as response:
            if response.status_code != 200 or "items" not in response.json():
                response.failure("El catálogo no devolvió la página esperada.")

    @task(2)
    def search(self):
        self.client.get(
            "/api/productos",
            params={"buscar": "Laptop", "categoria": "Cómputo"},
            name="Búsqueda",
            allow_redirects=False,
        )

    @task(1)
    def inventory(self):
        self.client.get("/api/inventario?producto_id=1", name="Existencias", allow_redirects=False)
