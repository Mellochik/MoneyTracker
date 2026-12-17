"""Правила повторных платежей."""

from decimal import Decimal

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.database import DbDep
from app.models import Account, Category, RecurringRule
from app.schemas import RecurringCreate, RecurringRead
from app.services import materialize_recurring

router = APIRouter(prefix="/api/recurring", tags=["recurring"])


@router.get("")
def list_rules(db: DbDep) -> list[RecurringRead]:
    rules = db.scalars(select(RecurringRule).order_by(RecurringRule.id.desc())).all()
    return [RecurringRead.model_validate(rule) for rule in rules]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_rule(payload: RecurringCreate, db: DbDep) -> RecurringRead:
    if db.get(Category, payload.category_id) is None:
        raise HTTPException(status_code=422, detail="Категория не найдена")
    if db.get(Account, payload.account_id) is None:
        raise HTTPException(status_code=422, detail="Счёт не найден")
    rule = RecurringRule(
        type=payload.type,
        amount=Decimal(str(payload.amount)).quantize(Decimal("0.01")),
        frequency=payload.frequency,
        start_date=payload.start_date,
        end_date=payload.end_date,
        category_id=payload.category_id,
        account_id=payload.account_id,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    materialize_recurring(db)
    return RecurringRead.model_validate(rule)


@router.patch("/{rule_id}")
def update_rule(rule_id: int, payload: RecurringCreate, db: DbDep) -> RecurringRead:
    rule = db.get(RecurringRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Правило не найдено")
    if db.get(Category, payload.category_id) is None:
        raise HTTPException(status_code=422, detail="Категория не найдена")
    if db.get(Account, payload.account_id) is None:
        raise HTTPException(status_code=422, detail="Счёт не найден")
    rule.type = payload.type
    rule.amount = Decimal(str(payload.amount)).quantize(Decimal("0.01"))
    rule.frequency = payload.frequency
    rule.start_date = payload.start_date
    rule.end_date = payload.end_date
    rule.category_id = payload.category_id
    rule.account_id = payload.account_id
    db.commit()
    materialize_recurring(db)
    return RecurringRead.model_validate(rule)


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rule(rule_id: int, db: DbDep) -> None:
    rule = db.get(RecurringRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Правило не найдена")
    db.delete(rule)
    db.commit()
