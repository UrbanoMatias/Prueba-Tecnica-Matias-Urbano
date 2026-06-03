#!/usr/bin/env python3
"""
CLI: build the hybrid search index from ingested chunks.

Reads data/chunks.jsonl (produced by ingest_docs.py), generates embeddings,
fits the TF-IDF model, and persists all index artifacts to the data directory.

Usage:
    python scripts/build_index.py
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.common import configure_logging, get_logger
from app.common.exceptions import AppError
from app.config import get_settings
from app.indexing import SearchIndex
from app.storage import load_chunks

logger = get_logger(__name__)


def main() -> int:
    """Build and persist the search index; return process exit code."""
    settings = get_settings()
    configure_logging(settings.log_level)

    if not settings.chunks_path.is_file():
        logger.error(
            "Chunks file not found: %s. Run 'python scripts/ingest_docs.py' first.",
            settings.chunks_path,
        )
        return 1

    try:
        chunks = load_chunks(settings.chunks_path)
        index = SearchIndex(settings)
        index.build(chunks)
        index.save()
    except AppError as error:
        logger.error("Index build failed: %s", error)
        return 1

    logger.info("Index ready: %d chunk(s) at %s", index.size, settings.data_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
