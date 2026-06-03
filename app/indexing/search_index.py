"""
Hybrid search index (Part 5).

Holds chunk embeddings plus a TF-IDF model and ranks chunks for a query by
fusing dense (semantic) and sparse (lexical) similarity. Persists to and loads
from the data directory so the API starts without recomputing embeddings.
"""

from __future__ import annotations

import json
import pickle
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from app.common.exceptions import IndexNotReadyError
from app.common.logging import get_logger
from app.config import Settings, get_settings
from app.indexing.embeddings import embed_query, embed_texts
from app.indexing.hybrid import build_tfidf, sparse_scores
from app.models.chunk import Chunk, SearchHit
from app.storage import load_chunks, save_chunks

logger = get_logger(__name__)


class SearchIndex:
    """In-memory hybrid index over ingest chunks."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._chunks: list[Chunk] = []
        self._embeddings: np.ndarray | None = None
        self._vectorizer = None
        self._tfidf_matrix = None

    @property
    def is_ready(self) -> bool:
        """True when chunks and embeddings are loaded and aligned."""
        return (
            bool(self._chunks)
            and self._embeddings is not None
            and self._embeddings.shape[0] == len(self._chunks)
        )

    @property
    def size(self) -> int:
        """Number of indexed chunks."""
        return len(self._chunks)

    # ------------------------------------------------------------------ #
    # Build / persist
    # ------------------------------------------------------------------ #
    def build(self, chunks: list[Chunk]) -> None:
        """
        Build the index from chunks: embeddings + TF-IDF.

        Args:
            chunks: Ingest chunks to index.

        Raises:
            IndexNotReadyError: If no chunks are provided.
        """
        if not chunks:
            raise IndexNotReadyError("Cannot build index from zero chunks.")

        texts = [chunk.text for chunk in chunks]
        logger.info("Building index for %d chunk(s)", len(chunks))

        self._chunks = chunks
        self._embeddings = embed_texts(texts)
        self._vectorizer, self._tfidf_matrix = build_tfidf(texts)
        logger.info("Index built: dim=%d", self._embeddings.shape[1])

    def save(self, data_dir: Path | None = None) -> None:
        """Persist chunks, embeddings, TF-IDF vectorizer, and metadata."""
        if not self.is_ready or self._vectorizer is None:
            raise IndexNotReadyError("Index is not built; nothing to save.")

        settings = self._settings
        settings.ensure_data_dir()

        save_chunks(self._chunks, settings.chunks_path)
        np.save(settings.embeddings_path, self._embeddings)
        with settings.tfidf_path.open("wb") as handle:
            pickle.dump(self._vectorizer, handle)

        meta = {
            "embedding_model": settings.embedding_model,
            "dimension": int(self._embeddings.shape[1]),
            "chunk_count": len(self._chunks),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        settings.index_meta_path.write_text(
            json.dumps(meta, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        logger.info("Index saved to %s", settings.data_dir)

    def load(self, data_dir: Path | None = None) -> None:
        """
        Load a persisted index from disk.

        Raises:
            IndexNotReadyError: If required artifacts are missing.
        """
        settings = self._settings
        required = [settings.chunks_path, settings.embeddings_path, settings.tfidf_path]
        missing = [str(p) for p in required if not p.is_file()]
        if missing:
            raise IndexNotReadyError(
                f"Missing index artifacts: {', '.join(missing)}. Run build_index first."
            )

        self._chunks = load_chunks(settings.chunks_path)
        self._embeddings = np.load(settings.embeddings_path)
        with settings.tfidf_path.open("rb") as handle:
            self._vectorizer = pickle.load(handle)
        self._tfidf_matrix = self._vectorizer.transform([c.text for c in self._chunks])

        if not self.is_ready:
            raise IndexNotReadyError("Loaded index is inconsistent (chunk/embedding mismatch).")
        logger.info("Index loaded: %d chunk(s)", len(self._chunks))

    # ------------------------------------------------------------------ #
    # Search
    # ------------------------------------------------------------------ #
    def search(
        self,
        query: str,
        top_k: int | None = None,
        min_score: float | None = None,
    ) -> list[SearchHit]:
        """
        Retrieve the most relevant chunks for a query using hybrid scoring.

        Args:
            query: User query.
            top_k: Max results (defaults to settings.default_top_k).
            min_score: Minimum fused score to keep (defaults to settings.min_score).

        Returns:
            Ranked list of SearchHit (possibly empty if nothing passes the threshold).

        Raises:
            IndexNotReadyError: If the index is not ready.
        """
        if not self.is_ready or self._vectorizer is None:
            raise IndexNotReadyError("Search index is not ready.")

        settings = self._settings
        k = top_k or settings.default_top_k
        threshold = settings.min_score if min_score is None else min_score
        alpha = settings.hybrid_alpha

        query_vector = embed_query(query).reshape(1, -1)
        dense = cosine_similarity(query_vector, self._embeddings)[0]
        sparse = sparse_scores(self._vectorizer, self._tfidf_matrix, query)
        fused = alpha * dense + (1.0 - alpha) * sparse

        ranked = np.argsort(fused)[::-1]
        hits: list[SearchHit] = []
        for idx in ranked[:k]:
            score = float(fused[idx])
            if score < threshold:
                continue
            hits.append(
                SearchHit(
                    chunk=self._chunks[idx],
                    score=score,
                    dense_score=float(dense[idx]),
                    sparse_score=float(sparse[idx]),
                )
            )
        return hits
