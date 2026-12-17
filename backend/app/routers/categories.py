"""CRUD для категорий."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.database import DbDep
from app.models import Category, Transaction
from app.schemas import CategoryCreate, CategoryRead

router = APIRouter(prefix="/api/categories", tags=["categories"])


@router.get("")
def list_categories(db: DbDep) -> list[CategoryRead]:
    categories = db.scalars(select(Category).order_by(Category.type, Category.name)).all()
    return [CategoryRead.model_validate(category) for category in categories]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryCreate, db: DbDep) -> CategoryRead:
    exists = db.scalar(
        select(Category).where(Category.name == payload.name, Category.type == payload.type)
    )
    if exists is not None:
        raise HTTPException(status_code=409, detail="Такая категория уже существует")
    category = Category(name=payload.name, type=payload.type)
    db.add(category)
    db.commit()
    db.refresh(category)
    return CategoryRead.model_validate(category)


@router.patch("/{category_id}")
def update_category(category_id: int, payload: CategoryCreate, db: DbDep) -> CategoryRead:
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Категория не найдена")
    clash = db.scalar(
        select(Category.id)
        .where(
            Category.name == payload.name,
            Category.type == payload.type,
            Category.id != category_id,
        )
        .limit(1)
    )
    if clash is not None:
        raise HTTPException(status_code=409, detail="Такая категория уже существует")
    category.name = payload.name
    category.type = payload.type
    db.commit()
    return CategoryRead.model_validate(category)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(category_id: int, db: DbDep) -> None:
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Категория не найдена")
    used = db.scalar(select(Transaction.id).where(Transaction.category_id == category_id).limit(1))
    if used is not None:
        raise HTTPException(
            status_code=409, detail="В категории есть транзакции — сначала удалите их"
        )
    db.delete(category)
    db.commit()
