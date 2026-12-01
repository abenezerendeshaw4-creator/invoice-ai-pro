from datetime import date
from decimal import Decimal

from app.extraction.rules import RuleBasedExtractor


def test_extracts_header_fields(sample_text):
    result = RuleBasedExtractor().extract(sample_text)

    assert result.vendor_name == "Abyssinia Office Supplies PLC"
    assert result.invoice_number == "INV-2025-0147"
    assert result.invoice_date == date(2025, 3, 12)
    assert result.due_date == date(2025, 4, 11)
    assert result.currency == "ETB"


def test_extracts_totals_without_confusing_subtotal_and_total(sample_text):
    result = RuleBasedExtractor().extract(sample_text)

    assert result.subtotal == Decimal("18000.00")
    assert result.tax == Decimal("2700.00")
    assert result.total == Decimal("20700.00")


def test_extracts_line_items(sample_text):
    items = RuleBasedExtractor().extract(sample_text).line_items

    assert [i.description for i in items] == [
        "A4 Paper (box)",
        "Toner cartridge HP 85A",
        "Office chair",
    ]
    assert items[1].quantity == Decimal("2")
    assert items[1].unit_price == Decimal("2750.00")
    assert items[1].amount == Decimal("5500.00")


def test_prefers_labelled_vendor_and_handles_symbols():
    text = "INVOICE\nVendor: Acme Ltd\nInvoice #: A-77\nDate: March 5, 2025\nTotal: $1,250.50\n"
    result = RuleBasedExtractor().extract(text)

    assert result.vendor_name == "Acme Ltd"
    assert result.invoice_number == "A-77"
    assert result.invoice_date == date(2025, 3, 5)
    assert result.currency == "USD"
    assert result.total == Decimal("1250.50")


def test_returns_nones_for_unstructured_text():
    result = RuleBasedExtractor().extract("Thanks for lunch yesterday, see you next week!")

    assert result.invoice_number is None
    assert result.total is None
    assert result.line_items == []
