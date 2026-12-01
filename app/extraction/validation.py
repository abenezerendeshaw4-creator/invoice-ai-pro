from decimal import Decimal

from app.extraction.types import ExtractedInvoice

TOLERANCE = Decimal("0.01")
REQUIRED = ("vendor_name", "invoice_number", "invoice_date", "total")


def validate(invoice: ExtractedInvoice) -> tuple[float, list[str]]:
    """Cross-checks the extracted numbers. Returns (confidence 0..1, warnings)."""
    warnings: list[str] = []
    penalty = 0.0

    for field in REQUIRED:
        if getattr(invoice, field) is None:
            warnings.append(f"missing {field}")
            penalty += 0.15

    if invoice.subtotal is not None and invoice.total is not None:
        expected = invoice.subtotal + (invoice.tax or Decimal("0"))
        if abs(expected - invoice.total) > TOLERANCE:
            warnings.append(f"subtotal + tax ({expected}) does not equal total ({invoice.total})")
            penalty += 0.2

    if invoice.line_items:
        items_sum = sum((item.amount for item in invoice.line_items), Decimal("0"))
        reference = invoice.subtotal if invoice.subtotal is not None else invoice.total
        if reference is not None and abs(items_sum - reference) > TOLERANCE:
            warnings.append(f"line items sum ({items_sum}) does not match {reference}")
            penalty += 0.2
        for item in invoice.line_items:
            if abs(item.quantity * item.unit_price - item.amount) > TOLERANCE:
                warnings.append(f"line '{item.description}': quantity x unit price != amount")
                penalty += 0.05

    return max(0.0, round(1.0 - penalty, 2)), warnings
