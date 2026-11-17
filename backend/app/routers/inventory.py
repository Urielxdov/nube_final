from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import select

from ..auth import DB, roles
from ..models import Inventario, Movimiento, Producto, Sucursal, Usuario
from ..schemas import Ajuste, InventarioOut, Pagina
from .common import FiltroId, Limite, PaginaNum, page

router = APIRouter(prefix="/inventario", tags=["Inventario"])
Adjuster = Annotated[Usuario, roles("admin", "almacenista")]


def inventory_query():
    return (
        select(
            Inventario.producto_id,
            Producto.nombre.label("producto"),
            Inventario.sucursal_id,
            Sucursal.nombre.label("sucursal"),
            Inventario.existencia,
            Inventario.actualizado_en,
        )
        .join(Producto, Producto.id == Inventario.producto_id)
        .join(Sucursal, Sucursal.id == Inventario.sucursal_id)
        .where(Producto.activo)
    )


@router.get("", response_model=Pagina[InventarioOut])
def inventory(
    db: DB,
    producto_id: FiltroId = None,
    sucursal_id: FiltroId = None,
    pagina: PaginaNum = 1,
    limite: Limite = 30,
):
    query = inventory_query().order_by(Inventario.producto_id, Inventario.sucursal_id)
    if producto_id is not None:
        query = query.where(Inventario.producto_id == producto_id)
    if sucursal_id is not None:
        query = query.where(Inventario.sucursal_id == sucursal_id)
    rows, total = page(db, query, pagina, limite)
    return {"items": rows.mappings().all(), "total": total, "pagina": pagina, "limite": limite}


@router.patch("/{product_id}/{branch_id}", response_model=InventarioOut)
def adjust(product_id: int, branch_id: int, payload: Ajuste, db: DB, user: Adjuster, request: Request):
    if user.rol == "almacenista" and branch_id != user.sucursal_id:
        raise HTTPException(403, "Solo puedes ajustar el inventario de tu sucursal.")
    stock = db.scalar(
        select(Inventario)
        .where(
            Inventario.producto_id == product_id,
            Inventario.sucursal_id == branch_id,
        )
        .with_for_update()
    )
    product = db.scalar(
        select(Producto).where(Producto.id == product_id, Producto.activo).with_for_update(read=True)
    )
    if stock is None or product is None:
        raise HTTPException(404, "Inventario no encontrado.")
    updated = stock.existencia + payload.cantidad
    if not 0 <= updated <= 2147483647:
        raise HTTPException(409, "El ajuste dejaría la existencia fuera del rango permitido.")
    stock.existencia = updated
    stock.actualizado_en = datetime.now(UTC)
    db.add(
        Movimiento(
            producto_id=product_id,
            sucursal_id=branch_id,
            usuario_id=user.id,
            cantidad=payload.cantidad,
            tipo="ajuste",
        )
    )
    branch_name = db.scalar(select(Sucursal.nombre).where(Sucursal.id == branch_id))
    db.commit()
    request.state.event = "inventario_ajustado"
    return InventarioOut(
        producto_id=product_id,
        producto=product.nombre,
        sucursal_id=branch_id,
        sucursal=branch_name,
        existencia=stock.existencia,
        actualizado_en=stock.actualizado_en,
    )
