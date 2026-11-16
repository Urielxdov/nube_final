from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

ROLES = ("cliente", "vendedor", "almacenista", "admin", "gerencia")


class Base(DeclarativeBase):
    pass


class Sucursal(Base):
    __tablename__ = "sucursales"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), unique=True)
    ciudad: Mapped[str] = mapped_column(String(100))


class Usuario(Base):
    __tablename__ = "usuarios"
    __table_args__ = (
        CheckConstraint("rol IN ('cliente','vendedor','almacenista','admin','gerencia')", name="usuario_rol"),
        CheckConstraint(
            "(rol <> 'cliente' OR sucursal_id IS NULL) AND "
            "(rol NOT IN ('vendedor','almacenista') OR sucursal_id IS NOT NULL)",
            name="usuario_sucursal_rol",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    correo: Mapped[str] = mapped_column(String(254), unique=True)
    hash_contrasena: Mapped[str] = mapped_column(String(60))
    rol: Mapped[str] = mapped_column(String(20), server_default="cliente")
    sucursal_id: Mapped[int | None] = mapped_column(ForeignKey("sucursales.id"), index=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    intentos_fallidos: Mapped[int] = mapped_column(server_default="0")
    bloqueado_hasta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Producto(Base):
    __tablename__ = "productos"
    __table_args__ = (CheckConstraint("precio > 0", name="producto_precio_positivo"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(40), unique=True)
    nombre: Mapped[str] = mapped_column(String(150))
    descripcion: Mapped[str] = mapped_column(Text)
    precio: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    categoria: Mapped[str] = mapped_column(String(80), index=True)
    imagen_key: Mapped[str | None] = mapped_column(String(200))
    imagen_version: Mapped[str | None] = mapped_column(String(1024))
    activo: Mapped[bool] = mapped_column(server_default="true")


class Inventario(Base):
    __tablename__ = "inventario"
    __table_args__ = (CheckConstraint("existencia >= 0", name="inventario_existencia_no_negativa"),)
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"), primary_key=True)
    sucursal_id: Mapped[int] = mapped_column(ForeignKey("sucursales.id"), primary_key=True, index=True)
    existencia: Mapped[int] = mapped_column(server_default="0")
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Movimiento(Base):
    __tablename__ = "movimientos_inventario"
    __table_args__ = (
        CheckConstraint("cantidad <> 0", name="movimiento_cantidad_no_cero"),
        CheckConstraint("tipo IN ('ajuste','salida','apertura')", name="movimiento_tipo"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"), index=True)
    sucursal_id: Mapped[int] = mapped_column(ForeignKey("sucursales.id"), index=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    cantidad: Mapped[int]
    tipo: Mapped[str] = mapped_column(String(20))
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Pedido(Base):
    __tablename__ = "pedidos"
    __table_args__ = (
        CheckConstraint("total > 0", name="pedido_total_positivo"),
        UniqueConstraint("usuario_id", "idempotencia", name="pedido_idempotencia_usuario"),
        Index("ix_pedido_sucursal_fecha", "sucursal_id", "creado_en"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    sucursal_id: Mapped[int] = mapped_column(ForeignKey("sucursales.id"))
    total: Mapped[Decimal] = mapped_column(Numeric(20, 2))
    estado: Mapped[str] = mapped_column(String(20), server_default="confirmado")
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    idempotencia: Mapped[str | None] = mapped_column(String(80))
    huella: Mapped[str | None] = mapped_column(String(64))
    detalle: Mapped[list["Detalle"]] = relationship(order_by="Detalle.producto_id", lazy="selectin")


class Detalle(Base):
    __tablename__ = "detalle_pedido"
    __table_args__ = (
        CheckConstraint("cantidad > 0", name="detalle_cantidad_positiva"),
        CheckConstraint("precio_unitario > 0", name="detalle_precio_positivo"),
    )
    pedido_id: Mapped[int] = mapped_column(ForeignKey("pedidos.id"), primary_key=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"), primary_key=True, index=True)
    cantidad: Mapped[int]
    precio_unitario: Mapped[Decimal] = mapped_column(Numeric(12, 2))
