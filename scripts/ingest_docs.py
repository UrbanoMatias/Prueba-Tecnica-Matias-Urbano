#!/usr/bin/env python3
"""
CLI: ingest the documentation corpus into a JSONL chunk file.

Usage:
    python scripts/ingest_docs.py
    python scripts/ingest_docs.py --docs ./docs --out ./data/chunks.jsonl
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.common import configure_logging, get_logger
from app.common.exceptions import IngestionError
from app.config import get_settings
from app.ingestion import ingest
from app.storage import save_chunks

logger = get_logger(__name__)


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    settings = get_settings()
    parser = argparse.ArgumentParser(description="Ingest corpus documents into chunks.")
    parser.add_argument(
        "--docs",
        type=Path,
        default=settings.docs_dir,
        help="Corpus directory or single file (default: DOCS_DIR).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=settings.chunks_path,
        help="Output JSONL path (default: DATA_DIR/chunks.jsonl).",
    )
    return parser.parse_args()


def main() -> int:
    """Run ingestion and persist chunks; return process exit code."""
    settings = get_settings()
    configure_logging(settings.log_level)
    args = parse_args()

    try:
        chunks = ingest(args.docs)
    except IngestionError as error:
        logger.error("Ingestion failed: %s", error)
        return 1

    if not chunks:
        logger.error("No chunks produced from %s", args.docs)
        return 1

    settings.ensure_data_dir()
    save_chunks(chunks, args.out)

    formats: dict[str, int] = {}
    for chunk in chunks:
        formats[chunk.metadata.format] = formats.get(chunk.metadata.format, 0) + 1
    logger.info("Done. %d chunk(s) by format: %s", len(chunks), formats)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
