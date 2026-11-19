from datetime import UTC, datetime, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import Date, cast, func, select

from ..auth import DB, Admin, roles
from ..models import Detalle, Inventario, Pedido, Producto, Sucursal, Usuario
from ..schemas import Pagina, Resumen, UsuarioCambio, UsuarioOut
from .common import Limite, PaginaNum, page
from .inventory import inventory_query

router = APIRouter(tags=["Administración"])
ReportViewer = Annotated[Usuario, roles("admin", "gerencia")]
CDMX = ZoneInfo("America/Mexico_City")


@router.get("/usuarios", response_model=Pagina[UsuarioOut])
def users(db: DB, _: Admin, pagina: PaginaNum = 1, limite: Limite = 20):
    rows, total = page(db, select(Usuario).order_by(Usuario.id), pagina, limite)
    return {"items": rows.scalars().all(), "total": total, "pagina": pagina, "limite": limite}


@router.patch("/usuarios/{user_id}", response_model=UsuarioOut)
def update_user(user_id: int, payload: UsuarioCambio, db: DB, admin: Admin, request: Request):
    db.execute(select(func.pg_advisory_xact_lock(31260801)))
    db.refresh(admin)
    if admin.rol != "admin" or user_id == admin.id:
        raise HTTPException(403, "El administrador no puede cambiar sus propios permisos.")
    target = db.get(Usuario, user_id, with_for_update=True)
    if target is None:
        raise HTTPException(404, "Usuario no encontrado.")
    needs_branch = payload.rol in {"vendedor", "almacenista"}
    if (needs_branch and payload.sucursal_id is None) or (payload.rol == "cliente" and payload.sucursal_id):
        raise HTTPException(422, "El rol requiere una asignación de sucursal diferente.")
    if payload.sucursal_id is not None and db.get(Sucursal, payload.sucursal_id) is None:
        raise HTTPException(404, "Sucursal no encontrada.")
    target.rol = payload.rol
    target.sucursal_id = payload.sucursal_id
    db.commit()
    request.state.event = "permisos_actualizados"
    return target


@router.get("/reportes/resumen", response_model=Resumen)
def dashboard(db: DB, _: ReportViewer):
    today = datetime.now(CDMX).date()
    start = today - timedelta(days=29)
    start_utc = datetime.combine(start, datetime.min.time(), CDMX).astimezone(UTC)
    day = cast(func.timezone("America/Mexico_City", Pedido.creado_en), Date)
    confirmed = (Pedido.estado == "confirmado", Pedido.creado_en >= start_utc)
    daily = dict(db.execute(select(day, func.sum(Pedido.total)).where(*confirmed).group_by(day)).all())
    by_branch = (
        db.execute(
            select(Sucursal.nombre.label("sucursal"), func.coalesce(func.sum(Pedido.total), 0).label("total"))
            .outerjoin(Pedido, (Pedido.sucursal_id == Sucursal.id) & confirmed[0] & confirmed[1])
            .group_by(Sucursal.id)
            .order_by(Sucursal.id)
        )
        .mappings()
        .all()
    )
    units = func.sum(Detalle.cantidad).label("unidades")
    top = (
        db.execute(
            select(Producto.id.label("producto_id"), Producto.nombre.label("producto"), units)
            .join(Detalle, Detalle.producto_id == Producto.id)
            .join(Pedido, Pedido.id == Detalle.pedido_id)
            .where(*confirmed)
            .group_by(Producto.id)
            .order_by(units.desc(), Producto.id)
            .limit(10)
        )
        .mappings()
        .all()
    )
    query = (
        inventory_query()
        .where(Inventario.existencia < 5)
        .order_by(
            Inventario.existencia,
            Inventario.producto_id,
            Inventario.sucursal_id,
        )
    )
    rows, total = page(db, query, 1, 100)
    dates = [start + timedelta(days=i) for i in range(30)]
    return {
        "ventas_diarias": [{"fecha": d.isoformat(), "total": daily.get(d, 0)} for d in dates],
        "ventas_sucursal": by_branch,
        "top_productos": top,
        "stock_bajo": rows.mappings().all(),
        "total_stock_bajo": total,
    }
