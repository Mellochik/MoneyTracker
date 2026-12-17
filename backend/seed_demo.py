"""Наполняет дев-стенд случайными демо-транзакциями за период с 01.01.2025 по сегодня.

Запуск из каталога backend:
    .venv\\Scripts\\python.exe seed_demo.py          # только если операций ещё нет
    .venv\\Scripts\\python.exe seed_demo.py --force  # очистить и наполнить заново

Файл только для локальной разработки; в Docker-образ не попадает.
"""

import random
import sys
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import delete, func, select

from app.database import SessionLocal
from app.models import Account, Category, Transaction, TransactionType

START = date(2025, 1, 1)

# (название категории, диапазон сумм, список описаний)
EXPENSE_PLANS: list[tuple[str, tuple[int, int], list[str]]] = [
    (
        "Продукты",
        (700, 3500),
        ["Продукты в супермаркете", "Ужин в кафе", "Доставка продуктов", "Рынок", "Магнит", "Пятёрочка"],
    ),
    (
        "Транспорт",
        (150, 1500),
        ["Проезд", "Такси", "Заправка", "Парковка", "Метро"],
    ),
    (
        "Жильё и ЖКХ",
        (4000, 8500),
        ["Квартплата", "ЖКХ", "Интернет", "Мобильная связь"],
    ),
    (
        "Развлечения",
        (500, 5000),
        ["Кино", "Подписки", "Игры", "Бар", "Концерт", "Bowling"],
    ),
    (
        "Здоровье",
        (500, 6000),
        ["Аптека", "Врач", "Анализы", "Стоматолог", "Витамины"],
    ),
    (
        "Одежда",
        (1500, 9000),
        ["Одежда", "Обувь", "Маркетплейс", "Футболки"],
    ),
    (
        "Прочие расходы",
        (300, 3000),
        ["Подарок", "Мелочи", "Хозтовары", "Канцелярия", "Мастерская"],
    ),
]

INCOME_PLANS: list[tuple[str, tuple[int, int], list[str]]] = [
    ("Зарплата", (95_000, 140_000), ["Аванс", "Зарплата за месяц", "Премия"]),
    ("Подработка", (5_000, 45_000), ["Фриланс-проект", "Разовая работа", "Консультация"]),
    ("Прочие доходы", (1_000, 15_000), ["Кэшбэк", "Проценты по вкладу", "Продажа на Авито", "Возврат долга"]),
]

ACCOUNT_NAMES = ["Наличные", "Банковская карта"]


def _days_in_month(year: int, month: int) -> int:
    if month == 12:
        return 31
    return (date(year, month + 1, 1) - date(year, month, 1)).days


def _months_span() -> list[tuple[int, int]]:
    result = []
    year, month = START.year, START.month
    today = date.today()
    while (year, month) <= (today.year, today.month):
        result.append((year, month))
        month += 1
        if month == 13:
            month, year = 1, year + 1
    return result


def _random_day(lo: int, hi: int, year: int, month: int) -> date:
    day = random.randint(lo, min(hi, _days_in_month(year, month)))
    today = date.today()
    candidate = date(year, month, day)
    return min(candidate, today)


@dataclass
class DemoTransaction:
    """Черновик операции: имя категории/счёта превратится в id при записи."""

    type: TransactionType
    amount: Decimal
    date: date
    description: str
    category_name: str
    account_name: str


def build_transactions() -> list[DemoTransaction]:
    """Случайные операции: зарплата, подработка, расходы по категориям."""
    today = date.today()
    months = _months_span()
    result: list[DemoTransaction] = []

    def pick_account() -> str:
        # Карта — основной способ оплаты, наличка эпизодически
        return random.choice(ACCOUNT_NAMES) if random.random() < 0.75 else ACCOUNT_NAMES[0]

    # Доходы
    for year, month in months:
        for _ in range(1):  # зарплата — раз в месяц
            plan = INCOME_PLANS[0]
            result.append(
                DemoTransaction(
                    type=TransactionType.income,
                    amount=Decimal(random.randint(*plan[1])),
                    date=_random_day(8, 12, year, month),
                    description=random.choice(plan[2]),
                    category_name=plan[0],
                    account_name=pick_account(),
                )
            )
        for _ in range(random.randint(0, 2)):  # подработка
            plan = INCOME_PLANS[1]
            result.append(
                DemoTransaction(
                    type=TransactionType.income,
                    amount=Decimal(random.randint(*plan[1])),
                    date=_random_day(1, _days_in_month(year, month), year, month),
                    description=random.choice(plan[2]),
                    category_name=plan[0],
                    account_name=pick_account(),
                )
            )
        if random.random() < 0.6:  # прочие доходы
            plan = INCOME_PLANS[2]
            result.append(
                DemoTransaction(
                    type=TransactionType.income,
                    amount=Decimal(random.randint(*plan[1])),
                    date=_random_day(1, _days_in_month(year, month), year, month),
                    description=random.choice(plan[2]),
                    category_name=plan[0],
                    account_name=pick_account(),
                )
            )

    # Расходы
    for name, (lo, hi), descriptions in EXPENSE_PLANS:
        count_range = {
            "Продукты": (8, 13),
            "Транспорт": (6, 10),
            "Жильё и ЖКХ": (1, 2),
            "Развлечения": (2, 5),
            "Здоровье": (0, 2),
            "Одежда": (0, 2),
            "Прочие расходы": (1, 4),
        }[name]
        day_range = (5, 15) if name == "Жильё и ЖКХ" else (1, 28)
        for year, month in months:
            for _ in range(random.randint(*count_range)):
                result.append(
                    DemoTransaction(
                        type=TransactionType.expense,
                        amount=Decimal(random.randint(lo, hi)),
                        date=_random_day(*day_range, year, month),
                        description=random.choice(descriptions),
                        category_name=name,
                        account_name=pick_account(),
                    )
                )

    # Отсеиваем будущие даты (текущий месяц ещё не закончился)
    return [t for t in result if t.date <= today]


def main() -> None:
    force = "--force" in sys.argv
    with SessionLocal() as db:
        existing = db.scalar(select(func.count()).select_from(Transaction)) or 0
        if existing > 0 and not force:
            print(f"В базе уже есть операции ({existing}). Use --force to reseed.")
            return
        if force and existing > 0:
            db.execute(delete(Transaction))
            db.commit()
            print(f"Существующие операции удалены ({existing}).")

        categories = {c.name: c.id for c in db.scalars(select(Category))}
        accounts = {a.name: a.id for a in db.scalars(select(Account))}
        if not categories or not accounts:
            print("Сначала запусти приложение — оно создаст счета и категории по умолчанию.")
            sys.exit(1)

        transactions = build_transactions()
        for txn in transactions:
            db.add(
                Transaction(
                    type=txn.type,
                    amount=txn.amount,
                    date=txn.date,
                    description=txn.description,
                    category_id=categories[txn.category_name],
                    account_id=accounts[txn.account_name],
                )
            )
        db.commit()
        print(f"Добавлено случайных операций: {len(transactions)} "
              f"(период {START:%d.%m.%Y} — {date.today():%d.%m.%Y}).")


if __name__ == "__main__":
    main()