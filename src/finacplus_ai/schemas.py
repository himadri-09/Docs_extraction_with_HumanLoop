from __future__ import annotations

from typing import Any, List, Optional

from pydantic import BaseModel, Field

from .types import ConfidenceLevel


class ProvenancedField(BaseModel):
    value: Any = None
    source_page: Optional[int] = None
    confidence: ConfidenceLevel = "low"
    reason: Optional[str] = None


class MonetaryField(ProvenancedField):
    currency: str = "USD"


class TableCell(BaseModel):
    column_name: str
    value: Any = None


class TableRow(BaseModel):
    cells: List[TableCell] = Field(default_factory=list)


class ExtractedTable(BaseModel):
    name: str
    source_page: Optional[int] = None
    confidence: ConfidenceLevel = "low"
    reason: Optional[str] = None
    rows: List[TableRow] = Field(default_factory=list)


class DegradedBlock(BaseModel):
    text: str = ""
    source_page: Optional[int] = None
    confidence: ConfidenceLevel = "low"
    reason: Optional[str] = None


class ValidationNote(BaseModel):
    code: str
    message: str


class CorrectedValue(BaseModel):
    field_name: str
    value: Any = None
    source_page: Optional[int] = None
    confidence: ConfidenceLevel = "low"
    reason: Optional[str] = None


class DocumentExtraction(BaseModel):
    document_type: ProvenancedField = Field(default_factory=ProvenancedField)
    document_identifier: ProvenancedField = Field(default_factory=ProvenancedField)
    borrower_name: ProvenancedField = Field(default_factory=ProvenancedField)
    property_address: ProvenancedField = Field(default_factory=ProvenancedField)
    appraised_value: MonetaryField = Field(default_factory=MonetaryField)
    loan_amount: MonetaryField = Field(default_factory=MonetaryField)
    interest_rate: ProvenancedField = Field(default_factory=ProvenancedField)
    tables: List[ExtractedTable] = Field(default_factory=list)
    corrected_values: List[CorrectedValue] = Field(default_factory=list)
    degraded_blocks: List[DegradedBlock] = Field(default_factory=list)
    validation_notes: List[ValidationNote] = Field(default_factory=list)
    pipeline_notes: List[str] = Field(default_factory=list)
