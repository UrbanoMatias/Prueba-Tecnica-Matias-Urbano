"""
Text normalization stage (A.2).

Repairs encoding artifacts and standardizes text without removing meaningful
content. JSON documents are cleaned recursively, preserving their structure.
"""

from typing import Any

import ftfy

from app.common.logging import get_logger
from app.common.text import (
    normalize_unicode,
    normalize_whitespace,
    strip_control_chars,
)
from app.models.document import RawDocument

logger = get_logger(__name__)


def clean_text(text: str) -> str:
    """
    Run the deterministic normalization pipeline on a single string.

    Order: mojibake repair (ftfy) -> NFC -> control chars -> whitespace.

    Args:
        text: Raw input string.

    Returns:
        Normalized string (may be empty).
    """
    if not text:
        return ""
    repaired = ftfy.fix_text(text)
    repaired = normalize_unicode(repaired)
    repaired = strip_control_chars(repaired)
    return normalize_whitespace(repaired)


def _clean_json_value(value: Any) -> Any:
    """Recursively clean string values inside a parsed JSON structure."""
    if isinstance(value, str):
        return clean_text(value)
    if isinstance(value, list):
        return [_clean_json_value(item) for item in value]
    if isinstance(value, dict):
        return {key: _clean_json_value(item) for key, item in value.items()}
    return value


def clean_document(document: RawDocument) -> RawDocument | None:
    """
    Normalize a RawDocument's content in place-equivalent (returns new instance).

    Args:
        document: Loaded raw document.

    Returns:
        Cleaned RawDocument, or None if the result is empty.
    """
    content = document.content

    if isinstance(content, str):
        cleaned = clean_text(content)
        if not cleaned.strip():
            logger.warning("Empty after cleaning, skipping: %s", document.source_name)
            return None
        return RawDocument(
            source=document.source,
            format=document.format,
            content=cleaned,
            loader_name=document.loader_name,
        )

    cleaned_structure = _clean_json_value(content)
    return RawDocument(
        source=document.source,
        format=document.format,
        content=cleaned_structure,
        loader_name=document.loader_name,
    )
