from __future__ import annotations

import logging
from pathlib import Path

from .config import Settings
from .extractors.docling_extractor import DoclingExtractor
from .reasoning.gemini_client import GeminiReasoner
from .review.review_export import export_review_bundle
from .schemas import DocumentExtraction


logger = logging.getLogger(__name__)


def run_pipeline(pdf_path: Path, settings: Settings) -> DocumentExtraction:
    logger.info("PDF: %s", pdf_path.name)
    logger.info("Step: primary extraction")
    primary_extractor = DoclingExtractor()
    reasoner = GeminiReasoner(settings=settings)

    candidate = primary_extractor.extract(pdf_path)
    logger.info("Primary parser: %s", candidate.metadata.get("primary_parser", "unknown"))
    if candidate.metadata.get("docling_error"):
        logger.info("Primary parser fallback reason: %s", candidate.metadata["docling_error"])

    logger.info("Step: reasoning extraction")
    extraction = reasoner.extract(candidate)
    extraction.pipeline_notes.append(f"Primary parser: {candidate.metadata.get('primary_parser', 'unknown')}.")
    logger.info("Extracted: %s", _summarize_extraction(extraction))

    export_review_bundle(pdf_path, candidate, extraction, settings.output_dir)
    logger.info("Review JSON: %s", settings.output_dir / "reviews" / f"{pdf_path.stem}_review.json")
    return extraction


def _summarize_extraction(extraction: DocumentExtraction) -> str:
    parts = []
    if extraction.document_type.value:
        parts.append(f"document_type={extraction.document_type.value}")
    if extraction.document_identifier.value:
        parts.append(f"document_identifier={extraction.document_identifier.value}")
    if extraction.borrower_name.value:
        parts.append(f"borrower_name={extraction.borrower_name.value}")
    if extraction.property_address.value:
        parts.append(f"property_address={extraction.property_address.value}")
    return ", ".join(parts) if parts else "no high-level fields extracted yet"
