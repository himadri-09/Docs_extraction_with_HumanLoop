from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import fitz

from finacplus_ai.config import load_settings
from finacplus_ai.pipeline import run_pipeline

from .config import BackendSettings
from .schemas import DocumentRecord, ReviewEvent


logger = logging.getLogger(__name__)


def process_document(
    pdf_path: Path,
    file_name: str,
    document_id: str,
    backend_settings: BackendSettings,
) -> DocumentRecord:
    output_root = backend_settings.documents_dir / document_id
    logger.info("Processing document: id=%s file=%s", document_id, file_name)

    extraction_settings = load_settings()
    extraction_settings.output_dir = output_root
    extraction = run_pipeline(pdf_path, settings=extraction_settings)

    final_dir = output_root / "final_json"
    final_dir.mkdir(parents=True, exist_ok=True)
    final_json_path = final_dir / f"{pdf_path.stem}.json"
    final_json_path.write_text(
        json.dumps(extraction.model_dump(mode="json"), indent=2),
        encoding="utf-8",
    )

    parsed_json_path = output_root / "parsed" / f"{pdf_path.stem}_candidate.json"
    review_json_path = output_root / "reviews" / f"{pdf_path.stem}_review.json"

    review_tasks = json.loads(review_json_path.read_text(encoding="utf-8"))
    review_tasks = _attach_review_assets(
        document_id=document_id,
        pdf_path=pdf_path,
        file_name=file_name,
        review_tasks=review_tasks,
        backend_settings=backend_settings,
    )
    review_json_path.write_text(json.dumps(review_tasks, indent=2), encoding="utf-8")
    logger.info("Review tasks prepared: id=%s count=%s", document_id, len(review_tasks))

    extraction_json = json.loads(final_json_path.read_text(encoding="utf-8"))
    reviewed_json_path = final_dir / f"{_reviewed_stem(pdf_path.stem)}.json"
    now = datetime.now(timezone.utc)
    status = "needs_review" if review_tasks else "processed"
    logger.info("Processing complete: id=%s status=%s", document_id, status)
    return DocumentRecord(
        id=document_id,
        file_name=file_name,
        status=status,
        stored_pdf_path=str(pdf_path),
        final_json_path=str(final_json_path),
        reviewed_json_path=str(reviewed_json_path),
        parsed_json_path=str(parsed_json_path),
        review_json_path=str(review_json_path),
        extraction_json=extraction_json,
        reviewed_json=json.loads(json.dumps(extraction_json)),
        review_tasks=review_tasks,
        created_at=now,
        updated_at=now,
    )


def apply_review_feedback(record: DocumentRecord, payload: Dict[str, Any]) -> DocumentRecord:
    task_data = payload.get("task", {}).get("data", {})
    annotation = payload.get("annotation") or (payload.get("annotations") or [{}])[0]
    results = annotation.get("result", []) if isinstance(annotation, dict) else []

    review_status = ""
    corrected_value = ""
    for item in results:
        from_name = item.get("from_name")
        value = item.get("value", {})
        if from_name == "review_status":
            choices = value.get("choices") or []
            review_status = choices[0] if choices else review_status
        if from_name == "corrected_value":
            texts = value.get("text") or []
            corrected_value = texts[0] if texts else corrected_value

    task_type = str(task_data.get("task_type", ""))
    field_name = str(task_data.get("field_name", ""))
    logger.info(
        "Webhook review received: id=%s task_type=%s field=%s status=%s",
        record.id,
        task_type,
        field_name or "-",
        review_status or "unknown",
    )
    if review_status == "Needs Correction" and corrected_value:
        if task_type == "low_confidence_field" and field_name:
            target = record.reviewed_json.get(field_name)
            if isinstance(target, dict):
                target["value"] = corrected_value
                target["confidence"] = "high"
                target["reason"] = "Corrected by human reviewer."
                logger.info("Applied field correction: id=%s field=%s", record.id, field_name)
        elif task_type == "degraded_block":
            for block in record.reviewed_json.get("degraded_blocks", []):
                if block.get("text") == task_data.get("text"):
                    block["reviewed_text"] = corrected_value
                    logger.info("Applied degraded block correction: id=%s", record.id)
                    break

    if review_status == "Unclear":
        record.status = "escalated"
    elif review_status in {"Correct", "Needs Correction"}:
        record.status = "reviewed"

    record.review_events.append(
        ReviewEvent(
            created_at=datetime.now(timezone.utc),
            task_type=task_type,
            review_status=review_status or "unknown",
            field_name=field_name or None,
            corrected_value=corrected_value or None,
            raw_payload=payload,
        )
    )
    record.updated_at = datetime.now(timezone.utc)
    Path(record.reviewed_json_path).write_text(
        json.dumps(record.reviewed_json, indent=2),
        encoding="utf-8",
    )
    logger.info("Reviewed JSON written: id=%s path=%s", record.id, record.reviewed_json_path)
    return record


def _attach_review_assets(
    document_id: str,
    pdf_path: Path,
    file_name: str,
    review_tasks: List[Dict[str, Any]],
    backend_settings: BackendSettings,
) -> List[Dict[str, Any]]:
    pages = {int(task["data"]["source_page"]) for task in review_tasks if str(task["data"].get("source_page", "")).isdigit()}

    document = fitz.open(pdf_path)
    asset_map: Dict[int, str] = {}
    for page_number in pages:
        asset_name = f"page_{page_number}.png"
        asset_path = backend_settings.documents_dir / document_id / asset_name
        if not asset_path.exists():
            page = document.load_page(page_number - 1)
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
            asset_path.write_bytes(pix.tobytes("png"))
        asset_map[page_number] = f"{backend_settings.public_base_url}/documents/{document_id}/assets/{asset_name}"

    for task in review_tasks:
        source_page = task.get("data", {}).get("source_page")
        task["data"]["document_id"] = document_id
        task["data"]["document"] = file_name
        if str(source_page).isdigit():
            task["data"]["image"] = asset_map.get(int(source_page), "")
            task["data"]["pdf"] = ""
        else:
            task["data"]["image"] = ""
            task["data"]["pdf"] = f"{backend_settings.public_base_url}/documents/{document_id}/source-pdf"
    return review_tasks


def _reviewed_stem(stem: str) -> str:
    return stem if stem.endswith("_reviewed") else f"{stem}_reviewed"
