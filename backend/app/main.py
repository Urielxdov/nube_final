import json
import logging
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .config import settings
from .db import engine
from .routers import auth, catalog, images, inventory, management, orders

config = settings()
docs_enabled = config.app_env != "prod"
app = FastAPI(
    title="TecnoSoluciones Global",
    version="1.0.0",
    docs_url="/api/docs" if docs_enabled else None,
    openapi_url="/api/openapi.json" if docs_enabled else None,
    redoc_url=None,
    swagger_ui_oauth2_redirect_url=None,
)
logger = logging.getLogger("uvicorn.error")

for router in (
    auth.router,
    catalog.router,
    inventory.router,
    orders.router,
    images.router,
    management.router,
):
    app.include_router(router, prefix="/api")
app.include_router(images.media)

if config.web_origin:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[config.web_origin],
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
        expose_headers=["X-Request-ID"],
    )


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError):
    details = [
        {"campo": ".".join(map(str, field["loc"])), "mensaje": field["msg"]} for field in error.errors()
    ]
    return JSONResponse(
        {"detail": "Revisa los datos del formulario.", "errores": details},
        status_code=422,
    )


@app.middleware("http")
async def request_log(request: Request, call_next):
    started = perf_counter()
    request_id = str(uuid4())
    try:
        response = await call_next(request)
    except Exception as error:
        logger.error(
            json.dumps({"evento": "error_interno", "request_id": request_id, "tipo": type(error).__name__})
        )
        response = JSONResponse({"detail": "Ocurrió un error interno."}, status_code=500)
    route = getattr(request.scope.get("route"), "path", None)
    response.headers.update(
        {
            "X-Request-ID": request_id,
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
        }
    )
    if route == "/api/docs":
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; script-src https://cdn.jsdelivr.net 'unsafe-inline'; "
            "style-src https://cdn.jsdelivr.net 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; "
            "frame-ancestors 'none'; base-uri 'none'"
        )
    elif not route or not route.startswith("/imagenes/") or response.status_code != 200:
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
        )
    if not route or not route.startswith("/imagenes/") or response.status_code != 200:
        response.headers["Cache-Control"] = "no-store"
    event = {
        "evento": getattr(request.state, "event", "solicitud"),
        "request_id": request_id,
        "metodo": request.method,
        "ruta": route,
        "estado": response.status_code,
        "duracion_ms": round((perf_counter() - started) * 1000, 2),
    }
    actor = getattr(request.state, "actor", None)
    if actor is not None:
        event["usuario_id"] = actor
    logger.info(json.dumps(event, ensure_ascii=False))
    return response


@app.get("/api/health", tags=["Operación"])
def health():
    try:
        with engine().connect() as connection:
            if not connection.scalar(text("SELECT to_regclass('public.productos') IS NOT NULL")):
                raise HTTPException(503, "Servicio temporalmente no disponible.")
    except SQLAlchemyError as error:
        raise HTTPException(503, "Servicio temporalmente no disponible.") from error
    return {"estado": "ok", "instancia": config.instance_id}
