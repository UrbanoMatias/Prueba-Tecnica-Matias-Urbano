"""
Domain models for ingestion chunks and search results.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class ChunkMetadata:
    """
    Structured metadata attached to each ingest chunk.

    Used for hybrid keyword search, citations, and traceability.
    """

    source: str
    format: str
    error_id: str | None = None
    category: str | None = None
    title: str | None = None
    keywords: tuple[str, ...] = field(default_factory=tuple)
    chunk_index: int = 0

    def keyword_list(self) -> list[str]:
        """Return keywords as a mutable list for serializers."""
        return list(self.keywords)


@dataclass(frozen=True, slots=True)
class Chunk:
    """
    A single retrievable unit produced by the ingestion pipeline.

    Attributes:
        chunk_id: Stable identifier (source + error id + sub-chunk index).
        text: Canonical plain-text representation for embedding.
        metadata: Provenance and taxonomy fields.
    """

    chunk_id: str
    text: str
    metadata: ChunkMetadata


@dataclass(frozen=True, slots=True)
class SearchHit:
    """One ranked chunk returned by SearchIndex.search()."""

    chunk: Chunk
    score: float
    dense_score: float | None = None
    sparse_score: float | None = None
