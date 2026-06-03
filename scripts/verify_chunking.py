#!/usr/bin/env python3
"""
Smoke test for the full ingestion pipeline (load -> clean -> chunk).

Run from project root: python scripts/verify_chunking.py
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.common import configure_logging, get_logger
from app.config import get_settings
from app.ingestion import ingest

logger = get_logger(__name__)


def main() -> int:
    """Ingest docs/ and print one chunk per format for inspection."""
    configure_logging("INFO")
    settings = get_settings()

    chunks = ingest(settings.docs_dir)
    if not chunks:
        logger.error("No chunks produced.")
        return 1

    by_format: dict[str, int] = {}
    for chunk in chunks:
        by_format[chunk.metadata.format] = by_format.get(chunk.metadata.format, 0) + 1

    logger.info("Total chunks: %d | by format: %s", len(chunks), by_format)

    seen: set[str] = set()
    for chunk in chunks:
        fmt = chunk.metadata.format
        if fmt in seen:
            continue
        seen.add(fmt)
        logger.info("=" * 70)
        logger.info("Sample [%s] chunk_id=%s", fmt, chunk.chunk_id)
        logger.info("keywords=%s", chunk.metadata.keyword_list())
        for line in chunk.text.split("\n"):
            logger.info("  %s", line)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
