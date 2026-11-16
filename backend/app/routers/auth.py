from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Request
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from ..auth import DB, DUMMY_HASH, CurrentUser, access_token, hash_password, unauthorized, verify_password
from ..models import Usuario
from ..schemas import Login, Registro, Token, UsuarioOut

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/registro", status_code=202)
def register(payload: Registro, db: DB):
    db.execute(
        insert(Usuario)
        .values(
            nombre=payload.nombre,
            correo=payload.correo.lower(),
            hash_contrasena=hash_password(payload.contrasena),
            rol="cliente",
        )
        .on_conflict_do_nothing(index_elements=[Usuario.correo])
    )
    db.commit()
    return {
        "mensaje": "Si el correo está disponible, la cuenta quedó registrada. Ya puedes intentar iniciar sesión."
    }


@router.post("/login", response_model=Token)
def login(payload: Login, db: DB, request: Request):
    user = db.scalar(select(Usuario).where(Usuario.correo == payload.correo.lower()).with_for_update())
    now = datetime.now(UTC)
    locked = user is not None and user.bloqueado_hasta is not None and user.bloqueado_hasta > now
    valid = verify_password(
        payload.contrasena, user.hash_contrasena.encode() if user and not locked else DUMMY_HASH
    )
    if user is None or locked or not valid:
        request.state.event = "login_fallido"
        if user is not None and not locked:
            if user.bloqueado_hasta is not None:
                user.intentos_fallidos = 0
                user.bloqueado_hasta = None
            user.intentos_fallidos += 1
            if user.intentos_fallidos >= 5:
                user.bloqueado_hasta = now + timedelta(minutes=15)
            db.commit()
        raise unauthorized()
    user.intentos_fallidos = 0
    user.bloqueado_hasta = None
    db.commit()
    request.state.actor = user.id
    return Token(access_token=access_token(user.id))


@router.get("/me", response_model=UsuarioOut)
def me(user: CurrentUser):
    return user
