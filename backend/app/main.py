"""Точка входа MoneyTracker."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.database import SessionLocal, engine
from app.models import Base
from app.routers import accounts, attachments, categories, recurring, summary, transactions
from app.services import materialize_recurring, seed_defaults

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_defaults(db)
        materialize_recurring(db)
    yield


app = FastAPI(
    title="MoneyTracker",
    description="Учёт доходов и расходов",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["service"])
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(accounts.router)
app.include_router(categories.router)
app.include_router(transactions.router)
app.include_router(attachments.router)
app.include_router(recurring.router)
app.include_router(summary.router)

# В проде отдаём собранный фронтенд; API-маршруты имеют приоритет
if FRONTEND_DIST.exists():
    if hasattr(app, "frontend"):
        app.frontend("/", directory=str(FRONTEND_DIST))
    else:
        app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")
