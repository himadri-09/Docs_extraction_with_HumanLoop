from __future__ import annotations

import logging
from typing import Any

import requests

from .config import BackendSettings


logger = logging.getLogger(__name__)


def auto_import_tasks(settings: BackendSettings, review_tasks: list[dict[str, Any]]) -> bool:
    if not review_tasks:
        logger.info("Label Studio import skipped: no review tasks generated.")
        return False

    if not settings.label_studio_url or not settings.label_studio_api_token or not settings.label_studio_project_id:
        logger.info("Label Studio import skipped: LABEL_STUDIO_URL/API_TOKEN/PROJECT_ID not fully configured.")
        return False

    url = f"{settings.label_studio_url.rstrip('/')}/api/projects/{settings.label_studio_project_id}/import"
    headers = {
        "Authorization": f"Token {settings.label_studio_api_token}",
        "Content-Type": "application/json",
    }

    response = requests.post(url, headers=headers, json=review_tasks, timeout=30)
    if response.ok:
        logger.info(
            "Label Studio import succeeded: project=%s tasks=%s",
            settings.label_studio_project_id,
            len(review_tasks),
        )
        return True

    logger.warning(
        "Label Studio import failed: status=%s body=%s",
        response.status_code,
        response.text,
    )
    return False
