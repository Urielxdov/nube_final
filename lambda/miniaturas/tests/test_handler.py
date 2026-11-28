import io

import pytest
from botocore.exceptions import ClientError
from miniaturas.handler import InvalidImage, build_thumbnail, process_event, thumbnail_name
from PIL import Image


def test_resize_and_format():
    raw = io.BytesIO()
    Image.new("RGB", (600, 400), "green").save(raw, "JPEG")
    with Image.open(io.BytesIO(build_thumbnail(raw.getvalue(), "image/jpeg"))) as image:
        assert image.size == (300, 200) and image.format == "WEBP"
    with pytest.raises(InvalidImage):
        build_thumbnail(raw.getvalue(), "image/png")
    with pytest.raises(InvalidImage):
        build_thumbnail(b"texto", "image/jpeg")


def test_invalid_png_checksum():
    raw = io.BytesIO()
    Image.new("RGB", (20, 20), "green").save(raw, "PNG")
    data = bytearray(raw.getvalue())
    data[data.index(b"IDAT") + 6] ^= 1
    with pytest.raises(InvalidImage):
        build_thumbnail(data, "image/png")


def test_event_uses_version_key_and_ignores_thumbnail_events():
    key = "productos/originales/1/" + "a" * 32
    raw = io.BytesIO()
    Image.new("RGB", (20, 40)).save(raw, "PNG")

    class Store:
        def __init__(self):
            self.writes = []

        def get_object(self, **kwargs):
            assert kwargs["VersionId"] == "v1" and kwargs["Key"] == key
            return {"Body": io.BytesIO(raw.getvalue()), "ContentType": "image/png"}

        def put_object(self, **kwargs):
            assert kwargs["IfNoneMatch"] == "*"
            if kwargs["Key"] in self.writes:
                raise ClientError({"Error": {"Code": "PreconditionFailed"}}, "PutObject")
            self.writes.append(kwargs["Key"])

    def event(path):
        return {"s3": {"bucket": {"name": "imagenes"}, "object": {"key": path, "versionId": "v1"}}}

    store = Store()
    thumb = "productos/miniaturas/" + thumbnail_name(key, "v1")
    assert process_event({"Records": [event(key), event(thumb), event(key)]}, store) == {"procesadas": 2}
    assert store.writes == [thumb]
    assert thumbnail_name(key, "v1") != thumbnail_name(key, "v2")
