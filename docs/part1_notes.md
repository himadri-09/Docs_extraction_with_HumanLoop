# Part 1 Notes

## Goal

Build one pipeline that extracts structured JSON from both mortgage-related PDFs using the same schema and the same core extraction flow.

## Architecture

1. `Docling` extracts page text and document structure.
2. Parsed evidence is passed to `Gemini`.
3. `Gemini` returns schema-shaped JSON.
4. The pipeline writes:
- final extraction JSON
- parser evidence JSON
- review JSON for low-confidence fields

## Why I Chose This Design

### `Docling` over `pdfplumber`

Reason:
- `Docling` is a stronger fit for document-style extraction because it is built around conversion and structure, not just low-level PDF text access

Tradeoff:
- `pdfplumber` is good for debugging and direct PDF text inspection
- but it is a lower-level tool and would need more custom logic for a reusable pipeline

### `Docling` over `LlamaParse`

Reason:
- I wanted a locally runnable open-source parsing layer for a prototype

Tradeoff:
- `LlamaParse` is strong, but introduces an external hosted parsing dependency

### `Docling` over OCR-only extraction

Reason:
- these PDFs already contain useful extractable text
- OCR-only would add unnecessary error risk where native extraction is already available

Tradeoff:
- OCR-only can help on scanned documents, but it is not the best default for mixed-quality PDFs

### `Gemini` over parser-only extraction

Reason:
- the assignment needs more than text extraction
- it also needs:
  - cross-page correction resolution
  - confidence assignment
  - consistent schema shaping

Tradeoff:
- an LLM introduces some output variability
- but it greatly speeds up prototyping for ambiguous structure

### Why `gemini-3.5-flash`

Reason:
- it gave the best results in my testing for:
  - preserving table structure
  - handling later corrections
  - distinguishing source evidence from resolved values

Tradeoff:
- lighter models were cheaper and faster, but less consistent on structural interpretation

## Core Rules

### Correction handling

If a later page explicitly corrects an earlier value, the top-level resolved field uses the corrected value.

### Original table preservation

Tables remain as originally shown in the document. Later changes are stored separately in `corrected_values`.

### Sign handling

Potentially meaningful numeric formatting is preserved as shown rather than normalized too early.

### Confidence handling

Every top-level field includes:
- `source_page`
- `confidence`
- `reason` when confidence is not high

