import hashlib
import json
from collections import Counter
from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Request, Response
from sqlalchemy import func, select

from ..auth import DB, CurrentUser, roles
from ..models import Detalle, Inventario, Movimiento, Pedido, Producto, Sucursal, Usuario
from ..schemas import Pagina, PedidoIn, PedidoOut
from .common import Limite, PaginaNum, page

router = APIRouter(prefix="/pedidos", tags=["Pedidos"])
Buyer = Annotated[Usuario, roles("cliente", "vendedor")]
Key = Annotated[str | None, Header(alias="Idempotency-Key", pattern=r"^[A-Za-z0-9_-]{8,80}$")]


def scoped_orders(user):
    query = select(Pedido)
    if user.rol == "cliente":
        return query.where(Pedido.usuario_id == user.id)
    if user.rol in {"vendedor", "almacenista"}:
        return query.where(Pedido.sucursal_id == user.sucursal_id)
    return query


@router.post("", response_model=PedidoOut, status_code=201, responses={200: {"model": PedidoOut}})
def create_order(
    payload: PedidoIn, db: DB, user: Buyer, request: Request, response: Response, key: Key = None
):
    branch_id = payload.sucursal_id
    if user.rol == "vendedor" and branch_id != user.sucursal_id:
        raise HTTPException(403, "Solo puedes registrar pedidos de tu sucursal.")
    counts = Counter()
    for line in payload.items:
        counts[line.producto_id] += line.cantidad
    if max(counts.values()) > 10000:
        raise HTTPException(422, "La cantidad acumulada por producto supera 10 000 unidades.")
    fingerprint = None
    if key is not None:
        fingerprint = hashlib.sha256(json.dumps([branch_id, sorted(counts.items())]).encode()).hexdigest()
        db.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(f"pedido:{user.id}:{key}", 0))))
        existing = db.scalar(select(Pedido).where(Pedido.usuario_id == user.id, Pedido.idempotencia == key))
        if existing is not None:
            if fingerprint != existing.huella:
                raise HTTPException(409, "La clave de idempotencia ya se usó con un pedido diferente.")
            response.status_code = 200
            db.commit()
            return existing
    if db.get(Sucursal, branch_id) is None:
        raise HTTPException(404, "Sucursal no encontrada.")

    stocks = {
        row.producto_id: row
        for row in db.scalars(
            select(Inventario)
            .where(Inventario.sucursal_id == branch_id, Inventario.producto_id.in_(counts))
            .order_by(Inventario.producto_id, Inventario.sucursal_id)
            .with_for_update()
        )
    }
    products = {
        p.id: p
        for p in db.scalars(
            select(Producto).where(Producto.id.in_(counts)).order_by(Producto.id).with_for_update(read=True)
        )
    }
    for product_id, quantity in counts.items():
        product = products.get(product_id)
        stock = stocks.get(product_id)
        if product is None or not product.activo:
            raise HTTPException(409, f"El producto {product_id} ya no está disponible.")
        if stock is None or stock.existencia < quantity:
            raise HTTPException(409, f"Existencia insuficiente para {product.nombre} en esta sucursal.")

    order = Pedido(
        usuario_id=user.id,
        sucursal_id=branch_id,
        idempotencia=key,
        huella=fingerprint,
        estado="confirmado",
        total=Decimal("0.00"),
        detalle=[],
    )
    now = datetime.now(UTC)
    for product_id, quantity in sorted(counts.items()):
        price = products[product_id].precio
        order.total += price * quantity
        order.detalle.append(Detalle(producto_id=product_id, cantidad=quantity, precio_unitario=price))
        stocks[product_id].existencia -= quantity
        stocks[product_id].actualizado_en = now
        db.add(
            Movimiento(
                producto_id=product_id,
                sucursal_id=branch_id,
                usuario_id=user.id,
                cantidad=-quantity,
                tipo="salida",
            )
        )
    db.add(order)
    db.commit()
    request.state.event = "pedido_confirmado"
    return order


@router.get("", response_model=Pagina[PedidoOut])
def orders(db: DB, user: CurrentUser, pagina: PaginaNum = 1, limite: Limite = 20):
    query = scoped_orders(user).order_by(Pedido.creado_en.desc(), Pedido.id.desc())
    rows, total = page(db, query, pagina, limite)
    return {"items": rows.scalars().all(), "total": total, "pagina": pagina, "limite": limite}


@router.get("/{order_id}", response_model=PedidoOut)
def order_detail(order_id: int, db: DB, user: CurrentUser):
    order = db.scalar(scoped_orders(user).where(Pedido.id == order_id))
    if order is None:
        raise HTTPException(404, "Pedido no encontrado.")
    return order
