"""
Reader registry: dispatch file loading by extension without modifying the core loop.
"""

from collections.abc import Callable, Iterator
from pathlib import Path

from app.common.exceptions import IngestionError
from app.common.logging import get_logger
from app.ingestion.loaders.json_loader import load_json_document
from app.ingestion.loaders.pdf_loader import load_pdf_document
from app.ingestion.loaders.text_loader import load_plain_text_document
from app.models.document import DocumentFormat, RawDocument

logger = get_logger(__name__)

ReaderFn = Callable[[Path], RawDocument]

SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({".txt", ".md", ".markdown", ".json", ".pdf"})


def _load_txt(path: Path) -> RawDocument:
    return load_plain_text_document(path, doc_format="txt", loader_name="txt")


def _load_md(path: Path) -> RawDocument:
    return load_plain_text_document(path, doc_format="md", loader_name="md")


def _load_fallback(path: Path) -> RawDocument:
    """Best-effort text read for unsupported extensions."""
    logger.warning(
        "Using fallback text loader for unsupported extension: %s",
        path.suffix or "(none)",
    )
    return load_plain_text_document(path, doc_format="unknown", loader_name="fallback")


READER_REGISTRY: dict[str, ReaderFn] = {
    ".txt": _load_txt,
    ".md": _load_md,
    ".markdown": _load_md,
    ".json": load_json_document,
    ".pdf": load_pdf_document,
}


def resolve_reader(path: Path) -> ReaderFn:
    """
    Return the reader function for a file extension.

    Falls back to plain-text loader for unknown extensions.
    """
    extension = path.suffix.lower()
    return READER_REGISTRY.get(extension, _load_fallback)


def collect_files(path: Path) -> list[Path]:
    """
    Collect ingestible files from a file or directory path.

    Args:
        path: Single file or directory (searched recursively).

    Returns:
        Sorted list of file paths.

    Raises:
        IngestionError: If the path does not exist.
    """
    resolved = path.resolve()
    if not resolved.exists():
        raise IngestionError(f"Path does not exist: {resolved}")

    if resolved.is_file():
        return [resolved]

    files = [
        p
        for p in resolved.rglob("*")
        if p.is_file() and not p.name.startswith(".")
    ]
    return sorted(files, key=lambda p: p.as_posix().lower())


def load_document(path: Path) -> RawDocument | None:
    """
    Load one file into a RawDocument.

    On failure, logs the error and returns None (pipeline continues).

    Args:
        path: Path to a corpus file.

    Returns:
        RawDocument or None if loading failed.
    """
    try:
        reader = resolve_reader(path)
        document = reader(path)
        if not document.content:
            logger.warning("Empty content after load, skipping: %s", path.name)
            return None
        if isinstance(document.content, str) and not document.content.strip():
            logger.warning("Whitespace-only content, skipping: %s", path.name)
            return None
        logger.info(
            "Loaded %s via %s (%s)",
            path.name,
            document.loader_name,
            document.format,
        )
        return document
    except Exception:
        logger.exception("Failed to load document: %s", path)
        return None


def load_from_path(path: Path) -> list[RawDocument]:
    """
    Load all documents under a file or directory path.

    Args:
        path: Corpus root (e.g. ./docs) or a single file.

    Returns:
        List of successfully loaded RawDocument instances.
    """
    files = collect_files(path)
    if not files:
        logger.warning("No files found under: %s", path)
        return []

    documents: list[RawDocument] = []
    for file_path in files:
        extension = file_path.suffix.lower()
        if extension not in SUPPORTED_EXTENSIONS:
            logger.info("Unsupported extension will use fallback: %s", file_path.name)

        loaded = load_document(file_path)
        if loaded is not None:
            documents.append(loaded)

    logger.info(
        "Loaded %d of %d file(s) from %s",
        len(documents),
        len(files),
        path,
    )
    return documents
