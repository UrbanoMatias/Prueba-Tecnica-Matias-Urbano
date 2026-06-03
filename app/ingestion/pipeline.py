"""
Ingestion orchestrator (Part 1).

Runs the full corpus pipeline: load -> clean -> chunk. Noise removal is applied
within the chunker per format, so structural signals (Markdown headings) survive.
"""

from pathlib import Path

from app.common.logging import get_logger
from app.ingestion.chunking import chunk_document
from app.ingestion.clean import clean_document
from app.ingestion.registry import load_from_path
from app.models.chunk import Chunk

logger = get_logger(__name__)


def ingest(path: Path) -> list[Chunk]:
    """
    Ingest a corpus path into a flat list of chunks.

    Args:
        path: Directory (searched recursively) or a single file.

    Returns:
        List of Chunk objects ready for indexing.
    """
    raw_documents = load_from_path(path)
    if not raw_documents:
        logger.warning("No documents to ingest from %s", path)
        return []

    chunks: list[Chunk] = []
    for document in raw_documents:
        cleaned = clean_document(document)
        if cleaned is None:
            continue
        chunks.extend(chunk_document(cleaned))

    logger.info("Ingestion complete: %d chunk(s) from %s", len(chunks), path)
    return chunks
