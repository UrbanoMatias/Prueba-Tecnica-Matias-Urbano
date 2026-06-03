"""
Domain models for raw documents loaded from the corpus.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

# JSON payloads stay as parsed objects; text formats use str.
RawContent = str | dict[str, Any]

DocumentFormat = Literal["txt", "md", "json", "pdf", "unknown"]


@dataclass(frozen=True, slots=True)
class RawDocument:
    """
    Normalized output of a format-specific loader before cleaning/chunking.

    Attributes:
        source: Absolute or project-relative path to the source file.
        format: Detected document format.
        content: Raw payload (plain text or parsed JSON object).
    """

    source: Path
    format: DocumentFormat
    content: RawContent
    loader_name: str = field(default="unknown")

    @property
    def source_name(self) -> str:
        """File name for logging and chunk metadata."""
        return self.source.name
