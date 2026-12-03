"""SQLAlchemy engine, session factory and the request-scoped session dependency."""

import logging
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

logger = logging.getLogger(__name__)

engine = create_engine(settings.database_url, pool_pre_ping=True)

# expire_on_commit=False: objects keep their values after commit, so services can
# commit first and then build the response DTOs.
SessionLocal = sessionmaker(bind=engine, autoflush=True, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    """One session per request. Services commit; anything uncommitted is rolled back on close."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_db)]


def init_db() -> None:
    """Make sure PostGIS is available and create any missing tables.

    Only new tables are created: existing tables (and their data) are left as
    they are.
    """
    import app.models  # noqa: F401  (registers the tables on Base.metadata)

    with engine.connect() as conn:
        has_postgis = conn.execute(
            text("SELECT 1 FROM pg_extension WHERE extname = 'postgis'")
        ).first()
    if not has_postgis:
        try:
            with engine.begin() as conn:
                conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        except Exception as exc:
            raise RuntimeError(
                "The PostGIS extension is required. Install PostGIS and run "
                "'CREATE EXTENSION postgis;' in the database."
            ) from exc

    Base.metadata.create_all(engine)
