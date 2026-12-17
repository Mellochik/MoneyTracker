"""CRUD для счетов."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.database import DbDep
from app.models import Account, Transaction
from app.schemas import AccountCreate, AccountRead

router = APIRouter(prefix="/api/accounts", tags=["accounts"])


@router.get("")
def list_accounts(db: DbDep) -> list[AccountRead]:
    accounts = db.scalars(select(Account).order_by(Account.name)).all()
    return [AccountRead.model_validate(account) for account in accounts]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_account(payload: AccountCreate, db: DbDep) -> AccountRead:
    if db.scalar(select(Account).where(Account.name == payload.name)):
        raise HTTPException(status_code=409, detail="Счёт с таким названием уже существует")
    account = Account(name=payload.name, type=payload.type)
    db.add(account)
    db.commit()
    db.refresh(account)
    return AccountRead.model_validate(account)


@router.patch("/{account_id}")
def update_account(account_id: int, payload: AccountCreate, db: DbDep) -> AccountRead:
    account = db.get(Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Счёт не найден")
    if payload.name != account.name and db.scalar(
        select(Account.id).where(Account.name == payload.name).limit(1)
    ):
        raise HTTPException(status_code=409, detail="Счёт с таким названием уже существует")
    account.name = payload.name
    account.type = payload.type
    db.commit()
    return AccountRead.model_validate(account)


@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(account_id: int, db: DbDep) -> None:
    account = db.get(Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Счёт не найден")
    used = db.scalar(select(Transaction.id).where(Transaction.account_id == account_id).limit(1))
    if used is not None:
        raise HTTPException(status_code=409, detail="На счёте есть транзакции — сначала удалите их")
    db.delete(account)
    db.commit()
