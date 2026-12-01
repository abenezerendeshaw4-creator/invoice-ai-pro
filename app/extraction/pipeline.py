import logging
from dataclasses import dataclass

from app.core.config import Settings
from app.extraction.rules import RuleBasedExtractor
from app.extraction.types import ExtractedInvoice, Extractor
from app.extraction.validation import validate

log = logging.getLogger(__name__)


@dataclass
class ExtractionResult:
    invoice: ExtractedInvoice
    extractor: str
    confidence: float
    warnings: list[str]


def build_extractor(settings: Settings) -> Extractor:
    if settings.extractor == "llm" and settings.anthropic_api_key:
        from app.extraction.llm import ClaudeExtractor

        return ClaudeExtractor(settings.anthropic_api_key, settings.anthropic_model)
    return RuleBasedExtractor()


def run_extraction(text: str, extractor: Extractor) -> ExtractionResult:
    """Runs the configured extractor, falling back to rules if the primary one fails."""
    name = extractor.name
    try:
        invoice = extractor.extract(text)
    except Exception as exc:  # noqa: BLE001 - any extractor failure should fall back
        if isinstance(extractor, RuleBasedExtractor):
            raise
        log.warning("Extractor %s failed (%s); falling back to rules", extractor.name, exc)
        invoice = RuleBasedExtractor().extract(text)
        name = "rules-fallback"

    confidence, warnings = validate(invoice)
    return ExtractionResult(invoice, name, confidence, warnings)
