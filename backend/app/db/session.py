from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.settings import get_settings
from app.db.models import Base

settings = get_settings()

engine = create_engine(settings.resolved_database_url, pool_pre_ping=True) if settings.resolved_database_url else None
SessionLocal = (
    sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    if engine
    else None
)


def is_db_configured() -> bool:
    return engine is not None and SessionLocal is not None


def init_db() -> None:
    if not is_db_configured():
        return

    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(bind=engine)


@contextmanager
def db_session() -> Generator[Session, None, None]:
    if not SessionLocal:
        raise RuntimeError("Database is not configured. Set DATABASE_URL or DB_* variables.")

    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
