# FinacPlus AI Extraction Pipeline

## Setup

Create and activate a virtual environment:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Environment

Copy `.env.example` to `.env` and set:

```bash
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-3.5-flash
GEMINI_FALLBACK_MODEL=gemini-3.1-flash-lite
GEMINI_MAX_RETRIES=3
GEMINI_TEMPERATURE=0
BACKEND_PUBLIC_BASE_URL=http://localhost:8000
LABEL_STUDIO_URL=http://localhost:8080
LABEL_STUDIO_API_TOKEN=your_label_studio_token
LABEL_STUDIO_PROJECT_ID=your_project_id
```

## Run

Run all PDFs in `fixtures/`:

```bash
PYTHONPATH=src python -m finacplus_ai.main fixtures
```

Run a single PDF:

```bash
PYTHONPATH=src python -m finacplus_ai.main fixtures/loan_doc.pdf
```

Write output to a specific directory:

```bash
PYTHONPATH=src python -m finacplus_ai.main fixtures --output-dir outputs/final_json
```

## Backend / Review App

Run the backend and minimal frontend:

```bash
PYTHONPATH=src uvicorn apps.backend.app.main:app --reload
```

Open:

```text
http://localhost:8000/app/
```

The frontend is served by the backend. It lets you:
- upload a PDF
- run the pipeline
- inspect extraction JSON and review tasks

The backend:
- stores each uploaded document under `apps/backend/storage/documents/<document_id>/`
- serves source PDFs and review images for Label Studio
- auto-imports review tasks into Label Studio when the Label Studio env vars are configured
- receives reviewer feedback through the Label Studio webhook endpoint at `POST /api/webhooks/label-studio`

Configure this webhook URL in Label Studio:

```text
http://localhost:8000/api/webhooks/label-studio
```

## Output

- `outputs/final_json/`: final extraction JSON
- `outputs/parsed/`: parser-side extracted evidence
- `outputs/reviews/`: low-confidence review payload
- `apps/backend/storage/documents/`: backend-managed document folders for the local review flow

## Project Files

- `fixtures/`: input PDFs
- `src/finacplus_ai/main.py`: entrypoint
- `src/finacplus_ai/pipeline.py`: pipeline orchestration
- `src/finacplus_ai/extractors/docling_extractor.py`: document parsing
- `src/finacplus_ai/reasoning/gemini_client.py`: Gemini reasoning layer
- `src/finacplus_ai/schemas.py`: output schema
- `apps/backend/`: backend API and review asset serving
- `apps/frontend/`: minimal upload/status UI
- `docs/part1_notes.md`: Part 1 design notes
- `docs/part2_design.md`: Part 2 design doc
