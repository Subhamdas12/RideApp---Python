"""Application settings, read from environment variables and the project's .env file."""

from functools import cached_property
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Connection options PostgreSQL's client library (libpq) understands
_LIBPQ_OPTIONS = {
    "sslmode", "sslrootcert", "sslcert", "sslkey", "sslpassword", "connect_timeout",
    "application_name", "options", "target_session_attrs", "gssencmode", "channel_binding",
}


def _libpq_options(query: dict[str, str]) -> dict[str, str]:
    """Keep the URL options libpq understands (sslmode, connect_timeout, ...); drop the rest."""
    return {key: value for key, value in query.items() if key in _LIBPQ_OPTIONS}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    # PostgreSQL connection URL, e.g. postgresql://localhost:5432/rideApp
    db_url: str
    db_username: str | None = None
    db_password: str | None = None

    # HMAC key for signing JWTs; at least 32 bytes (HS256 needs a 256-bit key).
    jwt_secret: str

    # Test-only wallet top-up (POST /wallet/add_value). Turn off for real deployments.
    wallet_add_value_enabled: bool = True

    # Comma-separated list of frontend origins allowed to call the API with cookies.
    cors_origins: str = "http://localhost:3000,http://192.168.29.164:3000"

    @field_validator("jwt_secret")
    @classmethod
    def _secret_long_enough(cls, value: str) -> str:
        if len(value.encode("utf-8")) < 32:
            raise ValueError("JWT_SECRET must be at least 32 bytes long")
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @cached_property
    def database_url(self) -> URL:
        parts = urlsplit(self.db_url.strip())
        if parts.scheme not in ("postgresql", "postgres", "postgresql+psycopg"):
            raise ValueError(f"DB_URL must be a PostgreSQL URL, got scheme '{parts.scheme}'")

        query = dict(parse_qsl(parts.query))
        # Credentials may also be given as ?user=...&password=... query parameters
        query_user = query.pop("user", None)
        query_password = query.pop("password", None)

        return URL.create(
            "postgresql+psycopg",
            username=self.db_username or (unquote(parts.username) if parts.username else query_user),
            password=self.db_password or (unquote(parts.password) if parts.password else query_password),
            host=parts.hostname or "localhost",
            port=parts.port,
            database=parts.path.lstrip("/") or None,
            query=_libpq_options(query),
        )


settings = Settings()
