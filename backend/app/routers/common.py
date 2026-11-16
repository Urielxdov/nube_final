from typing import Annotated

from fastapi import Query
from sqlalchemy import func, select

PaginaNum = Annotated[int, Query(ge=1, le=10000)]
Limite = Annotated[int, Query(ge=1, le=100)]
FiltroId = Annotated[int | None, Query(ge=1, le=2147483647)]


def page(db, query, number, limit):
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    return db.execute(query.offset((number - 1) * limit).limit(limit)), total


def escaped_search(value):
    return "%" + value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
