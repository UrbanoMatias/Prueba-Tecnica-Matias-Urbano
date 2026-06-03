"""
API routes: semantic search endpoint and health probe.
"""

from fastapi import APIRouter, Depends

from app.api.dependencies import get_search_index, peek_search_index
from app.api.schemas import (
    ChunkResult,
    HealthResponse,
    SearchRequest,
    SearchResponse,
)
from app.common.logging import get_logger
from app.indexing import SearchIndex
from app.models.chunk import SearchHit

logger = get_logger(__name__)

router = APIRouter()


def _hit_to_result(hit: SearchHit) -> ChunkResult:
    """Map a domain SearchHit to the API response model."""
    meta = hit.chunk.metadata
    return ChunkResult(
        chunk_id=hit.chunk.chunk_id,
        score=round(hit.score, 4),
        dense_score=round(hit.dense_score, 4) if hit.dense_score is not None else None,
        sparse_score=round(hit.sparse_score, 4) if hit.sparse_score is not None else None,
        text=hit.chunk.text,
        source=meta.source,
        title=meta.title,
        error_id=meta.error_id,
        category=meta.category,
    )


@router.post(
    "/v1/search",
    response_model=SearchResponse,
    summary="Search documentation",
    description="Run hybrid (semantic + lexical) retrieval over the indexed corpus.",
    tags=["search"],
)
def search(
    request: SearchRequest,
    index: SearchIndex = Depends(get_search_index),
) -> SearchResponse:
    """Return ranked context chunks for the given query."""
    hits = index.search(request.query, top_k=request.top_k)
    results = [_hit_to_result(hit) for hit in hits]
    logger.info("Search query='%s' -> %d hit(s)", request.query, len(results))
    return SearchResponse(
        query=request.query,
        results=results,
        has_context=bool(results),
    )


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    description="Report whether the search index is loaded and ready.",
    tags=["health"],
)
def health() -> HealthResponse:
    """Lightweight readiness probe for n8n and operators."""
    index = peek_search_index()
    ready = index is not None and index.is_ready
    return HealthResponse(
        status="ok" if ready else "degraded",
        index_loaded=ready,
        chunk_count=index.size if index is not None else 0,
    )
