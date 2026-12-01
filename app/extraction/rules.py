import re
from decimal import Decimal

from app.extraction.parsing import detect_currency, parse_amount, parse_date
from app.extraction.types import ExtractedInvoice, ExtractedLineItem

_AMOUNT = r"(?:[A-Z]{3}|[$€£]|Br)?\s*(-?[\d,]+\.\d{2})"
_FLAGS = re.IGNORECASE | re.MULTILINE

PATTERNS = {
    "invoice_number": re.compile(
        r"invoice\s*(?:no\.?|number|#)\s*[:#]?\s*([A-Z0-9][A-Z0-9\-/]*)", _FLAGS
    ),
    "invoice_date": re.compile(
        r"^\s*(?:invoice\s+date|date\s+of\s+issue|date)\s*:\s*(.+)$", _FLAGS
    ),
    "due_date": re.compile(r"^\s*(?:payment\s+)?due(?:\s+date)?\s*:\s*(.+)$", _FLAGS),
    "vendor": re.compile(r"^\s*(?:from|vendor|supplier|seller)\s*:\s*(.+)$", _FLAGS),
    "subtotal": re.compile(rf"^\s*sub\s*-?\s*total\s*:?\s*{_AMOUNT}", _FLAGS),
    "tax": re.compile(rf"^\s*(?:tax|vat)(?:\s*\(?\s*[\d.]+\s*%\s*\)?)?\s*:?\s*{_AMOUNT}", _FLAGS),
    "total": re.compile(rf"^\s*(?:grand\s+)?total(?:\s+due)?\s*:?\s*{_AMOUNT}", _FLAGS),
}

_LINE_ITEM = re.compile(
    r"^(?P<desc>[A-Za-z].*?)\s+(?P<qty>\d+(?:\.\d+)?)\s+(?P<unit>[\d,]+\.\d{2})\s+(?P<amount>[\d,]+\.\d{2})\s*$"
)
_NOT_ITEMS = re.compile(r"^\s*(sub\s*-?\s*total|total|tax|vat|grand|balance)", re.IGNORECASE)


class RuleBasedExtractor:
    """Deterministic regex extractor for common text-layer invoice layouts. Works offline."""

    name = "rules"

    def extract(self, text: str) -> ExtractedInvoice:
        return ExtractedInvoice(
            vendor_name=self._vendor(text),
            invoice_number=self._group(text, "invoice_number"),
            invoice_date=self._date(text, "invoice_date"),
            due_date=self._date(text, "due_date"),
            currency=detect_currency(text),
            subtotal=self._amount(text, "subtotal"),
            tax=self._amount(text, "tax"),
            total=self._amount(text, "total"),
            line_items=self._line_items(text),
        )

    @staticmethod
    def _group(text: str, key: str) -> str | None:
        match = PATTERNS[key].search(text)
        return match.group(1).strip() if match else None

    def _date(self, text: str, key: str):
        raw = self._group(text, key)
        return parse_date(raw) if raw else None

    def _amount(self, text: str, key: str) -> Decimal | None:
        raw = self._group(text, key)
        return parse_amount(raw) if raw else None

    def _vendor(self, text: str) -> str | None:
        labelled = self._group(text, "vendor")
        if labelled:
            return labelled
        for line in text.splitlines():
            stripped = line.strip()
            if stripped and "invoice" not in stripped.lower():
                return stripped[:255]
        return None

    @staticmethod
    def _line_items(text: str) -> list[ExtractedLineItem]:
        items: list[ExtractedLineItem] = []
        for line in text.splitlines():
            if _NOT_ITEMS.match(line):
                continue
            match = _LINE_ITEM.match(line.strip())
            if not match:
                continue
            items.append(
                ExtractedLineItem(
                    description=match["desc"].strip(),
                    quantity=Decimal(match["qty"]),
                    unit_price=parse_amount(match["unit"]) or Decimal("0"),
                    amount=parse_amount(match["amount"]) or Decimal("0"),
                )
            )
        return items
