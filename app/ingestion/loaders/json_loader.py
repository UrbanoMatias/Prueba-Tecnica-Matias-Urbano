"""
Load JSON documentation while preserving parsed structure.
"""

import json
from pathlib import Path
from typing import Any

from app.models.document import RawDocument


def load_json_document(path: Path) -> RawDocument:
    """
    Parse a JSON file into a Python object (typically dict).

    Args:
        path: Path to a .json file.

    Returns:
        RawDocument with dict (or list) content, not a flattened string.

    Raises:
        json.JSONDecodeError: If the file is not valid JSON.
    """
    raw = path.read_text(encoding="utf-8", errors="replace")
    content: dict[str, Any] | list[Any] = json.loads(raw)
    return RawDocument(
        source=path.resolve(),
        format="json",
        content=content,
        loader_name="json",
    )
