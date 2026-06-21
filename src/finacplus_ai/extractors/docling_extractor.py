from __future__ import annotations

from pathlib import Path

import fitz

from ..types import CandidateDocument, ExtractedPage

try:
    from docling.document_converter import DocumentConverter
except Exception:  # pragma: no cover
    DocumentConverter = None


class DoclingExtractor:
    def __init__(self) -> None:
        self.converter = DocumentConverter() if DocumentConverter is not None else None

    def extract(self, pdf_path: Path) -> CandidateDocument:
        if self.converter is not None:
            try:
                result = self.converter.convert(str(pdf_path))
                markdown = result.document.export_to_markdown()
                pages = [
                    ExtractedPage(
                        page_number=index + 1,
                        text=page_text,
                        source_method="docling",
                    )
                    for index, page_text in enumerate(_extract_text_by_page(pdf_path))
                ]
                return CandidateDocument(
                    file_name=pdf_path.name,
                    pages=pages,
                    raw_text=markdown,
                    metadata={"primary_parser": "docling"},
                )
            except Exception as exc:
                fallback_pages = self._fallback_pages(pdf_path)
                return CandidateDocument(
                    file_name=pdf_path.name,
                    pages=fallback_pages,
                    metadata={"primary_parser": "pymupdf", "docling_error": str(exc)},
                )

        return CandidateDocument(
            file_name=pdf_path.name,
            pages=self._fallback_pages(pdf_path),
            metadata={"primary_parser": "pymupdf"},
        )

    def _fallback_pages(self, pdf_path: Path) -> list[ExtractedPage]:
        return [
            ExtractedPage(page_number=index + 1, text=text, source_method="pymupdf_text")
            for index, text in enumerate(_extract_text_by_page(pdf_path))
        ]


def _extract_text_by_page(pdf_path: Path) -> list[str]:
    document = fitz.open(pdf_path)
    return [page.get_text() for page in document]
