"""
OpenAI embeddings client wrapper.

Batches requests, retries transient failures with backoff, and returns a dense
float32 matrix. Raises EmbeddingError on unrecoverable failures.
"""

from __future__ import annotations

import time

import numpy as np
from openai import APITimeoutError, OpenAI, RateLimitError

from app.common.exceptions import EmbeddingError
from app.common.logging import get_logger
from app.config import get_settings

logger = get_logger(__name__)

_DEFAULT_BATCH_SIZE = 64
_MAX_RETRIES = 2
_BACKOFF_SECONDS = 2.0

_client: OpenAI | None = None


def _get_client() -> OpenAI:
    """Return a cached OpenAI client, validating the API key."""
    global _client
    if _client is None:
        settings = get_settings()
        if not settings.openai_api_key:
            raise EmbeddingError("OPENAI_API_KEY is not configured.")
        _client = OpenAI(
            api_key=settings.openai_api_key,
            timeout=settings.embedding_timeout,
        )
    return _client


def _embed_batch(texts: list[str], model: str) -> list[list[float]]:
    """Embed one batch with bounded retries on transient errors."""
    client = _get_client()
    last_error: Exception | None = None

    for attempt in range(_MAX_RETRIES + 1):
        try:
            response = client.embeddings.create(model=model, input=texts)
            return [item.embedding for item in response.data]
        except (RateLimitError, APITimeoutError) as error:
            last_error = error
            wait = _BACKOFF_SECONDS * (attempt + 1)
            logger.warning(
                "Embedding transient error (attempt %d/%d): %s; retrying in %.1fs",
                attempt + 1,
                _MAX_RETRIES + 1,
                type(error).__name__,
                wait,
            )
            time.sleep(wait)
        except Exception as error:  # noqa: BLE001 - surface as domain error
            raise EmbeddingError(f"OpenAI embedding request failed: {error}") from error

    raise EmbeddingError(f"Embedding failed after retries: {last_error}")


def embed_texts(texts: list[str], *, batch_size: int = _DEFAULT_BATCH_SIZE) -> np.ndarray:
    """
    Embed a list of texts into a dense matrix.

    Args:
        texts: Input strings.
        batch_size: Number of texts per API call.

    Returns:
        Array of shape (len(texts), embedding_dim), dtype float32.

    Raises:
        EmbeddingError: If input is empty or the API fails.
    """
    if not texts:
        raise EmbeddingError("Cannot embed an empty list of texts.")

    settings = get_settings()
    model = settings.embedding_model

    vectors: list[list[float]] = []
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        vectors.extend(_embed_batch(batch, model))
        logger.info("Embedded %d/%d texts", min(start + batch_size, len(texts)), len(texts))

    return np.asarray(vectors, dtype=np.float32)


def embed_query(text: str) -> np.ndarray:
    """
    Embed a single query string.

    Args:
        text: Query text.

    Returns:
        1-D array of shape (embedding_dim,), dtype float32.
    """
    if not text or not text.strip():
        raise EmbeddingError("Cannot embed an empty query.")
    return embed_texts([text])[0]
