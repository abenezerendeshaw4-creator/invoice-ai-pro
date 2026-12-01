import logging
import uuid

from app.core.config import get_settings
from app.db.session import session_factory
from app.extraction.pipeline import build_extractor
from app.models import Document
from app.services.processing import mark_failed, process_document
from app.worker.celery_app import celery_app

log = logging.getLogger(__name__)

MAX_RETRIES = 3


@celery_app.task(bind=True, name="documents.process", max_retries=MAX_RETRIES)
def process_document_task(self, document_id: str) -> str:
    extractor = build_extractor(get_settings())
    with session_factory()() as db:
        try:
            doc = process_document(db, uuid.UUID(document_id), extractor)
            return doc.status.value
        except LookupError:
            log.error("Document %s vanished before processing", document_id)
            return "MISSING"
        except Exception as exc:
            db.rollback()
            if self.request.retries >= MAX_RETRIES:
                doc = db.get(Document, uuid.UUID(document_id))
                if doc is not None:
                    mark_failed(db, doc, f"Gave up after {MAX_RETRIES} retries: {exc}")
                raise
            raise self.retry(exc=exc, countdown=2**self.request.retries) from exc


def enqueue_processing(document_id: uuid.UUID) -> None:
    process_document_task.delay(str(document_id))
