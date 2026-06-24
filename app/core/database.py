from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session, scoped_session
from sqlalchemy.ext.declarative import declarative_base
from typing import Generator
from app.core.config import get_settings

settings = get_settings()

# Engine (like connection string)
engine = create_engine(
    settings.DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    echo=settings.DEBUG
)

# Session factory
SessionLocal = scoped_session(
    sessionmaker(autocommit=False, autoflush=False, bind=engine)
)

# Base for all models (like DbContext base)
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """Get database session (scoped per request)."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()