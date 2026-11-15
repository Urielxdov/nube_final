import json
from functools import lru_cache
from pathlib import Path
from typing import Literal
from uuid import uuid4

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    app_env: Literal["local", "test", "lab", "prod"] = "local"
    database_url: SecretStr | None = None
    db_host: str = "localhost"
    db_name: str = "tecno"
    db_credentials: SecretStr | None = None
    db_ssl_root_cert: str = "/app/rds-global-bundle.pem"
    jwt_secret: SecretStr
    token_minutes: int = 30
    instance_id: str = Field(default_factory=lambda: uuid4().hex[:12])
    web_origin: str = "http://localhost:8080"
    s3_bucket: str = "tecno-imagenes-local"
    s3_endpoint: str | None = None
    s3_public_endpoint: str | None = None
    s3_access_key: str | None = None
    s3_secret_key: SecretStr | None = None
    s3_region: str = "us-east-1"
    demo_password: SecretStr | None = None
    demo_product_image: Path | None = None

    @model_validator(mode="after")
    def validate_security(self):
        if len(self.jwt_secret.get_secret_value().encode()) < 32:
            raise ValueError("JWT_SECRET debe tener al menos 32 bytes de entropía adecuada.")
        if not 1 <= self.token_minutes <= 60:
            raise ValueError("TOKEN_MINUTES debe estar entre 1 y 60.")
        if not (self.database_url or self.db_credentials):
            raise ValueError("Configura los datos de conexión a PostgreSQL.")
        if self.app_env in {"lab", "prod"}:
            if self.database_url or not self.db_credentials or not self.web_origin.startswith("https://"):
                raise ValueError("AWS requiere credenciales administradas, DB con TLS y origen HTTPS.")
            if self.s3_endpoint or self.s3_public_endpoint or self.s3_access_key or self.s3_secret_key:
                raise ValueError("AWS requiere el SDK con credenciales de la tarea y endpoints regionales.")
        return self

    def sqlalchemy_url(self) -> URL | str:
        if self.database_url:
            return self.database_url.get_secret_value()
        credentials = json.loads(self.db_credentials.get_secret_value())
        return URL.create(
            "postgresql+psycopg",
            credentials["username"],
            credentials["password"],
            host=self.db_host,
            database=self.db_name,
            query={"sslmode": "verify-full", "sslrootcert": self.db_ssl_root_cert},
        )


@lru_cache
def settings() -> Settings:
    return Settings()
