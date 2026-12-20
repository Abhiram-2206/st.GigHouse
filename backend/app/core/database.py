
"""SQLAlchemy 2.0 database engine, session factory, and declarative Base."""

from collections.abc import Generator
from datetime import UTC, datetime
from urllib.parse import urlparse
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


def utcnow() -> datetime:
    """Return naive UTC datetime compatible with MySQL DATETIME(3)."""
    return datetime.now(UTC).replace(tzinfo=None)


class Base(DeclarativeBase):
    """Declarative base for all st.GigHouse relational models."""


_engine = None
_SessionLocal = None


def get_engine():
    global _engine
    if _engine is None:
        settings = get_settings()

        database_url = settings.database_url
        hostname = urlparse(database_url).hostname or ""

        connect_args = {"connect_timeout": 10}

        if hostname.endswith("tidbcloud.com"):
            backend_dir = Path(__file__).resolve().parents[2]
            ca_cert = backend_dir / "certs" / "ca.pem"

            if not ca_cert.is_file():
                raise FileNotFoundError(
                    f"TiDB CA certificate not found: {ca_cert}"
                )

            connect_args["ssl"] = {
                "ca": str(ca_cert),
                "check_hostname": True,
            }

        _engine = create_engine(
            database_url,
            connect_args=connect_args,
            pool_size=10,
            max_overflow=10,
            pool_pre_ping=True,
            pool_recycle=1800,
            future=True,
        )

    return _engine


def get_session_factory():
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=get_engine(),
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
        )
    return _SessionLocal


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency providing a transactional DB session per request."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
