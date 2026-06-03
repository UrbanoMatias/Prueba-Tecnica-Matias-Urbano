"""
Noise removal stage (A.3).

Removes content that carries no support meaning (PDF page markers, hyphenation
artifacts) and converts Markdown markup to plain text. Conservative by design:
lines holding error codes, HTTP codes, or section headers are never dropped.

JSON documents are passed through unchanged (structure handled during chunking).
"""

import re

from app.common.logging import get_logger
from app.models.document import RawDocument

logger = get_logger(__name__)

# "-- 1 of 4 --" style PDF page markers.
_PAGE_MARKER = re.compile(r"^\s*--\s*\d+\s+of\s+\d+\s*--\s*$", re.IGNORECASE)

# A line that is only a page number.
_LONE_PAGE_NUMBER = re.compile(r"^\s*\d{1,4}\s*$")

# Word split across a line break: "conexi-\nón" -> "conexión".
_HYPHEN_BREAK = re.compile(r"([a-záéíóúñ])-\n([a-záéíóúñ])", re.IGNORECASE)

# Leading Markdown heading markers (#, ##, ...).
_MD_HEADING = re.compile(r"^#{1,6}\s+", re.MULTILINE)

# Markdown unordered list bullets at line start.
_MD_BULLET = re.compile(r"^\s*[-*+]\s+", re.MULTILINE)

# Inline emphasis markers around words.
_MD_EMPHASIS = re.compile(r"(\*\*|\*|__|_)(.+?)\1")

# Tokens that protect a line from removal.
_PROTECTED = re.compile(r"(ERR-|\b\d{3}\b|error|caus|soluci|mensaje)", re.IGNORECASE)


def _is_noise_line(line: str) -> bool:
    """Return True when a line is safe-to-remove boilerplate."""
    if _PROTECTED.search(line):
        return False
    return bool(_PAGE_MARKER.match(line) or _LONE_PAGE_NUMBER.match(line))


def _join_hyphenated_words(text: str) -> str:
    """Merge words split by a hyphen at end of line."""
    return _HYPHEN_BREAK.sub(r"\1\2", text)


def _markdown_to_plain(text: str) -> str:
    """Strip decorative Markdown markup, keeping the textual content."""
    text = _MD_HEADING.sub("", text)
    text = _MD_BULLET.sub("", text)
    text = _MD_EMPHASIS.sub(r"\2", text)
    return text


def denoise_text(text: str, *, is_markdown: bool = False) -> str:
    """
    Remove boilerplate noise from a text string.

    Args:
        text: Normalized input text.
        is_markdown: Whether to strip Markdown markup.

    Returns:
        Denoised text.
    """
    text = _join_hyphenated_words(text)
    if is_markdown:
        text = _markdown_to_plain(text)

    kept = [line for line in text.split("\n") if not _is_noise_line(line)]
    return "\n".join(kept).strip()


def denoise_document(document: RawDocument) -> RawDocument | None:
    """
    Apply noise removal to a cleaned RawDocument.

    JSON content is returned unchanged. Empty results are dropped.

    Args:
        document: Cleaned raw document.

    Returns:
        Denoised RawDocument, or None if empty after processing.
    """
    content = document.content
    if not isinstance(content, str):
        return document

    denoised = denoise_text(content, is_markdown=document.format == "md")
    if not denoised.strip():
        logger.warning("Empty after denoising, skipping: %s", document.source_name)
        return None

    return RawDocument(
        source=document.source,
        format=document.format,
        content=denoised,
        loader_name=document.loader_name,
    )
