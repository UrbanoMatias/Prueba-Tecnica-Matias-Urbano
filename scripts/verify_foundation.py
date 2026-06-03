#!/usr/bin/env python3
"""
Smoke test for foundation block: config, models, common.

Run from project root: python scripts/verify_foundation.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running without installing the package.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.common import configure_logging, get_logger
from app.config import get_settings
from app.models import Chunk, ChunkMetadata, RawDocument

logger = get_logger(__name__)


def main() -> int:
    """Verify imports and basic model construction."""
    configure_logging("INFO")
    settings = get_settings()

    logger.info("Project root: %s", PROJECT_ROOT)
    logger.info("Docs dir: %s (exists=%s)", settings.docs_dir, settings.docs_dir.exists())
    logger.info("Data dir: %s", settings.ensure_data_dir())

    sample = RawDocument(
        source=Path("docs/example.txt"),
        format="txt",
        content="Sample content",
        loader_name="text",
    )
    chunk = Chunk(
        chunk_id="example_0",
        text="Title: Example\nUser message: Sample",
        metadata=ChunkMetadata(
            source="example.txt",
            format="txt",
            title="Example",
            keywords=("sample",),
        ),
    )

    logger.info("RawDocument: %s", sample.source_name)
    logger.info("Chunk id: %s | keywords: %s", chunk.chunk_id, chunk.metadata.keyword_list())
    logger.info("Foundation block OK.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
