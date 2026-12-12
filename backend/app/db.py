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


DATA_VERSION = "3"


def init_db():
    """Create tables. If an older schema (missing columns) exists, rebuild it: demo data only."""
    from sqlalchemy import inspect
    from . import models
    insp = inspect(engine)
    if insp.has_table("users"):
        with SessionLocal() as db:
            v = db.get(models.Setting, "data_version") if insp.has_table("settings") else None
        if not v or v.value != DATA_VERSION:  # demo data only: safe to rebuild
            Base.metadata.drop_all(engine)
            insp = inspect(engine)
    for table in Base.metadata.sorted_tables:
        if insp.has_table(table.name) and {c.name for c in table.columns} - {c["name"] for c in insp.get_columns(table.name)}:
            Base.metadata.drop_all(engine)
            break
    Base.metadata.create_all(engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
