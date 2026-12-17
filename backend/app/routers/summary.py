"""Сводка: итоги за месяц, разбивка по категориям и помесячный ряд."""

import calendar
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.database import DbDep
from app.models import Category, Transaction, TransactionType
from app.schemas import CategorySum, MonthPoint, Summary

router = APIRouter(prefix="/api/summary", tags=["summary"])

MONTHS_IN_CHART = 12


def _add_months(value: date, months: int) -> date:
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _month_bounds(target: date) -> tuple[date, date]:
    start = date(target.year, target.month, 1)
    end = start.replace(day=calendar.monthrange(target.year, target.month)[1])
    return start, end


def _month_key(value: date) -> str:
    return f"{value.year:04d}-{value.month:02d}"


@router.get("")
def get_summary(
    db: DbDep,
    month: str | None = Query(None, pattern=r"^\d{4}-\d{2}$", description="Формат ГГГГ-ММ"),
) -> Summary:
    today = date.today()
    if month:
        year, number = (int(part) for part in month.split("-"))
        target = date(year, number, 1)
    else:
        target = date(today.year, today.month, 1)

    month_start, month_end = _month_bounds(target)

    month_income = db.scalar(
        select(func.sum(Transaction.amount)).where(
            Transaction.type == TransactionType.income,
            Transaction.date >= month_start,
            Transaction.date <= month_end,
        )
    ) or Decimal("0")
    month_expense = db.scalar(
        select(func.sum(Transaction.amount)).where(
            Transaction.type == TransactionType.expense,
            Transaction.date >= month_start,
            Transaction.date <= month_end,
        )
    ) or Decimal("0")

    category_rows = db.execute(
        select(Category.id, Category.name, Category.type, func.sum(Transaction.amount))
        .join(Transaction, Transaction.category_id == Category.id)
        .where(Transaction.date >= month_start, Transaction.date <= month_end)
        .group_by(Category.id, Category.name, Category.type)
        .order_by(func.sum(Transaction.amount).desc())
    ).all()
    by_category = [
        CategorySum(category_id=row[0], name=row[1], type=row[2], total=float(row[3]))
        for row in category_rows
    ]

    # Предыдущий месяц (для сравнения на карточках); данные уже будут в ряду
    prev_target = _add_months(target, -1)
    prev_start, prev_end = _month_bounds(prev_target)
    prev_income = db.scalar(
        select(func.sum(Transaction.amount)).where(
            Transaction.type == TransactionType.income,
            Transaction.date >= prev_start,
            Transaction.date <= prev_end,
        )
    ) or Decimal("0")
    prev_expense = db.scalar(
        select(func.sum(Transaction.amount)).where(
            Transaction.type == TransactionType.expense,
            Transaction.date >= prev_start,
            Transaction.date <= prev_end,
        )
    ) or Decimal("0")

    # Помесячный ряд за последние 12 месяцев, заканчивая целевым
    first_month = _add_months(target.replace(day=1), -(MONTHS_IN_CHART - 1))
    series: dict[str, dict[str, float]] = {}
    rows = db.execute(
        select(
            func.strftime("%Y-%m", Transaction.date),
            Transaction.type,
            func.sum(Transaction.amount),
        )
        .where(Transaction.date >= first_month)
        .group_by(func.strftime("%Y-%m", Transaction.date), Transaction.type)
    ).all()
    for month_code, txn_type, total in rows:
        bucket = series.setdefault(month_code, {"income": 0.0, "expense": 0.0})
        bucket["income" if txn_type is TransactionType.income else "expense"] += float(total)

    months: list[MonthPoint] = []
    cursor = first_month
    for _ in range(MONTHS_IN_CHART):
        bucket = series.get(_month_key(cursor), {"income": 0.0, "expense": 0.0})
        months.append(
            MonthPoint(month=_month_key(cursor), income=bucket["income"], expense=bucket["expense"])
        )
        cursor = _add_months(cursor, 1)

    return Summary(
        month=_month_key(target),
        month_income=float(month_income),
        month_expense=float(month_expense),
        month_balance=float(month_income - month_expense),
        prev_income=float(prev_income),
        prev_expense=float(prev_expense),
        prev_balance=float(prev_income - prev_expense),
        by_category=by_category,
        monthly=months,
    )
