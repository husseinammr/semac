from contextlib import asynccontextmanager
import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from .db import init_db, SessionLocal
from . import models  # noqa
from .seed import seed
from .routers import auth, patients, emergency, admin, audit


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with SessionLocal() as db:
        seed(db)
    yield


app = FastAPI(title="SEMAC API (educational demo, fake data)", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["*"], allow_headers=["*"])
@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"  # medical data must not be cached
    return response


for r in (auth, patients, emergency, admin, audit):
    app.include_router(r.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


# ---- serve the built React app (single-service deployment)
DIST = os.environ.get("SEMAC_DIST", os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "frontend", "dist"))


@app.get("/{path:path}", include_in_schema=False)
def spa(path: str):
    if path.startswith("api/") or not os.path.isdir(DIST):
        raise HTTPException(404, "Not found")
    full = os.path.realpath(os.path.join(DIST, path))
    if path and full.startswith(os.path.realpath(DIST) + os.sep) and os.path.isfile(full):
        return FileResponse(full)
    return FileResponse(os.path.join(DIST, "index.html"))
