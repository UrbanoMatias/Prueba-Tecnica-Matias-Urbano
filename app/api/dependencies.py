"""
API dependencies: shared SearchIndex instance loaded once at startup.
"""

from app.common.exceptions import IndexNotReadyError
from app.indexing import SearchIndex

_search_index: SearchIndex | None = None


def set_search_index(index: SearchIndex | None) -> None:
    """Register the process-wide SearchIndex (called from app lifespan)."""
    global _search_index
    _search_index = index


def peek_search_index() -> SearchIndex | None:
    """Return the current index without raising (used by health checks)."""
    return _search_index


def get_search_index() -> SearchIndex:
    """
    FastAPI dependency that returns a ready SearchIndex.

    Raises:
        IndexNotReadyError: If the index is missing or not loaded (mapped to 503).
    """
    if _search_index is None or not _search_index.is_ready:
        raise IndexNotReadyError()
    return _search_index
