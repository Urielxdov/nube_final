import argparse
import json
from urllib.request import urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8080")
    options = parser.parse_args()
    base = options.url.rstrip("/")

    def get(path):
        with urlopen(base + path, timeout=12) as response:
            return response.read()

    assert b"TecnoSoluciones Global" in get("/")
    assert b"TecnoSoluciones Global" in get("/inventario")
    health = json.loads(get("/api/health"))
    assert health["estado"] == "ok" and health["instancia"]
    catalog = json.loads(get("/api/productos?limite=2"))
    assert isinstance(catalog["items"], list) and len(catalog["items"]) <= 2
    branches = json.loads(get("/api/sucursales"))
    print(
        f"SPA, ruta profunda, health y catálogo operativos. Productos: {catalog['total']}, sucursales: {len(branches)}."
    )


if __name__ == "__main__":
    main()
