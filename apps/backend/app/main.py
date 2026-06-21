from __future__ import annotations

import logging
import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from .config import load_backend_settings
from .label_studio import auto_import_tasks
from .pipeline_service import apply_review_feedback, process_document
from .schemas import DocumentRecord, DocumentSummary
from .store import DocumentStore


logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    backend_settings = load_backend_settings()
    store = DocumentStore(backend_settings.documents_dir)

    app = FastAPI(title="FinacPlus AI Backend")
    app.state.backend_settings = backend_settings
    app.state.store = store
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    frontend_dir = Path(__file__).resolve().parents[2] / "frontend"
    app.mount("/app", StaticFiles(directory=frontend_dir, html=True), name="frontend")

    @app.get("/", include_in_schema=False)
    def root() -> RedirectResponse:
        return RedirectResponse(url="/app/")

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/documents/{document_id}/source-pdf")
    def source_pdf(document_id: str) -> FileResponse:
        record = store.get_document(document_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Document not found.")
        return FileResponse(record.stored_pdf_path, media_type="application/pdf")

    @app.get("/documents/{document_id}/assets/{asset_name}")
    def review_asset(document_id: str, asset_name: str) -> FileResponse:
        asset_path = backend_settings.documents_dir / document_id / asset_name
        if not asset_path.exists():
            raise HTTPException(status_code=404, detail="Review asset not found.")
        return FileResponse(asset_path)

    @app.post("/api/documents/upload", response_model=DocumentSummary)
    def upload_document(file: UploadFile = File(...)) -> DocumentSummary:
        if not file.filename or not file.filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF uploads are supported.")

        document_id = uuid.uuid4().hex
        document_dir = backend_settings.documents_dir / document_id
        document_dir.mkdir(parents=True, exist_ok=True)
        saved_path = document_dir / file.filename
        logger.info("Upload received: id=%s file=%s", document_id, file.filename)
        with saved_path.open("wb") as handle:
            shutil.copyfileobj(file.file, handle)

        record = process_document(saved_path, file.filename, document_id, backend_settings)
        store.save_document(record)
        auto_import_tasks(backend_settings, record.review_tasks)
        logger.info("Upload flow completed: id=%s status=%s", document_id, record.status)
        return _summary(record)

    @app.get("/api/documents", response_model=list[DocumentSummary])
    def list_documents() -> list[DocumentSummary]:
        return [_summary(record) for record in store.list_documents()]

    @app.get("/api/documents/{document_id}", response_model=DocumentRecord)
    def get_document(document_id: str) -> DocumentRecord:
        record = store.get_document(document_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Document not found.")
        return record

    @app.get("/api/documents/{document_id}/review-tasks")
    def get_review_tasks(document_id: str) -> list[dict]:
        record = store.get_document(document_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Document not found.")
        return record.review_tasks

    @app.get("/api/documents/{document_id}/review-tasks-file")
    def get_review_tasks_file(document_id: str) -> FileResponse:
        record = store.get_document(document_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Document not found.")
        return FileResponse(record.review_json_path, media_type="application/json")

    @app.post("/api/webhooks/label-studio")
    def label_studio_webhook(payload: dict) -> dict:
        task_data = payload.get("task", {}).get("data", {})
        task_data = payload.get("task", {}).get("data", {})
        document_id = task_data.get("document_id")
        if not document_id:
            logger.info(
                "Label Studio webhook ignored: missing document_id. keys=%s",
                sorted(payload.keys()),
            )
            return {"ignored": True, "reason": "missing document_id"}

        record = store.get_document(document_id)
        if record is None:
            logger.info("Label Studio webhook ignored: unknown document_id=%s", document_id)
            return {"ignored": True, "reason": "unknown document_id"}

        logger.info("Label Studio webhook received: id=%s", document_id)
        updated = apply_review_feedback(record, payload)
        store.save_document(updated)
        logger.info("Webhook processing complete: id=%s status=%s", document_id, updated.status)
        return {
            "document_id": updated.id,
            "status": updated.status,
            "ignored": False,
        }

    return app


def _summary(record: DocumentRecord) -> DocumentSummary:
    return DocumentSummary(
        id=record.id,
        file_name=record.file_name,
        status=record.status,
        created_at=record.created_at,
        updated_at=record.updated_at,
        review_task_count=len(record.review_tasks),
    )


app = create_app()
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
