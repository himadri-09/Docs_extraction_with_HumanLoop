from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field


class Settings(BaseModel):
    gemini_api_key: Optional[str] = Field(default=None, alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-3.5-flash", alias="GEMINI_MODEL")
    gemini_fallback_model: str = Field(
        default="gemini-3.1-flash-lite",
        alias="GEMINI_FALLBACK_MODEL",
    )
    gemini_max_retries: int = Field(default=3, alias="GEMINI_MAX_RETRIES")
    gemini_temperature: float = Field(default=0.0, alias="GEMINI_TEMPERATURE")
    output_dir: Path = Path("outputs")


def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        GEMINI_API_KEY=os.getenv("GEMINI_API_KEY"),
        GEMINI_MODEL=os.getenv("GEMINI_MODEL", "gemini-3.5-flash"),
        GEMINI_FALLBACK_MODEL=os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.1-flash-lite"),
        GEMINI_MAX_RETRIES=int(os.getenv("GEMINI_MAX_RETRIES", "3")),
        GEMINI_TEMPERATURE=float(os.getenv("GEMINI_TEMPERATURE", "0")),
    )
