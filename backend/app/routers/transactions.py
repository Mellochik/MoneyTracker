"""Транзакции: список с фильтрами, CRUD и экспорт в CSV/Excel."""

import csv
import io
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Response, status
from openpyxl import Workbook
from openpyxl.styles import Font
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.database import ATTACHMENTS_DIR, DbDep
from app.models import Account, Category, Transaction, TransactionType
from app.schemas import TransactionCreate, TransactionRead, TransactionsPage, TransactionUpdate

router = APIRouter(prefix="/api/transactions", tags=["transactions"])

HEADERS = ["Дата", "Тип", "Сумма", "Категория", "Счёт", "Описание"]

_XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _xlsx_response(table: list[list[object]]) -> Response:
    wb = Workbook()
    ws = wb.active
    ws.title = "Транзакции"
    ws.append(HEADERS)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in table:
        ws.append(row)
    for column, width in zip("ABCDEF", (12, 10, 12, 24, 24, 40), strict=True):
        ws.column_dimensions[column].width = width
    for row in ws.iter_rows(min_row=2, min_col=3, max_col=3):
        for cell in row:
            cell.number_format = "#,##0.00"
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    buffer = io.BytesIO()
    wb.save(buffer)
    return Response(
        content=buffer.getvalue(),
        media_type=_XLSX_MEDIA_TYPE,
        headers={"Content-Disposition": 'attachment; filename="transactions.xlsx"'},
    )


def _apply_filters(
    stmt,
    txn_type: TransactionType | None,
    category_id: int | None,
    account_id: int | None,
    date_from: date | None,
    date_to: date | None,
):
    if txn_type is not None:
        stmt = stmt.where(Transaction.type == txn_type)
    if category_id is not None:
        stmt = stmt.where(Transaction.category_id == category_id)
    if account_id is not None:
        stmt = stmt.where(Transaction.account_id == account_id)
    if date_from is not None:
        stmt = stmt.where(Transaction.date >= date_from)
    if date_to is not None:
        stmt = stmt.where(Transaction.date <= date_to)
    return stmt


def _check_refs(db: Session, category_id: int, account_id: int) -> None:
    if db.get(Category, category_id) is None:
        raise HTTPException(status_code=422, detail="Категория не найдена")
    if db.get(Account, account_id) is None:
        raise HTTPException(status_code=422, detail="Счёт не найден")


@router.get("")
def list_transactions(
    db: DbDep,
    txn_type: TransactionType | None = Query(None, alias="type"),
    category_id: int | None = Query(None, ge=1),
    account_id: int | None = Query(None, ge=1),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
) -> TransactionsPage:
    stmt = _apply_filters(
        select(Transaction), txn_type, category_id, account_id, date_from, date_to
    )
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(
        stmt.options(selectinload(Transaction.attachments))
        .order_by(Transaction.date.desc(), Transaction.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return TransactionsPage(
        items=[TransactionRead.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/export")
def export_transactions(
    db: DbDep,
    txn_type: TransactionType | None = Query(None, alias="type"),
    category_id: int | None = Query(None, ge=1),
    account_id: int | None = Query(None, ge=1),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    export_format: Literal["csv", "xlsx"] = Query("csv", alias="format"),
) -> Response:
    stmt = _apply_filters(
        select(Transaction, Category.name, Account.name)
        .join(Category, Transaction.category_id == Category.id)
        .join(Account, Transaction.account_id == Account.id),
        txn_type,
        category_id,
        account_id,
        date_from,
        date_to,
    ).order_by(Transaction.date.desc(), Transaction.id.desc())
    rows = db.execute(stmt).all()

    table = [
        [
            txn.date.isoformat(),
            "Доход" if txn.type is TransactionType.income else "Расход",
            float(txn.amount),
            category_name,
            account_name,
            txn.description or "",
        ]
        for txn, category_name, account_name in rows
    ]

    if export_format == "xlsx":
        return _xlsx_response(table)

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(HEADERS)
    for row in table:
        writer.writerow([row[0], row[1], f"{row[2]:.2f}", *row[3:]])
    # BOM, чтобы Excel корректно открывал кириллицу
    return Response(
        content="\ufeff" + buffer.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="transactions.csv"'},
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def create_transaction(payload: TransactionCreate, db: DbDep) -> TransactionRead:
    _check_refs(db, payload.category_id, payload.account_id)
    txn = Transaction(
        type=payload.type,
        amount=Decimal(str(payload.amount)).quantize(Decimal("0.01")),
        date=payload.date,
        description=payload.description,
        category_id=payload.category_id,
        account_id=payload.account_id,
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return TransactionRead.model_validate(txn)


@router.patch("/{transaction_id}")
def update_transaction(
    transaction_id: int, payload: TransactionUpdate, db: DbDep
) -> TransactionRead:
    txn = db.get(Transaction, transaction_id)
    if txn is None:
        raise HTTPException(status_code=404, detail="Транзакция не найдена")
    _check_refs(db, payload.category_id, payload.account_id)
    txn.type = payload.type
    txn.amount = Decimal(str(payload.amount)).quantize(Decimal("0.01"))
    txn.date = payload.date
    txn.description = payload.description
    txn.category_id = payload.category_id
    txn.account_id = payload.account_id
    db.commit()
    return TransactionRead.model_validate(txn)


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(transaction_id: int, db: DbDep) -> None:
    txn = db.get(Transaction, transaction_id)
    if txn is None:
        raise HTTPException(status_code=404, detail="Транзакция не найдена")
    # Стираем вложения: сначала собираем пути файлов (ORM-каскад удалит
    # строки attachments), потом саму транзакцию, затем файлы с диска
    paths = [ATTACHMENTS_DIR / a.stored_name for a in txn.attachments]
    db.delete(txn)
    db.commit()
    for p in paths:
        p.unlink(missing_ok=True)
