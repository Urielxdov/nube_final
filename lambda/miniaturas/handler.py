import hashlib
import io
import logging
import re
import warnings
from contextlib import closing
from urllib.parse import unquote_plus

import boto3
from botocore.exceptions import ClientError
from PIL import Image, ImageOps, UnidentifiedImageError

LOGGER = logging.getLogger(__name__)
MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 20_000_000
FORMATS = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}
ORIGINAL = re.compile(r"productos/originales/[1-9][0-9]*/[a-f0-9]{32}")
THUMBNAIL = re.compile(r"[a-f0-9]{32}-[a-f0-9]{24}\.webp")


class InvalidImage(ValueError):
    pass


def thumbnail_name(key, version):
    digest = hashlib.sha256(version.encode()).hexdigest()[:24]
    return f"{key.rsplit('/', 1)[-1]}-{digest}.webp"


def build_thumbnail(raw, mime):
    if not raw or len(raw) > MAX_BYTES or mime not in FORMATS:
        raise InvalidImage("Formato o tamaño inválido.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw), formats=[FORMATS[mime]]) as img:
                if img.width * img.height > MAX_PIXELS or getattr(img, "is_animated", False):
                    raise InvalidImage("Dimensiones o número de cuadros inválidos.")
                img.verify()
            with Image.open(io.BytesIO(raw), formats=[FORMATS[mime]]) as img:
                resized = ImageOps.exif_transpose(img)
                resized.thumbnail((300, 300), Image.Resampling.LANCZOS)
                resized = resized.convert(
                    "RGBA" if "A" in resized.getbands() or "transparency" in resized.info else "RGB"
                )
                output = io.BytesIO()
                resized.save(output, "WEBP", quality=84)
                return output.getvalue()
    except (
        UnidentifiedImageError,
        OSError,
        SyntaxError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as error:
        raise InvalidImage("El contenido no coincide con un formato de imagen admitido.") from error


def read_original(s3, bucket, key, version):
    obj = s3.get_object(Bucket=bucket, Key=key, VersionId=version)
    with closing(obj["Body"]) as body:
        return build_thumbnail(body.read(MAX_BYTES + 1), obj.get("ContentType"))


def process_event(event, s3):
    processed = 0
    for record in event.get("Records", []):
        data = record["s3"]
        bucket = data["bucket"]["name"]
        key = unquote_plus(data["object"]["key"])
        version = data["object"].get("versionId")
        if not ORIGINAL.fullmatch(key) or not version or version == "null":
            continue
        try:
            thumbnail = read_original(s3, bucket, key, version)
        except InvalidImage:
            LOGGER.warning("imagen_invalida")
            continue
        try:
            s3.put_object(
                Bucket=bucket,
                Key=f"productos/miniaturas/{thumbnail_name(key, version)}",
                Body=thumbnail,
                ContentType="image/webp",
                CacheControl="public, max-age=31536000, immutable",
                IfNoneMatch="*",
            )
        except ClientError as error:
            if error.response.get("Error", {}).get("Code") not in {"PreconditionFailed", "412"}:
                raise
        processed += 1
    return {"procesadas": processed}


def lambda_handler(event, context):
    try:
        return process_event(event, boto3.client("s3"))
    except Exception as error:
        LOGGER.error("procesamiento_fallido tipo=%s", type(error).__name__)
        raise RuntimeError("Error al procesar la miniatura.") from None
