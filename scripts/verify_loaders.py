#!/usr/bin/env python3
"""
Smoke test for ingestion block: registry and format loaders.

Run from project root: python scripts/verify_loaders.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.common import configure_logging, get_logger
from app.config import get_settings
from app.ingestion import load_from_path

logger = get_logger(__name__)


def main() -> int:
    """Load all files under docs/ and print a short summary."""
    configure_logging("INFO")
    settings = get_settings()

    if not settings.docs_dir.exists():
        logger.error("Docs directory missing: %s", settings.docs_dir)
        return 1

    documents = load_from_path(settings.docs_dir)
    if not documents:
        logger.error("No documents loaded from %s", settings.docs_dir)
        return 1

    for doc in documents:
        if doc.format == "json" and isinstance(doc.content, dict):
            keys = list(doc.content.keys())[:5]
            detail = f"dict keys={keys}"
        elif isinstance(doc.content, str):
            detail = f"chars={len(doc.content)}"
        else:
            detail = type(doc.content).__name__

        logger.info(
            "[%s] %s | loader=%s | %s",
            doc.format,
            doc.source_name,
            doc.loader_name,
            detail,
        )

    json_docs = [d for d in documents if d.format == "json"]
    if json_docs and isinstance(json_docs[0].content, dict):
        contenido = json_docs[0].content.get("contenido")
        if isinstance(contenido, list):
            logger.info(
                "JSON structure preserved: contenido has %d item(s)",
                len(contenido),
            )

    logger.info("Loaders block OK (%d documents).", len(documents))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
