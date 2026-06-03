"""Embedding generation, indexing, and hybrid retrieval (Part 5)."""

from app.indexing.embeddings import embed_query, embed_texts
from app.indexing.search_index import SearchIndex

__all__ = [
    "SearchIndex",
    "embed_query",
    "embed_texts",
]
