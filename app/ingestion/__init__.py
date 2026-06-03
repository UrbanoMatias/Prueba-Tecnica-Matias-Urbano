"""Document ingestion: load, clean, denoise, and chunk corpus files."""

from app.ingestion.chunking import build_canonical_text, chunk_document
from app.ingestion.clean import clean_document, clean_text
from app.ingestion.denoise import denoise_document, denoise_text
from app.ingestion.pipeline import ingest
from app.ingestion.registry import collect_files, load_document, load_from_path

__all__ = [
    "build_canonical_text",
    "chunk_document",
    "clean_document",
    "clean_text",
    "collect_files",
    "denoise_document",
    "denoise_text",
    "ingest",
    "load_document",
    "load_from_path",
]
