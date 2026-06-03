"""
Chunk persistence (data layer).

Serializes chunks to JSONL so ingestion and indexing stay decoupled: ingestion
writes the corpus once, indexing reads it to build embeddings. Depends only on
domain models.
"""

import json
from pathlib import Path

from app.common.logging import get_logger
from app.models.chunk import Chunk, ChunkMetadata

logger = get_logger(__name__)


def chunk_to_dict(chunk: Chunk) -> dict:
    """Serialize a Chunk to a JSON-safe dictionary."""
    meta = chunk.metadata
    return {
        "chunk_id": chunk.chunk_id,
        "text": chunk.text,
        "metadata": {
            "source": meta.source,
            "format": meta.format,
            "error_id": meta.error_id,
            "category": meta.category,
            "title": meta.title,
            "keywords": meta.keyword_list(),
            "chunk_index": meta.chunk_index,
        },
    }


def chunk_from_dict(payload: dict) -> Chunk:
    """Deserialize a Chunk from a dictionary produced by chunk_to_dict."""
    meta = payload.get("metadata", {})
    metadata = ChunkMetadata(
        source=meta.get("source", ""),
        format=meta.get("format", "unknown"),
        error_id=meta.get("error_id"),
        category=meta.get("category"),
        title=meta.get("title"),
        keywords=tuple(meta.get("keywords", [])),
        chunk_index=int(meta.get("chunk_index", 0)),
    )
    return Chunk(
        chunk_id=payload["chunk_id"],
        text=payload["text"],
        metadata=metadata,
    )


def save_chunks(chunks: list[Chunk], path: Path) -> None:
    """
    Write chunks to a JSONL file (one chunk per line, UTF-8).

    Args:
        chunks: Chunks to persist.
        path: Destination file path (parent created if missing).
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for chunk in chunks:
            handle.write(json.dumps(chunk_to_dict(chunk), ensure_ascii=False))
            handle.write("\n")
    logger.info("Saved %d chunk(s) to %s", len(chunks), path)


def load_chunks(path: Path) -> list[Chunk]:
    """
    Read chunks from a JSONL file.

    Args:
        path: Source JSONL file.

    Returns:
        List of Chunk objects.

    Raises:
        FileNotFoundError: If the file does not exist.
    """
    if not path.is_file():
        raise FileNotFoundError(f"Chunks file not found: {path}")

    chunks: list[Chunk] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                chunks.append(chunk_from_dict(json.loads(line)))
            except (json.JSONDecodeError, KeyError):
                logger.warning("Skipping malformed chunk at line %d in %s", line_number, path)
    logger.info("Loaded %d chunk(s) from %s", len(chunks), path)
    return chunks
