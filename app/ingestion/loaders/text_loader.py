"""
Load plain-text file formats (.txt, .md, and unknown extensions as fallback).
"""

from pathlib import Path

from app.models.document import DocumentFormat, RawDocument

TEXT_EXTENSIONS = {".txt", ".md", ".markdown"}


def read_text_file(path: Path) -> str:
    """
    Read file content as UTF-8 with replacement on invalid bytes.

    Args:
        path: Path to a text file.

    Returns:
        Decoded file content (may be empty).
    """
    return path.read_text(encoding="utf-8", errors="replace")


def load_plain_text_document(
    path: Path,
    *,
    doc_format: DocumentFormat,
    loader_name: str = "text",
) -> RawDocument:
    """
    Build a RawDocument from a plain-text file.

    Args:
        path: Resolved path to the source file.
        doc_format: Logical format label (txt, md, or unknown).
        loader_name: Registry key for traceability.

    Returns:
        RawDocument with string content.
    """
    content = read_text_file(path)
    return RawDocument(
        source=path.resolve(),
        format=doc_format,
        content=content,
        loader_name=loader_name,
    )
