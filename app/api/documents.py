import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import Enqueue, get_enqueuer, get_storage
from app.core.config import get_settings
from app.db.session import get_db
from app.models import DocumentStatus
from app.schemas.document import DocumentOut
from app.services import documents as svc
from app.services.storage import LocalStorage

router = APIRouter(prefix="/documents", tags=["documents"])

Db = Annotated[Session, Depends(get_db)]


@router.post("", response_model=DocumentOut, status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    file: UploadFile,
    response: Response,
    db: Db,
    storage: Annotated[LocalStorage, Depends(get_storage)],
    enqueue: Annotated[Enqueue, Depends(get_enqueuer)],
):
    settings = get_settings()
    content_type = (file.content_type or "").split(";")[0].strip()
    if content_type not in settings.allowed_content_types:
        allowed = ", ".join(settings.allowed_content_types)
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            f"Unsupported file type '{content_type}'. Allowed: {allowed}",
        )

    data = await file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(413, "File too large")
    if not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Empty file")

    doc, created = svc.create_document(db, storage, file.filename or "upload", content_type, data)
    if created:
        enqueue(doc.id)
    else:
        response.status_code = status.HTTP_200_OK  # duplicate upload: return existing document
    db.refresh(doc)
    return doc


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: uuid.UUID, db: Db):
    doc = svc.get_document(db, document_id)
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    return doc


@router.post("/{document_id}/reprocess", response_model=DocumentOut, status_code=202)
def reprocess_document(
    document_id: uuid.UUID, db: Db, enqueue: Annotated[Enqueue, Depends(get_enqueuer)]
):
    doc = svc.get_document(db, document_id)
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    if doc.status == DocumentStatus.PROCESSING:
        raise HTTPException(status.HTTP_409_CONFLICT, "Document is already being processed")
    svc.reset_for_reprocessing(db, doc)
    enqueue(doc.id)
    db.refresh(doc)
    return doc
