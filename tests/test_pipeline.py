from decimal import Decimal

import pytest

from app.extraction.llm import parse_llm_reply
from app.extraction.pipeline import run_extraction
from app.extraction.rules import RuleBasedExtractor
from app.extraction.types import ExtractedInvoice, ExtractionError


class BrokenExtractor:
    name = "llm"

    def extract(self, text: str) -> ExtractedInvoice:
        raise RuntimeError("rate limited")


def test_falls_back_to_rules_when_primary_extractor_fails(sample_text):
    result = run_extraction(sample_text, BrokenExtractor())

    assert result.extractor == "rules-fallback"
    assert result.invoice.total == Decimal("20700.00")
    assert result.confidence == 1.0


def test_rules_extractor_errors_are_not_swallowed():
    class ExplodingRules(RuleBasedExtractor):
        def extract(self, text):
            raise RuntimeError("bug")

    with pytest.raises(RuntimeError):
        run_extraction("text", ExplodingRules())


def test_parse_llm_reply_accepts_json_wrapped_in_prose():
    payload = '{"invoice_number": "X1", "total": "10.50", "line_items": null}'
    reply = f"Here you go:\n```json\n{payload}\n```"
    invoice = parse_llm_reply(reply)

    assert invoice.invoice_number == "X1"
    assert invoice.total == Decimal("10.50")
    assert invoice.line_items == []


@pytest.mark.parametrize("reply", ["no json here", '{"total": "not-a-number"}'])
def test_parse_llm_reply_rejects_bad_output(reply):
    with pytest.raises(ExtractionError):
        parse_llm_reply(reply)
