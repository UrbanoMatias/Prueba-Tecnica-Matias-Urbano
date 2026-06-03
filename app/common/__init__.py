"""Cross-cutting utilities and shared exceptions."""

from app.common.exceptions import (
    AppError,
    EmbeddingError,
    IndexNotReadyError,
    IngestionError,
)
from app.common.logging import configure_logging, get_logger
from app.common.text import (
    normalize_unicode,
    normalize_whitespace,
    strip_control_chars,
)

__all__ = [
    "AppError",
    "EmbeddingError",
    "IndexNotReadyError",
    "IngestionError",
    "configure_logging",
    "get_logger",
    "normalize_unicode",
    "normalize_whitespace",
    "strip_control_chars",
]
