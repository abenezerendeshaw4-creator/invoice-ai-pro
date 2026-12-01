import uuid

from sqlalchemy.orm import Session

from app.extraction.pipeline import ExtractionResult, run_extraction
from app.extraction.text import extract_text
from app.extraction.types import ExtractionError, Extractor
from app.models import Document, DocumentStatus, Invoice, LineItem
from app.services.documents import document_path


def process_document(db: Session, document_id: uuid.UUID, extractor: Extractor) -> Document:
    """
    Extracts and stores invoice data for one document. Safe to call more than once:
    an already-extracted document is returned unchanged.

    Bad input (ExtractionError) marks the document FAILED. Any other exception is
    left to propagate so the Celery task can retry it.
    """
    doc = db.get(Document, document_id)
    if doc is None:
        raise LookupError(f"Document {document_id} not found")
    if doc.status == DocumentStatus.EXTRACTED:
        return doc

    doc.status = DocumentStatus.PROCESSING
    doc.attempts += 1
    db.commit()

    try:
        text = extract_text(document_path(doc), doc.content_type)
        result = run_extraction(text, extractor)
    except ExtractionError as exc:
        mark_failed(db, doc, str(exc))
        return doc

    if doc.invoice is not None:
        db.delete(doc.invoice)
        db.flush()

    doc.invoice = _to_model(result)
    doc.status = DocumentStatus.EXTRACTED
    doc.error = None
    db.commit()
    return doc


def mark_failed(db: Session, doc: Document, error: str) -> None:
    doc.status = DocumentStatus.FAILED
    doc.error = error[:2000]
    db.commit()


def _to_model(result: ExtractionResult) -> Invoice:
    data = result.invoice
    return Invoice(
        vendor_name=data.vendor_name,
        invoice_number=data.invoice_number,
        invoice_date=data.invoice_date,
        due_date=data.due_date,
        currency=data.currency,
        subtotal=data.subtotal,
        tax=data.tax,
        total=data.total,
        confidence=result.confidence,
        warnings=result.warnings,
        extractor=result.extractor,
        line_items=[
            LineItem(
                position=i,
                description=item.description[:500],
                quantity=item.quantity,
                unit_price=item.unit_price,
                amount=item.amount,
            )
            for i, item in enumerate(data.line_items)
        ],
    )
