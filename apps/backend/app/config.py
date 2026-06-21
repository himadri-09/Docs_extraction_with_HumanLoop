from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic import BaseModel


class BackendSettings(BaseModel):
    repo_root: Path
    storage_root: Path
    documents_dir: Path
    public_base_url: str
    label_studio_url: Optional[str] = None
    label_studio_api_token: Optional[str] = None
    label_studio_project_id: Optional[str] = None


def load_backend_settings() -> BackendSettings:
    load_dotenv()
    repo_root = Path(__file__).resolve().parents[3]
    storage_root = repo_root / "apps" / "backend" / "storage"
    settings = BackendSettings(
        repo_root=repo_root,
        storage_root=storage_root,
        documents_dir=storage_root / "documents",
        public_base_url=os.getenv("BACKEND_PUBLIC_BASE_URL", "http://localhost:8000"),
        label_studio_url=os.getenv("LABEL_STUDIO_URL"),
        label_studio_api_token=os.getenv("LABEL_STUDIO_API_TOKEN"),
        label_studio_project_id=os.getenv("LABEL_STUDIO_PROJECT_ID"),
    )
    settings.documents_dir.mkdir(parents=True, exist_ok=True)
    return settings
