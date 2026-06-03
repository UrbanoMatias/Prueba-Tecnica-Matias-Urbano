#!/usr/bin/env python3
"""
Smoke test for normalization and denoising stages (A.2, A.3).

Run from project root: python scripts/verify_clean_denoise.py
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.common import configure_logging, get_logger
from app.config import get_settings
from app.ingestion import clean_document, denoise_document, load_from_path

logger = get_logger(__name__)


def main() -> int:
    """Load, clean, and denoise the corpus; print before/after stats."""
    configure_logging("INFO")
    settings = get_settings()

    documents = load_from_path(settings.docs_dir)
    if not documents:
        logger.error("No documents loaded.")
        return 1

    for doc in documents:
        cleaned = clean_document(doc)
        if cleaned is None:
            logger.warning("Dropped during cleaning: %s", doc.source_name)
            continue

        denoised = denoise_document(cleaned)
        if denoised is None:
            logger.warning("Dropped during denoising: %s", doc.source_name)
            continue

        if isinstance(denoised.content, str):
            preview = denoised.content.replace("\n", " / ")[:90]
            logger.info("[%s] %s -> %s", denoised.format, denoised.source_name, preview)
        else:
            logger.info(
                "[json] %s -> structure preserved (keys=%s)",
                denoised.source_name,
                list(denoised.content)[:5],
            )

    logger.info("Clean + denoise block OK.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
