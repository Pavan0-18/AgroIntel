"""Database Connection and Session Management for AgroIntel."""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool
from AgroIntel.src import PROJECT_ROOT
from AgroIntel.src.db.models import Base

# Default to persistent local SQLite database if writable, otherwise fall back to in-memory
_DEFAULT_DB_PATH = str((PROJECT_ROOT / "data" / "agrointel.db").resolve()).replace("\\", "/")
_DEFAULT_DB_URL = f"sqlite:///{_DEFAULT_DB_PATH}"
DATABASE_URL = os.getenv("DATABASE_URL", _DEFAULT_DB_URL)


def _create_engine_safe(db_url: str):
    is_sqlite = "sqlite" in db_url
    kwargs = {"connect_args": {"check_same_thread": False}} if is_sqlite else {}
    if db_url == "sqlite:///:memory:":
        kwargs["poolclass"] = StaticPool
    eng = create_engine(db_url, echo=False, **kwargs)
    if is_sqlite and db_url != "sqlite:///:memory:":
        try:
            with eng.connect() as conn:
                conn.exec_driver_sql("SELECT 1")
        except Exception:
            eng = create_engine(
                "sqlite:///:memory:",
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
                echo=False,
            )
    return eng


engine = _create_engine_safe(DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Initializes all database tables."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """FastAPI dependency for database session injection."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
