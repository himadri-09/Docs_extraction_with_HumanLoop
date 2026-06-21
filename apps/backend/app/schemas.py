from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ReviewEvent(BaseModel):
    created_at: datetime
    task_type: str
    review_status: str
    field_name: Optional[str] = None
    corrected_value: Optional[str] = None
    raw_payload: Dict[str, Any] = Field(default_factory=dict)


class DocumentRecord(BaseModel):
    id: str
    file_name: str
    status: str
    stored_pdf_path: str
    final_json_path: str
    reviewed_json_path: str
    parsed_json_path: str
    review_json_path: str
    extraction_json: Dict[str, Any]
    reviewed_json: Dict[str, Any]
    review_tasks: List[Dict[str, Any]] = Field(default_factory=list)
    review_events: List[ReviewEvent] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class DocumentSummary(BaseModel):
    id: str
    file_name: str
    status: str
    created_at: datetime
    updated_at: datetime
    review_task_count: int
