"""Pydantic-схемы запросов и ответов."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models import AccountType, Frequency, TransactionType


class AccountCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    type: AccountType = AccountType.cash


class AccountRead(AccountCreate):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    type: TransactionType


class CategoryRead(CategoryCreate):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TransactionCreate(BaseModel):
    type: TransactionType
    amount: float = Field(gt=0, le=99_999_999.99)
    date: date
    description: str | None = Field(default=None, max_length=255)
    category_id: int = Field(ge=1)
    account_id: int = Field(ge=1)


class TransactionUpdate(TransactionCreate):
    pass


class AttachmentRead(BaseModel):
    """Метаданные фото операции (сам файл отдаётся отдельно)."""

    id: int
    transaction_id: int
    filename: str  # исходное имя файла
    content_type: str  # image/jpeg | image/png | image/webp
    size: int  # байтов

    model_config = ConfigDict(from_attributes=True)


class TransactionRead(BaseModel):
    id: int
    type: TransactionType
    amount: float
    date: date
    description: str | None
    category_id: int
    account_id: int
    recurring_rule_id: int | None
    attachments: list[AttachmentRead] = []

    model_config = ConfigDict(from_attributes=True)


class TransactionsPage(BaseModel):
    items: list[TransactionRead]
    total: int
    page: int
    page_size: int


class RecurringCreate(BaseModel):
    type: TransactionType
    amount: float = Field(gt=0, le=99_999_999.99)
    frequency: Frequency
    start_date: date
    end_date: date | None = None
    category_id: int = Field(ge=1)
    account_id: int = Field(ge=1)

    @model_validator(mode="after")
    def check_dates(self) -> "RecurringCreate":
        if self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("Дата окончания должна быть не раньше даты начала")
        return self


class RecurringRead(RecurringCreate):
    id: int
    last_generated: date | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CategorySum(BaseModel):
    category_id: int
    name: str
    type: TransactionType
    total: float


class MonthPoint(BaseModel):
    month: str
    income: float
    expense: float


class Summary(BaseModel):
    month: str
    month_income: float
    month_expense: float
    month_balance: float
    prev_income: float
    prev_expense: float
    prev_balance: float
    by_category: list[CategorySum]
    monthly: list[MonthPoint]
