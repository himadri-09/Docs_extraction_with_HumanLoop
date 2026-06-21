from __future__ import annotations

import json
from pathlib import Path

from ..schemas import DocumentExtraction
from ..types import CandidateDocument


def export_review_bundle(
    pdf_path: Path,
    candidate: CandidateDocument,
    extraction: DocumentExtraction,
    output_root: Path,
) -> None:
    output_root.mkdir(parents=True, exist_ok=True)
    parsed_dir = output_root / "parsed"
    review_dir = output_root / "reviews"
    parsed_dir.mkdir(parents=True, exist_ok=True)
    review_dir.mkdir(parents=True, exist_ok=True)

    (parsed_dir / f"{pdf_path.stem}_candidate.json").write_text(
        json.dumps(candidate.model_dump(mode="json"), indent=2),
        encoding="utf-8",
    )
    (review_dir / f"{pdf_path.stem}_review.json").write_text(
        json.dumps(_label_studio_tasks(pdf_path.name, extraction), indent=2),
        encoding="utf-8",
    )


def _low_confidence_fields(extraction: DocumentExtraction) -> list[dict]:
    fields: list[dict] = []
    for field_name, value in extraction.model_dump(mode="json").items():
        if isinstance(value, dict) and value.get("confidence") in {"low", "medium"}:
            fields.append(
                {
                    "field_name": field_name,
                    "value": value.get("value"),
                    "source_page": value.get("source_page"),
                    "confidence": value.get("confidence"),
                    "reason": value.get("reason"),
                }
            )
    return fields


def _degraded_blocks(extraction: DocumentExtraction) -> list[dict]:
    blocks: list[dict] = []
    for block in extraction.degraded_blocks:
        blocks.append(
            {
                "text": block.text,
                "source_page": block.source_page,
                "confidence": block.confidence,
                "reason": block.reason,
            }
        )
    return blocks


def _label_studio_tasks(document_name: str, extraction: DocumentExtraction) -> list[dict]:
    tasks: list[dict] = []

    for field in _low_confidence_fields(extraction):
        tasks.append(
            {
                "data": {
                    "document": document_name,
                    "task_type": "low_confidence_field",
                    "field_name": _label_studio_value(field["field_name"]),
                    "value": _label_studio_value(field["value"]),
                    "text": "",
                    "source_page": _label_studio_value(field["source_page"]),
                    "confidence": _label_studio_value(field["confidence"]),
                    "reason": _label_studio_value(field["reason"]),
                }
            }
        )

    for block in _degraded_blocks(extraction):
        tasks.append(
            {
                "data": {
                    "document": document_name,
                    "task_type": "degraded_block",
                    "field_name": "",
                    "value": "",
                    "text": _label_studio_value(block["text"]),
                    "source_page": _label_studio_value(block["source_page"]),
                    "confidence": _label_studio_value(block["confidence"]),
                    "reason": _label_studio_value(block["reason"]),
                }
            }
        )

    return tasks


def _label_studio_value(value):
    return "" if value is None else value
