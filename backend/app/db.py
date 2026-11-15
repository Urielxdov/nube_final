from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from .config import settings


@lru_cache
def engine():
    return create_engine(
        settings().sqlalchemy_url(),
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        connect_args={"connect_timeout": 4, "options": "-c timezone=UTC -c statement_timeout=15000"},
    )


def database():
    with Session(engine(), expire_on_commit=False) as session:
        yield session
