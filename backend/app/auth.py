from datetime import UTC, datetime, timedelta
from typing import Annotated

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import settings
from .db import database
from .models import Usuario

DB = Annotated[Session, Depends(database)]
BEARER = HTTPBearer(auto_error=False)
ISSUER = "tecnosoluciones"
DUMMY_HASH = bcrypt.hashpw(b"verificacion-sin-cuenta", bcrypt.gensalt())


def hash_password(value: str) -> str:
    return bcrypt.hashpw(value.encode(), bcrypt.gensalt()).decode()


def verify_password(value: str, password_hash: bytes) -> bool:
    raw = value.encode()
    if not 0 < len(raw) <= 72:
        bcrypt.checkpw(b"verificacion-sin-cuenta", DUMMY_HASH)
        return False
    return bcrypt.checkpw(raw, password_hash)


def access_token(user_id: int) -> str:
    now = datetime.now(UTC)
    config = settings()
    return jwt.encode(
        {
            "sub": str(user_id),
            "iss": ISSUER,
            "aud": "web",
            "iat": now,
            "exp": now + timedelta(minutes=config.token_minutes),
        },
        config.jwt_secret.get_secret_value(),
        algorithm="HS256",
    )


def unauthorized():
    return HTTPException(
        401, "Credenciales inválidas o sesión no disponible.", headers={"WWW-Authenticate": "Bearer"}
    )


def current_user(
    request: Request,
    db: DB,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(BEARER)],
) -> Usuario:
    if credentials is None:
        raise unauthorized()
    try:
        token = jwt.decode(
            credentials.credentials,
            settings().jwt_secret.get_secret_value(),
            algorithms=["HS256"],
            issuer=ISSUER,
            audience="web",
            options={"require": ["sub", "iat", "exp"]},
        )
        user_id = int(token["sub"])
        if not 0 < user_id <= 2147483647:
            raise ValueError("ID fuera de rango")
    except (jwt.InvalidTokenError, ValueError) as error:
        raise unauthorized() from error
    user = db.get(Usuario, user_id)
    if user is None:
        raise unauthorized()
    request.state.actor = user.id
    return user


CurrentUser = Annotated[Usuario, Depends(current_user)]


def roles(*allowed: str):
    def authorized(user: CurrentUser):
        if user.rol not in allowed:
            raise HTTPException(403, "Tu rol no tiene permiso para esta acción.")
        return user

    return Depends(authorized)


Admin = Annotated[Usuario, roles("admin")]
