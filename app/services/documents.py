import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Document, DocumentStatus
from app.services.storage import LocalStorage


def find_by_hash(db: Session, sha256: str) -> Document | None:
    return db.scalar(select(Document).where(Document.sha256 == sha256))


def create_document(
    db: Session, storage: LocalStorage, filename: str, content_type: str, data: bytes
) -> tuple[Document, bool]:
    """Stores the upload. Returns (document, created). Identical files are de-duplicated."""
    sha256, path = storage.save(data, content_type)
    existing = find_by_hash(db, sha256)
    if existing:
        return existing, False

    doc = Document(
        filename=filename,
        content_type=content_type,
        size_bytes=len(data),
        sha256=sha256,
        storage_path=str(path),
    )
    db.add(doc)
    try:
        db.commit()
    except IntegrityError:
        # A concurrent upload of the same bytes won the race.
        db.rollback()
        winner = find_by_hash(db, sha256)
        if winner is None:
            raise
        return winner, False
    return doc, True


def reset_for_reprocessing(db: Session, doc: Document) -> Document:
    doc.status = DocumentStatus.UPLOADED
    doc.error = None
    db.commit()
    return doc


def get_document(db: Session, document_id: uuid.UUID) -> Document | None:
    return db.get(Document, document_id)


def document_path(doc: Document) -> Path:
    return Path(doc.storage_path)
