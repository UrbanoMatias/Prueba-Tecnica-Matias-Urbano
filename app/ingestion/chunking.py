"""
Chunking stage (A.4).

Format-aware parsers turn each cleaned document into one or more "error cards",
then render a homogeneous canonical text plus rich metadata. Cards exceeding a
token budget are split with overlap while repeating the title for context.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from app.common.logging import get_logger
from app.ingestion.denoise import denoise_text
from app.models.chunk import Chunk, ChunkMetadata
from app.models.document import RawDocument

logger = get_logger(__name__)

MAX_CHUNK_TOKENS = 800
OVERLAP_TOKENS = 100

# Numbered card header, e.g. "3.2 Error: ..." or "4.3 No se guardan...".
_CARD_HEADER = re.compile(r"^\s*(\d+\.\d+)\s+(.*\S)\s*$")

# Leading bullet / list markers to strip from a line.
_BULLET = re.compile(r"^\s*(?:[\u2022\-*+]|\d+\.)\s+")

# A line that contains only bullet/punctuation characters (no real content).
_BULLET_ONLY = re.compile(r"^[\u2022\-*+\s]+$")

# Markdown heading and emphasis (used by the markdown parser).
_MD_H1 = re.compile(r"^#\s+(.*\S)\s*$")
_MD_H2 = re.compile(r"^#{2,6}\s+(.*\S)\s*$")

_CAUSE_LABELS = {
    "posibles causas",
    "causas posibles",
    "verificaciones basicas",
}
_SOLUTION_LABELS = {
    "acciones recomendadas",
    "accion recomendada",
    "solucion",
    "solucion recomendada",
}
_MESSAGE_LABELS = {
    "mensaje mostrado",
    "mensaje mostrado al usuario",
}

_encoder: Any = None


@dataclass(slots=True)
class ParsedCard:
    """Intermediate structured representation of a single support card."""

    title: str | None = None
    category: str | None = None
    code: str | None = None
    user_message: str | None = None
    causes: list[str] = field(default_factory=list)
    solution: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    extra_body: str | None = None

    def is_empty(self) -> bool:
        """True when the card carries no usable content."""
        return not any(
            [
                self.title,
                self.user_message,
                self.causes,
                self.solution,
                self.extra_body,
            ]
        )


def _count_tokens(text: str) -> int:
    """Count tokens with tiktoken (cl100k_base), loaded lazily."""
    global _encoder
    if _encoder is None:
        import tiktoken

        _encoder = tiktoken.get_encoding("cl100k_base")
    return len(_encoder.encode(text))


def _strip_bullet(line: str) -> str:
    """Remove a leading bullet or numbered-list marker from a line."""
    return _BULLET.sub("", line).strip()


def _is_bullet_only(value: str) -> bool:
    """True when a line carries no content beyond bullet/punctuation chars."""
    return not value or bool(_BULLET_ONLY.match(value))


def _normalize_label(line: str) -> str:
    """Lowercase, drop accents and trailing colon for label matching."""
    import unicodedata

    text = line.strip().rstrip(":").lower()
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


# --------------------------------------------------------------------------- #
# Canonical text
# --------------------------------------------------------------------------- #
def build_canonical_text(card: ParsedCard, source: str) -> str:
    """
    Render a ParsedCard into homogeneous labeled plain text for embedding.

    Empty fields are omitted. Source is always included for traceability.
    """
    lines: list[str] = []
    if card.title:
        lines.append(f"Title: {card.title}")
    if card.category:
        lines.append(f"Category: {card.category}")
    if card.code:
        lines.append(f"Code: {card.code}")
    if card.user_message:
        lines.append(f"User message: {card.user_message}")
    if card.causes:
        lines.append("Possible causes: " + "; ".join(card.causes))
    if card.solution:
        lines.append("Recommended solution: " + "; ".join(card.solution))
    if card.extra_body:
        lines.append(card.extra_body)
    if card.keywords:
        lines.append("Keywords: " + ", ".join(card.keywords))
    lines.append(f"Source: {source}")
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# JSON parser
# --------------------------------------------------------------------------- #
def _as_list(value: Any) -> list[str]:
    """Coerce a JSON value into a list of non-empty strings."""
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value).strip()
    return [text] if text else []


def _parse_json(content: dict[str, Any] | list[Any]) -> list[ParsedCard]:
    """Parse the support JSON schema (object with a `contenido` list)."""
    items: list[Any]
    if isinstance(content, dict):
        items = content.get("contenido") if isinstance(content.get("contenido"), list) else []
    elif isinstance(content, list):
        items = content
    else:
        items = []

    cards: list[ParsedCard] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        cards.append(
            ParsedCard(
                title=(str(item["titulo"]).strip() if item.get("titulo") else None),
                category=(str(item["categoria"]).strip() if item.get("categoria") else None),
                code=(str(item["id"]).strip() if item.get("id") else None),
                user_message=(
                    str(item["mensaje_usuario"]).strip() if item.get("mensaje_usuario") else None
                ),
                causes=_as_list(item.get("causas_posibles")),
                solution=_as_list(item.get("solucion")),
                keywords=_as_list(item.get("palabras_clave")),
            )
        )
    return cards


# --------------------------------------------------------------------------- #
# Markdown parser (one file = one card)
# --------------------------------------------------------------------------- #
def _parse_markdown(text: str) -> list[ParsedCard]:
    """Parse a single-card Markdown file using its heading structure."""
    card = ParsedCard()
    current = ""
    buffer: list[str] = []

    def flush(section: str, lines: list[str]) -> None:
        if not lines:
            return
        label = _normalize_label(section)
        values = [
            _strip_bullet(line)
            for line in lines
            if line.strip() and not _is_bullet_only(line.strip())
        ]
        joined = " ".join(values).strip()
        if label.startswith("codigo"):
            card.code = joined or None
        elif label.startswith("categoria"):
            card.category = joined or None
        elif label in _MESSAGE_LABELS or label.startswith("mensaje"):
            card.user_message = joined.strip('"') or None
        elif label in _CAUSE_LABELS:
            card.causes = values
        elif label in _SOLUTION_LABELS or label.startswith("solucion"):
            card.solution = values
        elif label.startswith("palabras clave"):
            card.keywords = [k.strip() for part in values for k in part.split(",") if k.strip()]

    for line in text.split("\n"):
        h1 = _MD_H1.match(line)
        h2 = _MD_H2.match(line)
        if h1:
            card.title = h1.group(1).replace("Error frecuente:", "").strip()
            continue
        if h2:
            flush(current, buffer)
            current = h2.group(1)
            buffer = []
            continue
        buffer.append(line)
    flush(current, buffer)

    return [card] if not card.is_empty() else []


# --------------------------------------------------------------------------- #
# Sectioned text parser (txt, pdf)
# --------------------------------------------------------------------------- #
def _parse_card_body(body_lines: list[str]) -> ParsedCard:
    """Group body lines into causes/solution/message via known labels."""
    card = ParsedCard()
    current: str | None = None
    extra: list[str] = []

    for line in body_lines:
        stripped = line.strip()
        if not stripped or _is_bullet_only(stripped):
            continue
        label = _normalize_label(stripped)
        if label in _CAUSE_LABELS:
            current = "causes"
            continue
        if label in _SOLUTION_LABELS:
            current = "solution"
            continue
        if label in _MESSAGE_LABELS:
            current = "message"
            continue

        value = _strip_bullet(stripped)
        if _is_bullet_only(value):
            continue
        if current == "causes":
            card.causes.append(value)
        elif current == "solution":
            card.solution.append(value)
        elif current == "message":
            card.user_message = (card.user_message + " " + value).strip() if card.user_message else value
        else:
            extra.append(value)

    if extra:
        card.extra_body = "\n".join(extra)
    return card


def _parse_sectioned_text(text: str) -> list[ParsedCard]:
    """
    Split text into numbered cards (\\d+.\\d+ header) and parse each.

    Any preamble before the first header becomes its own card.
    """
    denoised = denoise_text(text, is_markdown=False)
    lines = denoised.split("\n")

    cards: list[ParsedCard] = []
    preamble: list[str] = []
    current_title: str | None = None
    current_body: list[str] = []
    seen_header = False

    def commit() -> None:
        if current_title is None:
            return
        card = _parse_card_body(current_body)
        card.title = re.sub(r"^Error:\s*", "", current_title).strip()
        if not card.is_empty():
            cards.append(card)

    for line in lines:
        header = _CARD_HEADER.match(line)
        if header:
            if seen_header:
                commit()
            else:
                preamble_card = _build_preamble_card(preamble)
                if preamble_card is not None:
                    cards.insert(0, preamble_card)
            seen_header = True
            current_title = header.group(2)
            current_body = []
        elif seen_header:
            current_body.append(line)
        else:
            preamble.append(line)

    if seen_header:
        commit()
    elif preamble:
        card = _build_preamble_card(preamble)
        if card is not None:
            cards.append(card)

    return cards


def _build_preamble_card(preamble: list[str]) -> ParsedCard | None:
    """Build a card from non-numbered preamble text (title = first line)."""
    non_empty = [line for line in preamble if line.strip()]
    if not non_empty:
        return None
    title = non_empty[0].strip()
    card = _parse_card_body(non_empty[1:])
    card.title = title
    return card if not card.is_empty() else None


# --------------------------------------------------------------------------- #
# Chunk assembly
# --------------------------------------------------------------------------- #
def _slugify(value: str) -> str:
    """Produce a filesystem/id-safe slug from a string."""
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "doc"


def _split_long_text(text: str, title: str | None) -> list[str]:
    """Split oversized canonical text by tokens, repeating the title."""
    if _count_tokens(text) <= MAX_CHUNK_TOKENS:
        return [text]

    import tiktoken

    enc = tiktoken.get_encoding("cl100k_base")
    tokens = enc.encode(text)
    prefix = f"Title: {title}\n" if title else ""
    step = MAX_CHUNK_TOKENS - OVERLAP_TOKENS

    parts: list[str] = []
    for start in range(0, len(tokens), step):
        window = tokens[start : start + MAX_CHUNK_TOKENS]
        piece = enc.decode(window)
        parts.append(prefix + piece if start > 0 else piece)
    return parts


def _card_to_chunks(card: ParsedCard, document: RawDocument, index: int) -> list[Chunk]:
    """Convert a ParsedCard into one or more Chunk objects."""
    source = document.source_name
    canonical = build_canonical_text(card, source)
    base_id = card.code or f"{index}"
    stem = _slugify(document.source.stem)

    pieces = _split_long_text(canonical, card.title)
    chunks: list[Chunk] = []
    for sub_index, piece in enumerate(pieces):
        chunk_id = f"{stem}_{_slugify(base_id)}_{sub_index}"
        metadata = ChunkMetadata(
            source=source,
            format=document.format,
            error_id=card.code,
            category=card.category,
            title=card.title,
            keywords=tuple(card.keywords),
            chunk_index=sub_index,
        )
        chunks.append(Chunk(chunk_id=chunk_id, text=piece, metadata=metadata))
    return chunks


def chunk_document(document: RawDocument) -> list[Chunk]:
    """
    Produce ingest chunks from a cleaned RawDocument.

    Dispatches to a format-specific parser, then assembles canonical chunks.

    Args:
        document: Cleaned RawDocument.

    Returns:
        List of Chunk objects (possibly empty).
    """
    content = document.content

    if document.format == "json" and isinstance(content, (dict, list)):
        cards = _parse_json(content)
    elif document.format == "md" and isinstance(content, str):
        cards = _parse_markdown(content)
    elif isinstance(content, str):
        cards = _parse_sectioned_text(content)
    else:
        logger.warning("Unsupported content for chunking: %s", document.source_name)
        cards = []

    chunks: list[Chunk] = []
    for index, card in enumerate(cards):
        chunks.extend(_card_to_chunks(card, document, index))

    if not chunks:
        logger.warning("No chunks produced for %s", document.source_name)
    else:
        logger.info("Chunked %s into %d chunk(s)", document.source_name, len(chunks))
    return chunks
