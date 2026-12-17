"""Общие сервисы: наполнение базы по умолчанию и генерация повторных транзакций."""

import calendar
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Account,
    AccountType,
    Category,
    Frequency,
    RecurringRule,
    Transaction,
    TransactionType,
)

DEFAULT_ACCOUNTS: list[tuple[str, AccountType]] = [
    ("Наличные", AccountType.cash),
    ("Банковская карта", AccountType.card),
]

DEFAULT_CATEGORIES: list[tuple[str, TransactionType]] = [
    ("Зарплата", TransactionType.income),
    ("Подработка", TransactionType.income),
    ("Прочие доходы", TransactionType.income),
    ("Продукты", TransactionType.expense),
    ("Транспорт", TransactionType.expense),
    ("Жильё и ЖКХ", TransactionType.expense),
    ("Развлечения", TransactionType.expense),
    ("Здоровье", TransactionType.expense),
    ("Одежда", TransactionType.expense),
    ("Прочие расходы", TransactionType.expense),
]


def seed_defaults(db: Session) -> None:
    """Создаёт счета и категории, если база ещё пустая."""
    if db.scalar(select(func.count()).select_from(Account)) == 0:
        for name, account_type in DEFAULT_ACCOUNTS:
            db.add(Account(name=name, type=account_type))
    if db.scalar(select(func.count()).select_from(Category)) == 0:
        for name, category_type in DEFAULT_CATEGORIES:
            db.add(Category(name=name, type=category_type))
    db.commit()


def _add_months(value: date, months: int) -> date:
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _next_occurrence(value: date, frequency: Frequency) -> date:
    if frequency is Frequency.weekly:
        return value + timedelta(days=7)
    if frequency is Frequency.monthly:
        return _add_months(value, 1)
    return _add_months(value, 12)


def materialize_recurring(db: Session, today: date | None = None) -> int:
    """Создаёт транзакции для всех наступивших дат правил повторения.

    Возвращает количество созданных транзакций.
    """
    today = today or date.today()
    created = 0
    for rule in db.scalars(select(RecurringRule)):
        current = rule.last_generated
        if current is None:
            if rule.start_date > today:
                continue
            current = rule.start_date
        else:
            current = _next_occurrence(current, rule.frequency)
        while current <= today and (rule.end_date is None or current <= rule.end_date):
            db.add(
                Transaction(
                    type=rule.type,
                    amount=rule.amount,
                    date=current,
                    category_id=rule.category_id,
                    account_id=rule.account_id,
                    recurring_rule_id=rule.id,
                )
            )
            rule.last_generated = current
            created += 1
            current = _next_occurrence(current, rule.frequency)
    db.commit()
    return created
