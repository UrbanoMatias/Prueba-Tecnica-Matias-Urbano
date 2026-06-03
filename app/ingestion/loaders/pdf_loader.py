"""
Extract text from PDF files using PyMuPDF.
"""

from pathlib import Path

import fitz

from app.models.document import RawDocument


def extract_pdf_text(path: Path) -> str:
    """
    Extract plain text from all pages of a PDF.

    Args:
        path: Path to a PDF file.

    Returns:
        Concatenated page text separated by newlines.

    Raises:
        FileNotFoundError: If the path does not exist.
        ValueError: If the PDF cannot be opened or has no extractable text.
    """
    if not path.is_file():
        raise FileNotFoundError(f"PDF not found: {path}")

    with fitz.open(path) as document:
        if document.page_count == 0:
            raise ValueError(f"PDF has no pages: {path}")

        parts: list[str] = []
        for page in document:
            page_text = page.get_text().strip()
            if page_text:
                parts.append(page_text)

        if not parts:
            raise ValueError(
                f"No extractable text in PDF (scanned/image-only?): {path}"
            )

        return "\n\n".join(parts)


def load_pdf_document(path: Path) -> RawDocument:
    """
    Build a RawDocument from PDF text extraction.

    Args:
        path: Path to a .pdf file.

    Returns:
        RawDocument with string content.
    """
    content = extract_pdf_text(path)
    return RawDocument(
        source=path.resolve(),
        format="pdf",
        content=content,
        loader_name="pdf",
    )
