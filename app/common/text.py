"""
Shared text utilities used by cleaning and denoising stages.

Kept format-agnostic: no business rules about error cards live here.
"""

import re
import unicodedata

# Control chars to drop, keeping tab (\t) and newline (\n).
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

# Horizontal whitespace runs (spaces/tabs), excluding newlines.
_INLINE_WS = re.compile(r"[^\S\n]+")

# Three or more consecutive newlines collapse to a paragraph break.
_EXTRA_NEWLINES = re.compile(r"\n{3,}")


def normalize_unicode(text: str) -> str:
    """Apply Unicode NFC normalization."""
    return unicodedata.normalize("NFC", text)


def strip_control_chars(text: str) -> str:
    """Remove non-printable control characters, preserving \\t and \\n."""
    return _CONTROL_CHARS.sub("", text)


def normalize_whitespace(text: str) -> str:
    """
    Normalize line endings and whitespace without merging distinct lines.

    - CRLF/CR to LF
    - collapse inline whitespace runs to a single space
    - trim trailing spaces per line
    - collapse 3+ blank lines to 2
    - strip leading/trailing whitespace of the whole text
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [_INLINE_WS.sub(" ", line).rstrip() for line in text.split("\n")]
    collapsed = "\n".join(lines)
    collapsed = _EXTRA_NEWLINES.sub("\n\n", collapsed)
    return collapsed.strip()
