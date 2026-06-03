"""
Domain-specific exceptions mapped to HTTP responses in the API layer.
"""


class AppError(Exception):
    """Base exception for application domain errors."""

    def __init__(self, message: str, *, code: str = "app_error") -> None:
        self.code = code
        super().__init__(message)


class IndexNotReadyError(AppError):
    """Raised when search is requested before the index is built or loaded."""

    def __init__(self, message: str = "Search index is not ready. Run build_index first.") -> None:
        super().__init__(message, code="index_not_ready")


class EmbeddingError(AppError):
    """Raised when OpenAI embedding generation fails after retries."""

    def __init__(self, message: str = "Failed to generate embeddings.") -> None:
        super().__init__(message, code="embedding_failed")


class IngestionError(AppError):
    """Raised for fatal ingestion misconfiguration (e.g. missing docs directory)."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="ingestion_error")
