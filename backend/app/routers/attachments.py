"""Фото операций: загрузка, просмотр, скачивание и удаление вложений."""

import uuid

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select

from app.database import ATTACHMENTS_DIR, DbDep
from app.models import Attachment, Transaction
from app.schemas import AttachmentRead

router = APIRouter(tags=["attachments"])

IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024  # 10 МБ


def _get_transaction_or_404(db: DbDep, transaction_id: int) -> Transaction:
    txn = db.get(Transaction, transaction_id)
    if txn is None:
        raise HTTPException(status_code=404, detail="Операция не найдена")
    return txn


def _get_attachment_or_404(db: DbDep, attachment_id: int) -> Attachment:
    attachment = db.get(Attachment, attachment_id)
    if attachment is None:
        raise HTTPException(status_code=404, detail="Фото не найдено")
    return attachment


@router.get("/api/transactions/{transaction_id}/attachments", response_model=list[AttachmentRead])
def list_attachments(transaction_id: int, db: DbDep) -> list[Attachment]:
    _get_transaction_or_404(db, transaction_id)
    return list(
        db.scalars(
            select(Attachment)
            .where(Attachment.transaction_id == transaction_id)
            .order_by(Attachment.id)
        )
    )


@router.post(
    "/api/transactions/{transaction_id}/attachments",
    response_model=AttachmentRead,
    status_code=status.HTTP_201_CREATED,
)
async def upload_attachment(
    transaction_id: int, db: DbDep, file: UploadFile = File(...)
) -> Attachment:
    _get_transaction_or_404(db, transaction_id)
    ext = IMAGE_TYPES.get(file.content_type or "")
    if ext is None:
        raise HTTPException(
            status_code=400, detail="Можно прикреплять только фото: JPEG, PNG или WebP"
        )
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Файл пустой")
    if len(data) > MAX_ATTACHMENT_BYTES:
        raise HTTPException(status_code=400, detail="Фото больше 10 МБ")
    # На диск — под UUID-именем (безопасно для путей, без коллизий);
    # исходное имя хранится в БД для отображения
    stored_name = f"{uuid.uuid4().hex}{ext}"
    (ATTACHMENTS_DIR / stored_name).write_bytes(data)
    attachment = Attachment(
        transaction_id=transaction_id,
        stored_name=stored_name,
        filename=(file.filename or "photo")[:255],
        content_type=file.content_type or "",
        size=len(data),
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return attachment


@router.get("/api/attachments/{attachment_id}")
def get_attachment(attachment_id: int, db: DbDep) -> FileResponse:
    """Отдаёт файл фото (для превью в интерфейсе)."""
    attachment = _get_attachment_or_404(db, attachment_id)
    path = ATTACHMENTS_DIR / attachment.stored_name
    if not path.exists():
        raise HTTPException(status_code=404, detail="Файл фото отсутствует на диске")
    return FileResponse(path, media_type=attachment.content_type)


@router.delete("/api/attachments/{attachment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_attachment(attachment_id: int, db: DbDep) -> None:
    attachment = _get_attachment_or_404(db, attachment_id)
    stored_name = attachment.stored_name
    db.delete(attachment)
    db.commit()
    (ATTACHMENTS_DIR / stored_name).unlink(missing_ok=True)