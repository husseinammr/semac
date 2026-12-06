"""Vercel entry point: exposes the FastAPI app and initialises the DB lazily."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.db import Base, engine, SessionLocal  # noqa: E402
from app import models  # noqa: E402,F401
from app.seed import seed  # noqa: E402
from app.main import app  # noqa: E402,F401

try:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
except Exception as e:  # a concurrent cold start may have seeded already
    print("init warning:", e)
