"""Small, pure helpers for turning invoice text fragments into typed values."""

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

_DATE_FORMATS = (
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%d.%m.%Y",
    "%d %b %Y",
    "%d %B %Y",
    "%b %d, %Y",
    "%B %d, %Y",
)

_CURRENCY_SYMBOLS = {"$": "USD", "€": "EUR", "£": "GBP", "Br": "ETB"}
_CURRENCY_CODE = re.compile(r"\b(ETB|USD|EUR|GBP|KES)\b")


def parse_amount(raw: str) -> Decimal | None:
    cleaned = re.sub(r"[^\d.\-]", "", raw.replace(",", ""))
    if not cleaned:
        return None
    try:
        return Decimal(cleaned).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None


def parse_date(raw: str) -> date | None:
    candidate = raw.strip().rstrip(".")
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(candidate, fmt).date()
        except ValueError:
            continue
    return None


def detect_currency(text: str) -> str | None:
    match = _CURRENCY_CODE.search(text)
    if match:
        return match.group(1)
    for symbol, code in _CURRENCY_SYMBOLS.items():
        if symbol in text:
            return code
    return None
