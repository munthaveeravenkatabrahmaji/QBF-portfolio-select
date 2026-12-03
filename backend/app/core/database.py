"""
QBF Intelligence Platform - Database Session
"""
import logging
import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings

logger = logging.getLogger(__name__)

Base = declarative_base()


def _resolve_db_url(url: str) -> str:
    """Resolve database URL to ensure compatible driver on Windows."""
    # Use pg8000 driver when postgresql:// is provided without explicit driver,
    # as psycopg2 C-extension DLL may be blocked by Windows Application Control policies.
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+pg8000://", 1)
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+pg8000://", 1)
    return url


def _create_db_engine():
    target_url = _resolve_db_url(settings.DATABASE_URL)

    if target_url.startswith("sqlite"):
        return create_engine(
            target_url,
            connect_args={"check_same_thread": False},
            pool_pre_ping=True,
        )

    try:
        eng = create_engine(
            target_url,
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20,
        )
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Database connected successfully.")
        return eng
    except Exception as exc:
        fallback_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "qbf_platform.db"))
        fallback_url = f"sqlite:///{fallback_path}"
        print(f"\n[WARNING] Primary database connection failed: {exc}")
        print(f"[INFO] Using local SQLite database at: {fallback_path}")
        print("[INFO] To use PostgreSQL, update credentials in backend/.env\n")
        return create_engine(
            fallback_url,
            connect_args={"check_same_thread": False},
            pool_pre_ping=True,
        )


engine = _create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """Dependency: yields a DB session and closes it after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

