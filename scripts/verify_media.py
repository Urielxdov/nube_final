import json
from urllib.error import HTTPError
from urllib.request import urlopen


def main():
    with urlopen("http://localhost:8080/api/productos?buscar=TEC-0001", timeout=8) as response:
        item = json.load(response)["items"][0]
    url = item["imagen_url"]
    assert url.startswith("/imagenes/") and url.endswith(".webp")
    with urlopen("http://localhost:8080" + url, timeout=8) as response:
        data = response.read(12)
        assert response.headers.get_content_type() == "image/webp"
        assert data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    unsigned = "http://localhost:9000/tecno-imagenes-local/productos/miniaturas/" + url.split("/")[-1]
    try:
        urlopen(unsigned, timeout=8).close()
    except HTTPError as error:
        assert error.code == 403
    else:
        raise AssertionError("El bucket MinIO permitió leer un objeto sin firma.")
    print("WebP servida por la aplicación. Lectura directa de MinIO sin firma: HTTP 403.")


if __name__ == "__main__":
    main()
