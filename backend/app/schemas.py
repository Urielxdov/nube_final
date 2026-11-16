from datetime import datetime
from decimal import Decimal
from typing import Annotated, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

Rol = Literal["cliente", "vendedor", "almacenista", "admin", "gerencia"]
Nombre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
Id = Annotated[int, Field(strict=True, gt=0, le=2147483647)]
Dinero = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
T = TypeVar("T")


class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Salida(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Pagina(BaseModel, Generic[T]):
    items: list[T]
    total: int
    pagina: int
    limite: int


class Registro(Entrada):
    nombre: Nombre
    correo: EmailStr
    contrasena: str = Field(min_length=12, max_length=72)

    @field_validator("contrasena")
    @classmethod
    def politica(cls, value: str) -> str:
        if (
            len(value.encode()) > 72
            or not any(c.isupper() for c in value)
            or not any(c.isdigit() for c in value)
            or not any(not c.isalnum() and not c.isspace() for c in value)
        ):
            raise ValueError(
                "Usa 12 caracteres o más, una mayúscula, un número y un símbolo. Máximo 72 bytes."
            )
        return value


class Login(Entrada):
    correo: EmailStr
    contrasena: str = Field(max_length=4096)


class UsuarioOut(Salida):
    id: int
    nombre: str
    correo: str
    rol: Rol
    sucursal_id: int | None


class UsuarioCambio(Entrada):
    rol: Rol
    sucursal_id: Id | None = None


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class ProductoIn(Entrada):
    sku: Annotated[
        str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z0-9_-]{2,40}$")
    ]
    nombre: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=150)]
    descripcion: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=4000)]
    precio: Dinero
    categoria: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]


class ProductoOut(Salida):
    id: int
    sku: str
    nombre: str
    descripcion: str
    precio: Decimal
    categoria: str
    activo: bool
    imagen_url: str | None


class SucursalOut(Salida):
    id: int
    nombre: str
    ciudad: str


class InventarioOut(Salida):
    producto_id: int
    producto: str
    sucursal_id: int
    sucursal: str
    existencia: int
    actualizado_en: datetime


class Ajuste(Entrada):
    cantidad: int = Field(strict=True, ge=-1000000, le=1000000)

    @field_validator("cantidad")
    @classmethod
    def no_cero(cls, value: int) -> int:
        if value == 0:
            raise ValueError("El ajuste debe cambiar la existencia.")
        return value


class LineaIn(Entrada):
    producto_id: Id
    cantidad: int = Field(strict=True, gt=0, le=10000)


class PedidoIn(Entrada):
    sucursal_id: Id
    items: list[LineaIn] = Field(min_length=1, max_length=100)


class LineaOut(Salida):
    producto_id: int
    cantidad: int
    precio_unitario: Decimal


class PedidoOut(Salida):
    id: int
    usuario_id: int
    sucursal_id: int
    total: Decimal
    estado: str
    creado_en: datetime
    detalle: list[LineaOut]


class ImagenIn(Entrada):
    tipo: Literal["image/jpeg", "image/png", "image/webp"]


class CargaOut(BaseModel):
    url: str
    campos: dict[str, str]
    confirmacion: str
    max_bytes: int


class ImagenConfirmacion(Entrada):
    confirmacion: str = Field(min_length=1, max_length=4096)


class VentaDia(BaseModel):
    fecha: str
    total: Decimal


class VentaSucursal(BaseModel):
    sucursal: str
    total: Decimal


class ProductoVendido(BaseModel):
    producto_id: int
    producto: str
    unidades: int


class Resumen(BaseModel):
    ventas_diarias: list[VentaDia]
    ventas_sucursal: list[VentaSucursal]
    top_productos: list[ProductoVendido]
    stock_bajo: list[InventarioOut]
    total_stock_bajo: int
