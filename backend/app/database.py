"""Движок, сессии и зависимость FastAPI для базы SQLite."""

import os
from collections.abc import Generator
from pathlib import Path
from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
# Пути можно переопределить переменными окружения — так Docker
# выносит данные (БД и фото) на отдельный том.
DB_PATH = Path(os.environ.get("MONEY_DB_PATH", BACKEND_DIR / "money.db"))
ATTACHMENTS_DIR = Path(
    os.environ.get("MONEY_ATTACHMENTS_DIR", BACKEND_DIR / "attachments")
)  # фото операций (имена — uuid)
ATTACHMENTS_DIR.mkdir(parents=True, exist_ok=True)

engine = create_engine(f"sqlite:///{DB_PATH}")


@event.listens_for(engine, "connect")
def _configure_sqlite(dbapi_connection, _record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DbDep = Annotated[Session, Depends(get_db)]
