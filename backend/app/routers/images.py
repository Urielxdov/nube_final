from contextlib import closing
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from botocore.exceptions import ClientError
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from miniaturas.handler import MAX_BYTES, ORIGINAL, THUMBNAIL, InvalidImage, read_original

from ..auth import DB, ISSUER, Admin
from ..config import settings
from ..schemas import CargaOut, ImagenConfirmacion, ImagenIn, ProductoOut
from ..storage import process_local_upload, s3_client
from .catalog import get_product, product_view

router = APIRouter(tags=["Imágenes"])
media = APIRouter(include_in_schema=False)


@router.post("/productos/{product_id}/imagen/presign", response_model=CargaOut)
def presign(product_id: int, payload: ImagenIn, db: DB, user: Admin):
    get_product(db, product_id, active_only=True)
    config = settings()
    key = f"productos/originales/{product_id}/{uuid4().hex}"
    expires = datetime.now(UTC) + timedelta(minutes=5)
    upload = s3_client(browser=True).generate_presigned_post(
        Bucket=config.s3_bucket,
        Key=key,
        Fields={"Content-Type": payload.tipo},
        Conditions=[{"Content-Type": payload.tipo}, ["content-length-range", 1, MAX_BYTES]],
        ExpiresIn=300,
    )
    token = jwt.encode(
        {
            "sub": str(user.id),
            "iss": ISSUER,
            "aud": "carga-imagen",
            "exp": expires,
            "key": key,
            "tipo": payload.tipo,
        },
        config.jwt_secret.get_secret_value(),
        algorithm="HS256",
    )
    return CargaOut(url=upload["url"], campos=upload["fields"], confirmacion=token, max_bytes=MAX_BYTES)


@router.post("/productos/{product_id}/imagen/confirmar", response_model=ProductoOut)
def confirm(product_id: int, payload: ImagenConfirmacion, db: DB, user: Admin, request: Request):
    config = settings()
    try:
        claims = jwt.decode(
            payload.confirmacion,
            config.jwt_secret.get_secret_value(),
            algorithms=["HS256"],
            issuer=ISSUER,
            audience="carga-imagen",
            subject=str(user.id),
            options={"require": ["sub", "exp", "key", "tipo"]},
        )
        key = claims["key"]
        if not ORIGINAL.fullmatch(key) or not key.startswith(f"productos/originales/{product_id}/"):
            raise ValueError("Clave fuera del flujo")
    except (jwt.InvalidTokenError, ValueError, TypeError) as error:
        raise HTTPException(422, "La confirmación no corresponde a esta carga o ya expiró.") from error

    get_product(db, product_id, active_only=True)
    s3 = s3_client()
    try:
        info = s3.head_object(Bucket=config.s3_bucket, Key=key)
        version = info.get("VersionId")
        if (
            not 0 < info["ContentLength"] <= MAX_BYTES
            or info.get("ContentType") != claims["tipo"]
            or not version
            or version == "null"
        ):
            raise InvalidImage("Metadatos de carga inválidos.")
        if config.s3_endpoint:
            if not process_local_upload(s3, config.s3_bucket, key, version):
                raise InvalidImage("Contenido no admitido.")
        else:
            read_original(s3, config.s3_bucket, key, version)
    except InvalidImage as error:
        raise HTTPException(
            422, "Usa una imagen JPEG, PNG o WebP válida, de hasta 5 MB y 20 megapíxeles."
        ) from error
    except ClientError as error:
        code = error.response.get("Error", {}).get("Code")
        if code in {"404", "NoSuchKey", "NoSuchVersion", "NotFound"}:
            raise HTTPException(409, "La carga aún no está disponible en el almacenamiento.") from error
        raise
    product = get_product(db, product_id, active_only=True, for_update=True)
    product.imagen_key, product.imagen_version = key, version
    db.commit()
    request.state.event = "imagen_asociada"
    return product_view(product)


@media.get("/imagenes/{name}")
def local_image(name: str):
    config = settings()
    if not config.s3_endpoint or not THUMBNAIL.fullmatch(name):
        raise HTTPException(404, "Miniatura no encontrada.")
    try:
        obj = s3_client().get_object(Bucket=config.s3_bucket, Key=f"productos/miniaturas/{name}")
    except ClientError as error:
        if error.response.get("Error", {}).get("Code") in {"NoSuchKey", "404"}:
            raise HTTPException(404, "Miniatura no encontrada.") from error
        raise

    def stream():
        with closing(obj["Body"]) as body:
            yield from body.iter_chunks()

    return StreamingResponse(
        stream(),
        media_type="image/webp",
        headers={
            "Cache-Control": "public, max-age=31536000, immutable",
            "Content-Length": str(obj["ContentLength"]),
        },
    )
