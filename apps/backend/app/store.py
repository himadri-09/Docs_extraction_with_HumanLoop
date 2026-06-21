from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from .schemas import DocumentRecord


class DocumentStore:
    def __init__(self, documents_dir: Path) -> None:
        self.documents_dir = documents_dir

    def list_documents(self) -> List[DocumentRecord]:
        documents: List[DocumentRecord] = []
        for document_dir in sorted(self.documents_dir.iterdir()):
            if document_dir.is_dir():
                record = self._load_document_dir(document_dir)
                if record is not None:
                    documents.append(record)
        return documents

    def get_document(self, document_id: str) -> Optional[DocumentRecord]:
        return self._load_document_dir(self.documents_dir / document_id)

    def save_document(self, record: DocumentRecord) -> DocumentRecord:
        Path(record.reviewed_json_path).write_text(
            json.dumps(record.reviewed_json, indent=2),
            encoding="utf-8",
        )
        events_path = self.documents_dir / record.id / "review_events.json"
        events_path.write_text(
            json.dumps([event.model_dump(mode="json") for event in record.review_events], indent=2),
            encoding="utf-8",
        )
        return record

    def _load_document_dir(self, document_dir: Path) -> Optional[DocumentRecord]:
        if not document_dir.exists():
            return None

        pdf_files = list(document_dir.glob("*.pdf"))
        final_files = list((document_dir / "final_json").glob("*.json"))
        parsed_files = list((document_dir / "parsed").glob("*.json"))
        review_files = list((document_dir / "reviews").glob("*.json"))
        if not pdf_files or not final_files or not parsed_files or not review_files:
            return None

        stored_pdf_path = pdf_files[0]
        final_json_path = final_files[0]
        parsed_json_path = parsed_files[0]
        review_json_path = review_files[0]
        extraction_json = json.loads(final_json_path.read_text(encoding="utf-8"))
        review_tasks = json.loads(review_json_path.read_text(encoding="utf-8"))

        review_events_path = document_dir / "review_events.json"
        review_events = []
        if review_events_path.exists():
            review_events = json.loads(review_events_path.read_text(encoding="utf-8"))

        reviewed_json = extraction_json
        reviewed_json_path = final_json_path.with_name(f"{_reviewed_stem(final_json_path.stem)}.json")
        if reviewed_json_path.exists():
            reviewed_json = json.loads(reviewed_json_path.read_text(encoding="utf-8"))

        if review_events:
            last_status = review_events[-1].get("review_status", "")
            status = "escalated" if last_status == "Unclear" else "reviewed"
        else:
            status = "needs_review" if review_tasks else "processed"

        stat = document_dir.stat()
        return DocumentRecord.model_validate(
            {
                "id": document_dir.name,
                "file_name": stored_pdf_path.name,
                "status": status,
                "stored_pdf_path": str(stored_pdf_path),
                "final_json_path": str(final_json_path),
                "reviewed_json_path": str(reviewed_json_path),
                "parsed_json_path": str(parsed_json_path),
                "review_json_path": str(review_json_path),
                "extraction_json": extraction_json,
                "reviewed_json": reviewed_json,
                "review_tasks": review_tasks,
                "review_events": review_events,
                "created_at": datetime.fromtimestamp(stat.st_ctime),
                "updated_at": datetime.fromtimestamp(stat.st_mtime),
            }
        )


def _reviewed_stem(stem: str) -> str:
    return stem if stem.endswith("_reviewed") else f"{stem}_reviewed"
