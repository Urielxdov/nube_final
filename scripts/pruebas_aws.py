"""Pruebas funcionales contra un despliegue real (laboratorio). Uso:
    DEMO_PASSWORD=... python scripts/pruebas_aws.py --url https://<cloudfront> --salida reporte.txt
Crea datos ficticios (productos con SKU PRAWS-*) en el ambiente indicado. No imprime contraseñas ni tokens.
"""

import argparse
import json
import os
import struct
import sys
import threading
import time
import uuid
import zlib
from urllib.error import HTTPError
from urllib.request import Request, urlopen

resultados: list[tuple[str, str, bool, str]] = []


def http(method, url, body=None, token=None, headers=None, raw=False):
    cabeceras = {"Accept": "application/json", **(headers or {})}
    datos = None
    if body is not None and not raw:
        datos = json.dumps(body).encode()
        cabeceras["Content-Type"] = "application/json"
    elif raw:
        datos = body
    if token:
        cabeceras["Authorization"] = f"Bearer {token}"
    try:
        with urlopen(Request(url, data=datos, method=method, headers=cabeceras), timeout=30) as r:
            contenido = r.read()
            tipo = r.headers.get("Content-Type", "")
            return r.status, (json.loads(contenido) if "json" in tipo and contenido else contenido), r.headers
    except HTTPError as e:
        contenido = e.read()
        try:
            return e.code, json.loads(contenido), e.headers
        except ValueError:
            return e.code, contenido, e.headers


def registrar(prueba, nombre, ok, detalle=""):
    resultados.append((prueba, nombre, ok, detalle))
    print(f"[{'OK' if ok else 'FALLA'}] {prueba} {nombre}" + (f" - {detalle}" if detalle else ""), flush=True)


def png(ancho=640, alto=480):
    filas = b"".join(
        b"\x00" + b"".join(bytes((x * 255 // ancho, y * 255 // alto, 128)) for x in range(ancho))
        for y in range(alto)
    )

    def trozo(tipo, datos):
        c = struct.pack(">I", len(datos)) + tipo + datos
        return c + struct.pack(">I", zlib.crc32(tipo + datos) & 0xFFFFFFFF)

    return (
        b"\x89PNG\r\n\x1a\n"
        + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, 2, 0, 0, 0))
        + trozo(b"IDAT", zlib.compress(filas))
        + trozo(b"IEND", b"")
    )


def multipart(campos, archivo, tipo):
    limite = uuid.uuid4().hex
    partes = []
    for nombre, valor in campos.items():
        partes.append(
            f'--{limite}\r\nContent-Disposition: form-data; name="{nombre}"\r\n\r\n{valor}\r\n'.encode()
        )
    partes.append(
        f'--{limite}\r\nContent-Disposition: form-data; name="file"; filename="x"\r\nContent-Type: {tipo}\r\n\r\n'.encode()
        + archivo
        + b"\r\n"
    )
    partes.append(f"--{limite}--\r\n".encode())
    return b"".join(partes), f"multipart/form-data; boundary={limite}"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--url", required=True)
    p.add_argument("--salida")
    base = p.parse_args().url.rstrip("/")
    clave = os.environ["DEMO_PASSWORD"]
    api = base + "/api"

    def login(correo, contrasena=clave):
        estado, cuerpo, _ = http("POST", api + "/auth/login", {"correo": correo, "contrasena": contrasena})
        return estado, (cuerpo.get("access_token") if isinstance(cuerpo, dict) else None)

    # PR-06 Login
    estado, admin = login("admin@example.com")
    registrar("PR-06", "login válido devuelve JWT bearer", estado == 200 and bool(admin), f"HTTP {estado}")
    estado, _ = login("admin@example.com", "ContraseñaIncorrecta1!")
    registrar("PR-06", "contraseña incorrecta devuelve 401", estado == 401, f"HTTP {estado}")
    estado, cuerpo, _ = http("GET", api + "/auth/me", token=admin)
    registrar(
        "PR-06",
        "/auth/me con JWT válido",
        estado == 200 and cuerpo.get("rol") == "admin",
        f"HTTP {estado}, rol={cuerpo.get('rol') if isinstance(cuerpo, dict) else '?'}",
    )
    estado, _, _ = http("GET", api + "/auth/me")
    registrar("PR-06", "/auth/me sin token devuelve 401", estado == 401, f"HTTP {estado}")
    codigos = [login("cliente49@example.com", "Incorrecta123!")[0] for _ in range(5)]
    estado, _ = login("cliente49@example.com")
    registrar(
        "PR-06",
        "bloqueo tras 5 fallos (el intento válido se rechaza)",
        estado in (401, 423, 429),
        f"5 fallos={codigos}, intento válido=HTTP {estado}",
    )

    _, cliente = login("cliente01@example.com")
    _, cliente2 = login("cliente02@example.com")
    _, cliente3 = login("cliente03@example.com")
    _, almacen = login("almacenista@example.com")

    # PR-02 Catálogo
    estado, c, _ = http("GET", api + "/productos?limite=10&pagina=1")
    estado2, c2, _ = http("GET", api + "/productos?limite=10&pagina=2")
    ids1, ids2 = {i["id"] for i in c["items"]}, {i["id"] for i in c2["items"]}
    registrar(
        "PR-02",
        "paginación: 200 productos y páginas disjuntas",
        c["total"] == 200 and not ids1 & ids2 and len(ids1) == 10,
        f"total={c['total']}, pág1={len(ids1)}, pág2={len(ids2)}, intersección={len(ids1 & ids2)}",
    )
    _, categorias, _ = http("GET", api + "/productos/categorias")
    _, porcat, _ = http("GET", api + "/productos?limite=100&categoria=" + categorias[0].replace(" ", "%20"))
    registrar(
        "PR-02",
        "filtro por categoría",
        all(i["categoria"] == categorias[0] for i in porcat["items"]) and porcat["total"] > 0,
        f"categoría '{categorias[0]}': {porcat['total']} productos",
    )
    palabra = c["items"][0]["nombre"].split()[0]
    _, busq, _ = http("GET", api + "/productos?buscar=" + palabra)
    registrar("PR-02", "búsqueda por texto", busq["total"] > 0, f"'{palabra}': {busq['total']} resultados")
    _, sucursales, _ = http("GET", api + "/sucursales")
    registrar("PR-02", "cinco sucursales", len(sucursales) == 5, f"{len(sucursales)} sucursales")
    suc1, suc2 = sucursales[0]["id"], sucursales[1]["id"]

    def stock(producto, sucursal):
        _, inv, _ = http("GET", f"{api}/inventario?producto_id={producto}&sucursal_id={sucursal}&limite=5")
        return inv["items"][0]["existencia"] if inv["items"] else None

    # PR-07 Autorización
    nuevo = {
        "sku": f"PRAWS-{uuid.uuid4().hex[:8].upper()}",
        "nombre": "Producto de prueba AWS",
        "descripcion": "Datos ficticios",
        "precio": "99.50",
        "categoria": categorias[0],
    }
    estado, _, _ = http("POST", api + "/productos", nuevo, token=cliente)
    registrar("PR-07", "cliente crea producto → 403", estado == 403, f"HTTP {estado}")
    estado, _, _ = http("GET", api + "/usuarios", token=cliente)
    registrar("PR-07", "cliente lista usuarios → 403", estado == 403, f"HTTP {estado}")
    estado, _, _ = http("GET", api + "/reportes/resumen", token=cliente)
    registrar("PR-07", "cliente consulta el tablero → 403", estado == 403, f"HTTP {estado}")
    estado, _, _ = http(
        "PATCH", f"{api}/inventario/{c['items'][0]['id']}/{suc2}", {"cantidad": 1}, token=almacen
    )
    registrar("PR-07", "almacenista ajusta otra sucursal → 403", estado == 403, f"HTTP {estado}")
    estado, _, _ = http("POST", api + "/productos", nuevo)
    registrar("PR-07", "crear producto sin sesión → 401", estado == 401, f"HTTP {estado}")

    # PR-03 Pedido y rollback
    estado, prod, _ = http("POST", api + "/productos", nuevo, token=admin)
    registrar("PR-03", "admin crea producto de prueba", estado == 201, f"HTTP {estado}")
    pid = prod["id"]
    estado, _, _ = http("PATCH", f"{api}/inventario/{pid}/{suc1}", {"cantidad": 5}, token=admin)
    registrar(
        "PR-03",
        "admin ajusta existencia +5 (auditada)",
        estado == 200,
        f"HTTP {estado}, existencia={stock(pid, suc1)}",
    )
    llave = "pr03-" + uuid.uuid4().hex[:16]
    estado, ped, _ = http(
        "POST",
        api + "/pedidos",
        {"sucursal_id": suc1, "items": [{"producto_id": pid, "cantidad": 2}]},
        token=cliente,
        headers={"Idempotency-Key": llave},
    )
    ok = estado == 201 and str(ped["total"]) in ("199.00", "199.0", "199") and stock(pid, suc1) == 3
    registrar(
        "PR-03",
        "pedido de 2 piezas: total en servidor y descuento de stock",
        ok,
        f"HTTP {estado}, total={ped.get('total') if isinstance(ped, dict) else '?'}, existencia={stock(pid, suc1)} (esperado 3)",
    )
    estado, rep, _ = http(
        "POST",
        api + "/pedidos",
        {"sucursal_id": suc1, "items": [{"producto_id": pid, "cantidad": 2}]},
        token=cliente,
        headers={"Idempotency-Key": llave},
    )
    registrar(
        "PR-03",
        "reintento con la misma clave no duplica",
        estado == 200 and rep["id"] == ped["id"] and stock(pid, suc1) == 3,
        f"HTTP {estado}, existencia={stock(pid, suc1)}",
    )
    otro = c["items"][0]["id"]
    antes = stock(otro, suc1)
    estado, _, _ = http(
        "POST",
        api + "/pedidos",
        {
            "sucursal_id": suc1,
            "items": [{"producto_id": otro, "cantidad": 1}, {"producto_id": pid, "cantidad": 9}],
        },
        token=cliente,
    )
    registrar(
        "PR-03",
        "pedido multirrenglón sin stock → 409 y rollback completo",
        estado == 409 and stock(otro, suc1) == antes and stock(pid, suc1) == 3,
        f"HTTP {estado}, línea válida {antes}→{stock(otro, suc1)}, existencia={stock(pid, suc1)}",
    )
    estado, hist, _ = http("GET", api + "/pedidos", token=cliente)
    estado2, ajeno, _ = http("GET", api + f"/pedidos/{ped['id']}", token=cliente2)
    registrar(
        "PR-07",
        "cliente ve su pedido y otro cliente recibe 404",
        estado == 200 and any(i["id"] == ped["id"] for i in hist["items"]) and estado2 == 404,
        f"propio=HTTP {estado}, ajeno=HTTP {estado2}",
    )

    # PR-08 Concurrencia sobre la última pieza
    estado, ultimo, _ = http(
        "POST",
        api + "/productos",
        {**nuevo, "sku": f"PRAWS-{uuid.uuid4().hex[:8].upper()}", "nombre": "Ultima pieza AWS"},
        token=admin,
    )
    uid = ultimo["id"]
    http("PATCH", f"{api}/inventario/{uid}/{suc1}", {"cantidad": 1}, token=admin)
    salidas, barrera = [], threading.Barrier(2)

    def pedir(token):
        barrera.wait()
        salidas.append(
            http(
                "POST",
                api + "/pedidos",
                {"sucursal_id": suc1, "items": [{"producto_id": uid, "cantidad": 1}]},
                token=token,
            )[0]
        )

    hilos = [threading.Thread(target=pedir, args=(t,)) for t in (cliente2, cliente3)]
    [h.start() for h in hilos]
    [h.join() for h in hilos]
    registrar(
        "PR-08",
        "dos pedidos simultáneos por la última pieza: un 201 y un 409",
        sorted(salidas) == [201, 409] and stock(uid, suc1) == 0,
        f"respuestas={sorted(salidas)}, existencia final={stock(uid, suc1)}",
    )

    # PR-09 Imágenes
    estado, im, _ = http(
        "POST",
        api + "/productos",
        {**nuevo, "sku": f"PRAWS-{uuid.uuid4().hex[:8].upper()}", "nombre": "Producto con imagen AWS"},
        token=admin,
    )
    iid = im["id"]
    _, carga, _ = http("POST", f"{api}/productos/{iid}/imagen/presign", {"tipo": "image/png"}, token=admin)
    cuerpo, tipo = multipart(carga["campos"], png(), "image/png")
    estado_s3, _, _ = http("POST", carga["url"], cuerpo, headers={"Content-Type": tipo}, raw=True)
    estado, conf, _ = http(
        "POST",
        f"{api}/productos/{iid}/imagen/confirmar",
        {"confirmacion": carga["confirmacion"]},
        token=admin,
    )
    registrar(
        "PR-09",
        "carga del original a S3 con POST prefirmado y confirmación",
        estado_s3 in (200, 204) and estado == 200,
        f"S3 HTTP {estado_s3}, confirmar HTTP {estado}",
    )
    url_min, inicio = None, time.time()
    while time.time() - inicio < 90:
        _, vista, _ = http("GET", f"{api}/productos/{iid}")
        url_min = vista.get("imagen_url") if isinstance(vista, dict) else None
        if url_min:
            ruta = url_min if url_min.startswith("http") else base + url_min
            estado, contenido, cab = http("GET", ruta, raw=False)
            if estado == 200:
                registrar(
                    "PR-09",
                    "miniatura generada por Lambda y servida por CloudFront",
                    cab.get("Content-Type", "").startswith("image/"),
                    f"HTTP 200, {cab.get('Content-Type')}, {len(contenido)} bytes, {time.time() - inicio:.0f} s tras la carga",
                )
                break
        time.sleep(3)
    else:
        registrar(
            "PR-09",
            "miniatura generada por Lambda y servida por CloudFront",
            False,
            f"sin miniatura en 90 s, imagen_url={url_min}",
        )
    _, carga2, _ = http("POST", f"{api}/productos/{iid}/imagen/presign", {"tipo": "image/png"}, token=admin)
    cuerpo, tipo = multipart(carga2["campos"], b"esto no es una imagen", "image/png")
    http("POST", carga2["url"], cuerpo, headers={"Content-Type": tipo}, raw=True)
    estado, _, _ = http(
        "POST",
        f"{api}/productos/{iid}/imagen/confirmar",
        {"confirmacion": carga2["confirmacion"]},
        token=admin,
    )
    registrar("PR-09", "archivo que no es imagen se rechaza", estado in (400, 415, 422), f"HTTP {estado}")

    fallas = [r for r in resultados if not r[2]]
    resumen = f"\n{len(resultados) - len(fallas)} de {len(resultados)} comprobaciones superadas."
    print(resumen)
    if p.parse_args().salida:
        with open(p.parse_args().salida, "w", encoding="utf-8") as f:
            f.write(f"# {time.strftime('%Y-%m-%d %H:%M')} pruebas_aws.py contra {base}\n")
            for prueba, nombre, ok, detalle in resultados:
                f.write(
                    f"[{'OK' if ok else 'FALLA'}] {prueba} {nombre}"
                    + (f" - {detalle}" if detalle else "")
                    + "\n"
                )
            f.write(resumen + "\n")
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    main()
