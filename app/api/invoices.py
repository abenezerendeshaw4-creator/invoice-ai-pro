import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.session import get_db
from app.models import Invoice
from app.schemas.invoice import InvoiceOut, InvoicePage

router = APIRouter(prefix="/invoices", tags=["invoices"])

Db = Annotated[Session, Depends(get_db)]


@router.get("", response_model=InvoicePage)
def list_invoices(
    db: Db,
    vendor: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    min_confidence: Annotated[float | None, Query(ge=0, le=1)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    filters = []
    if vendor:
        filters.append(Invoice.vendor_name.ilike(f"%{vendor}%"))
    if date_from:
        filters.append(Invoice.invoice_date >= date_from)
    if date_to:
        filters.append(Invoice.invoice_date <= date_to)
    if min_confidence is not None:
        filters.append(Invoice.confidence >= min_confidence)

    total = db.scalar(select(func.count()).select_from(Invoice).where(*filters)) or 0
    rows = db.scalars(
        select(Invoice)
        .where(*filters)
        .options(selectinload(Invoice.line_items))
        .order_by(Invoice.invoice_date.desc().nulls_last(), Invoice.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return InvoicePage(
        items=[InvoiceOut.model_validate(r) for r in rows], total=total, limit=limit, offset=offset
    )


@router.get("/{invoice_id}", response_model=InvoiceOut)
def get_invoice(invoice_id: uuid.UUID, db: Db):
    invoice = db.get(Invoice, invoice_id)
    if invoice is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Invoice not found")
    return invoice
