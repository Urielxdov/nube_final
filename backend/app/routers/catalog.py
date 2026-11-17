from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request, Response
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError

from ..auth import DB, Admin
from ..models import Inventario, Producto, Sucursal
from ..schemas import Pagina, ProductoIn, ProductoOut, SucursalOut
from .common import Limite, PaginaNum, escaped_search, page

router = APIRouter(tags=["Catálogo"])


def product_view(product):
    from ..storage import thumbnail_url

    return ProductoOut(
        id=product.id,
        sku=product.sku,
        nombre=product.nombre,
        descripcion=product.descripcion,
        precio=product.precio,
        categoria=product.categoria,
        activo=product.activo,
        imagen_url=thumbnail_url(product),
    )


def get_product(db, product_id, *, for_update=False, active_only=False):
    query = select(Producto).where(Producto.id == product_id)
    if active_only:
        query = query.where(Producto.activo)
    if for_update:
        query = query.with_for_update()
    product = db.scalar(query)
    if product is None:
        raise HTTPException(404, "Producto no encontrado.")
    return product


def catalog(db, buscar, categoria, pagina, limite, *, all_products=False):
    query = select(Producto).order_by(Producto.id)
    if not all_products:
        query = query.where(Producto.activo)
    if buscar and buscar.strip():
        term = escaped_search(buscar.strip())
        query = query.where(
            or_(Producto.nombre.ilike(term), Producto.sku.ilike(term), Producto.descripcion.ilike(term))
        )
    if categoria:
        query = query.where(Producto.categoria == categoria)
    rows, total = page(db, query, pagina, limite)
    return Pagina[ProductoOut](
        items=[product_view(product) for product in rows.scalars()],
        total=total,
        pagina=pagina,
        limite=limite,
    )


Busqueda = Annotated[str, Query(max_length=120)]
Categoria = Annotated[str, Query(max_length=80)]


@router.get("/productos", response_model=Pagina[ProductoOut])
def products(
    db: DB, buscar: Busqueda = "", categoria: Categoria = "", pagina: PaginaNum = 1, limite: Limite = 12
):
    return catalog(db, buscar, categoria, pagina, limite)


@router.get("/productos/categorias", response_model=list[str])
def categories(db: DB):
    return list(
        db.scalars(select(Producto.categoria).where(Producto.activo).distinct().order_by(Producto.categoria))
    )


@router.get("/productos/admin", response_model=Pagina[ProductoOut])
def admin_products(
    db: DB,
    _: Admin,
    buscar: Busqueda = "",
    categoria: Categoria = "",
    pagina: PaginaNum = 1,
    limite: Limite = 12,
):
    return catalog(db, buscar, categoria, pagina, limite, all_products=True)


@router.get("/productos/{product_id}", response_model=ProductoOut)
def product_detail(product_id: int, db: DB):
    return product_view(get_product(db, product_id, active_only=True))


def commit_product(db):
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if error.orig.sqlstate == "23505":
            raise HTTPException(409, "El SKU ya está registrado.") from error
        raise


@router.post("/productos", status_code=201, response_model=ProductoOut)
def add_product(payload: ProductoIn, db: DB, _: Admin, request: Request):
    product = Producto(**payload.model_dump())
    db.add(product)
    try:
        db.flush()
    except IntegrityError as error:
        db.rollback()
        if error.orig.sqlstate == "23505":
            raise HTTPException(409, "El SKU ya está registrado.") from error
        raise
    db.add_all(Inventario(producto_id=product.id, sucursal_id=sid) for sid in db.scalars(select(Sucursal.id)))
    db.commit()
    request.state.event = "producto_creado"
    return product_view(product)


@router.put("/productos/{product_id}", response_model=ProductoOut)
def edit_product(product_id: int, payload: ProductoIn, db: DB, _: Admin, request: Request):
    product = get_product(db, product_id, for_update=True)
    for field, value in payload.model_dump().items():
        setattr(product, field, value)
    commit_product(db)
    request.state.event = "producto_editado"
    return product_view(product)


@router.delete("/productos/{product_id}", status_code=204)
def archive_product(product_id: int, db: DB, _: Admin, request: Request):
    product = get_product(db, product_id, for_update=True)
    product.activo = False
    db.commit()
    request.state.event = "producto_dado_de_baja"
    return Response(status_code=204)


@router.get("/sucursales", response_model=list[SucursalOut])
def branches(db: DB):
    return list(db.scalars(select(Sucursal).order_by(Sucursal.id)))
