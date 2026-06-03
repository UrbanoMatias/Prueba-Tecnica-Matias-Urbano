"""
Pydantic request/response models for the search API.

These models drive both validation and the auto-generated OpenAPI/Swagger docs.
"""

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    """Search request payload."""

    query: str = Field(
        ...,
        min_length=1,
        description="User question to search the documentation for.",
        examples=["El sistema devuelve error de conexión con la base de datos"],
    )
    top_k: int | None = Field(
        default=None,
        ge=1,
        le=20,
        description="Maximum number of chunks to return (defaults to server config).",
    )


class ChunkResult(BaseModel):
    """A single retrieved chunk with its scores and metadata."""

    chunk_id: str = Field(..., description="Stable chunk identifier.")
    score: float = Field(..., description="Fused hybrid relevance score.")
    dense_score: float | None = Field(default=None, description="Semantic (embedding) score.")
    sparse_score: float | None = Field(default=None, description="Lexical (TF-IDF) score.")
    text: str = Field(..., description="Canonical chunk text used as LLM context.")
    source: str = Field(..., description="Source document file name.")
    title: str | None = Field(default=None, description="Error card title, if available.")
    error_id: str | None = Field(default=None, description="Error code, if available.")
    category: str | None = Field(default=None, description="Error category, if available.")


class SearchResponse(BaseModel):
    """Search response with ranked context chunks."""

    query: str = Field(..., description="Echoed query.")
    results: list[ChunkResult] = Field(
        default_factory=list,
        description="Ranked chunks above the score threshold (empty if none).",
    )
    has_context: bool = Field(
        ...,
        description="True when at least one relevant chunk was found.",
    )


class HealthResponse(BaseModel):
    """Health probe response."""

    status: str = Field(..., description="'ok' when index is loaded, else 'degraded'.")
    index_loaded: bool = Field(..., description="Whether the search index is ready.")
    chunk_count: int = Field(..., description="Number of indexed chunks.")


class ErrorResponse(BaseModel):
    """Uniform error envelope."""

    success: bool = Field(default=False, description="Always false for errors.")
    error: str = Field(..., description="Machine-readable error code.")
    message: str = Field(..., description="Human-readable message (Spanish).")
