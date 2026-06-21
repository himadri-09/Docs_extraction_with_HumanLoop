from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


ConfidenceLevel = Literal["high", "medium", "low"]


class ExtractedPage(BaseModel):
    page_number: int
    text: str = ""
    source_method: str = "docling"
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CandidateDocument(BaseModel):
    file_name: str
    pages: List[ExtractedPage]
    metadata: Dict[str, Any] = Field(default_factory=dict)
    raw_text: Optional[str] = None
