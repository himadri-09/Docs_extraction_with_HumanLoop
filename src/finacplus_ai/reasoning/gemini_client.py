from __future__ import annotations

import json
import logging

from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from ..config import Settings
from ..schemas import DocumentExtraction
from ..types import CandidateDocument
from .prompts import SYSTEM_PROMPT


logger = logging.getLogger(__name__)


class GeminiReasoner:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = genai.Client(api_key=settings.gemini_api_key) if settings.gemini_api_key else None

    def extract(self, candidate: CandidateDocument) -> DocumentExtraction:
        if self.client is None:
            raise ValueError("GEMINI_API_KEY is required to produce final extraction JSON.")

        prompt = self._build_prompt(candidate)
        response = self._generate_with_retry_and_fallback(prompt)
        text = response.text or "{}"
        return DocumentExtraction.model_validate(json.loads(text))

    def _build_prompt(self, candidate: CandidateDocument) -> str:
        page_blocks = []
        for page in candidate.pages:
            page_blocks.append(f"Page {page.page_number}:\n{page.text}")
        return f"{SYSTEM_PROMPT}\n\nEvidence:\n\n" + "\n\n".join(page_blocks)

    def _generate_with_retry_and_fallback(self, prompt: str):
        primary_error = None
        for attempt in range(1, self.settings.gemini_max_retries + 1):
            try:
                logger.info(
                    "Reasoning model: %s (attempt %s/%s)",
                    self.settings.gemini_model,
                    attempt,
                    self.settings.gemini_max_retries,
                )
                return self._generate(prompt, self.settings.gemini_model)
            except Exception as exc:  # pragma: no cover
                if not _is_transient_model_error(exc):
                    raise
                primary_error = exc
                logger.warning("Primary model temporary failure: %s", exc)

        logger.info("Switching to fallback model: %s", self.settings.gemini_fallback_model)
        return self._generate(prompt, self.settings.gemini_fallback_model)

    def _generate(self, prompt: str, model_name: str):
        return self.client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=self.settings.gemini_temperature,
                response_mime_type="application/json",
                response_schema=DocumentExtraction,
            ),
        )


def _is_transient_model_error(exc: Exception) -> bool:
    if isinstance(exc, (genai_errors.ServerError, genai_errors.ClientError)):
        status_code = getattr(exc, "status_code", None)
        if status_code in {429, 500, 503, 504}:
            return True
    message = str(exc).upper()
    return "UNAVAILABLE" in message or "HIGH DEMAND" in message or "RATE" in message
