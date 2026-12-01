from datetime import date
from decimal import Decimal

import pytest

from app.extraction.parsing import detect_currency, parse_amount, parse_date
from app.extraction.types import ExtractedInvoice, ExtractedLineItem
from app.extraction.validation import validate


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("1,234.50", Decimal("1234.50")), ("ETB 99.9", Decimal("99.90")), ("abc", None)],
)
def test_parse_amount(raw, expected):
    assert parse_amount(raw) == expected


@pytest.mark.parametrize(
    "raw", ["2025-03-12", "12/03/2025", "12.03.2025", "12 Mar 2025", "March 12, 2025"]
)
def test_parse_date_formats(raw):
    assert parse_date(raw) == date(2025, 3, 12)


def test_parse_date_rejects_garbage():
    assert parse_date("next tuesday") is None


def test_detect_currency_prefers_iso_codes():
    assert detect_currency("Total: $10 (USD)") == "USD"
    assert detect_currency("Total: €10") == "EUR"
    assert detect_currency("nothing here") is None


def _invoice(**overrides) -> ExtractedInvoice:
    base = dict(
        vendor_name="V",
        invoice_number="1",
        invoice_date=date(2025, 1, 1),
        subtotal=Decimal("100.00"),
        tax=Decimal("15.00"),
        total=Decimal("115.00"),
        line_items=[
            ExtractedLineItem(
                description="x",
                quantity=Decimal(2),
                unit_price=Decimal("50"),
                amount=Decimal("100"),
            )
        ],
    )
    return ExtractedInvoice(**{**base, **overrides})


def test_consistent_invoice_has_full_confidence():
    assert validate(_invoice()) == (1.0, [])


def test_flags_totals_that_do_not_add_up():
    confidence, warnings = validate(_invoice(total=Decimal("120.00")))
    assert confidence < 1.0
    assert any("does not equal total" in w for w in warnings)


def test_flags_missing_required_fields():
    confidence, warnings = validate(_invoice(invoice_number=None, vendor_name=None))
    assert "missing invoice_number" in warnings
    assert "missing vendor_name" in warnings
    assert confidence == pytest.approx(0.7)
