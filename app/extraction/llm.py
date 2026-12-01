import json
import re

from pydantic import ValidationError

from app.extraction.types import ExtractedInvoice, ExtractionError

PROMPT = """Extract the invoice below into JSON with exactly these keys:
vendor_name, invoice_number, invoice_date (YYYY-MM-DD), due_date (YYYY-MM-DD),
currency (ISO 4217 code), subtotal, tax, total, line_items
(a list of {{description, quantity, unit_price, amount}}).
Use null for anything not present. Numbers must be plain decimals without
thousands separators. Reply with the JSON object only.

<invoice>
{text}
</invoice>"""

_JSON_OBJECT = re.compile(r"\{.*\}", re.DOTALL)


class ClaudeExtractor:
    """LLM extractor for layouts the regex rules can't handle. Requires the `llm` extra."""

    name = "llm"

    def __init__(self, api_key: str, model: str, max_chars: int = 20_000) -> None:
        from anthropic import Anthropic  # optional dependency

        self._client = Anthropic(api_key=api_key)
        self._model = model
        self._max_chars = max_chars

    def extract(self, text: str) -> ExtractedInvoice:
        response = self._client.messages.create(
            model=self._model,
            max_tokens=2_000,
            messages=[{"role": "user", "content": PROMPT.format(text=text[: self._max_chars])}],
        )
        reply = "".join(block.text for block in response.content if block.type == "text")
        return parse_llm_reply(reply)


def parse_llm_reply(reply: str) -> ExtractedInvoice:
    """Pulls the JSON object out of a model reply and validates it."""
    match = _JSON_OBJECT.search(reply)
    if not match:
        raise ExtractionError("LLM reply did not contain a JSON object")
    try:
        data = json.loads(match.group(0))
        data["line_items"] = data.get("line_items") or []
        return ExtractedInvoice.model_validate(data)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise ExtractionError(f"LLM returned invalid invoice JSON: {exc}") from exc
