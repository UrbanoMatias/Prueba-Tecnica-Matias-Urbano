#!/usr/bin/env python3
"""
Smoke test for hybrid search using the example questions from the brief.

Requires a built index (run ingest_docs.py and build_index.py first).
Run from project root: python scripts/verify_search.py
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.common import configure_logging, get_logger
from app.common.exceptions import IndexNotReadyError
from app.config import get_settings
from app.indexing import SearchIndex

logger = get_logger(__name__)

QUESTIONS = [
    "¿Cómo reinicio el servicio de autenticación?",
    "El sistema devuelve error de conexión con la base de datos, ¿qué significa?",
    "No puedo iniciar sesión, usuario o contraseña incorrectos",
    "¿Quién ganó el mundial de 2022?",  # out-of-domain → expect no hits
]


def main() -> int:
    """Run example queries and print ranked hits."""
    settings = get_settings()
    configure_logging(settings.log_level)

    index = SearchIndex(settings)
    try:
        index.load()
    except IndexNotReadyError as error:
        logger.error("%s", error)
        return 1

    for question in QUESTIONS:
        logger.info("=" * 70)
        logger.info("Q: %s", question)
        hits = index.search(question)
        if not hits:
            logger.info("  -> no relevant context (would answer: no info available)")
            continue
        for hit in hits:
            logger.info(
                "  [%.3f] (dense=%.3f sparse=%.3f) %s | %s",
                hit.score,
                hit.dense_score or 0.0,
                hit.sparse_score or 0.0,
                hit.chunk.metadata.title,
                hit.chunk.metadata.source,
            )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
