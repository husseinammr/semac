import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

DATABASE_URL = os.environ.get("DATABASE_URL", "")
if DATABASE_URL:  # e.g. Neon Postgres on Vercel
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg2://", 1)
    elif DATABASE_URL.startswith("postgresql://"):
        DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)
    engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=2, max_overflow=2)
else:
    DB_PATH = os.environ.get("SEMAC_DB", os.path.join(os.path.dirname(os.path.dirname(__file__)), "semac.db"))
    engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def init_db():
    """Create tables. If an older schema (without users.department) exists, rebuild it: demo data only."""
    from sqlalchemy import inspect
    from . import models  # noqa: F401
    insp = inspect(engine)
    if insp.has_table("users") and "department" not in [c["name"] for c in insp.get_columns("users")]:
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
