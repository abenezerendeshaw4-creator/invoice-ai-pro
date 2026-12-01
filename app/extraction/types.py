from datetime import date
from decimal import Decimal
from typing import Protocol

from pydantic import BaseModel, Field


class ExtractedLineItem(BaseModel):
    description: str
    quantity: Decimal = Decimal("1")
    unit_price: Decimal
    amount: Decimal


class ExtractedInvoice(BaseModel):
    """Extractor output. Also used to validate LLM JSON, so every field is optional."""

    vendor_name: str | None = None
    invoice_number: str | None = None
    invoice_date: date | None = None
    due_date: date | None = None
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    subtotal: Decimal | None = None
    tax: Decimal | None = None
    total: Decimal | None = None
    line_items: list[ExtractedLineItem] = Field(default_factory=list)


class Extractor(Protocol):
    name: str

    def extract(self, text: str) -> ExtractedInvoice: ...


class ExtractionError(Exception):
    """Raised when a document can't be turned into usable text or data."""
