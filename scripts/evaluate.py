#!/usr/bin/env python3
"""
Retrieval evaluation harness for the RAG index.

Runs a small "gold" set of questions against the built search index and checks,
deterministically, two ML-relevant properties:

  1. Anti-hallucination gate: does `has_context` match the expectation?
     (in-domain questions must find context; out-of-domain must not).
  2. Retrieval@k: for in-domain questions, is an expected source document among
     the top-k retrieved chunks?

It prints a per-case table plus summary metrics (gate accuracy, retrieval hit
rate) and exits non-zero if any case fails, so it doubles as a regression check.

Requires a built index (run ingest_docs.py and build_index.py first).
Run from project root: python scripts/evaluate.py
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.common import configure_logging, get_logger
from app.common.exceptions import IndexNotReadyError
from app.config import get_settings
from app.indexing import SearchIndex

logger = get_logger(__name__)


@dataclass(frozen=True)
class GoldCase:
    """A single evaluation case with its expected retrieval behavior."""

    question: str
    expect_has_context: bool
    # Acceptable source files for in-domain questions (any one counts as a hit).
    expect_sources: tuple[str, ...] = field(default_factory=tuple)


GOLD_SET: tuple[GoldCase, ...] = (
    GoldCase(
        "El sistema devuelve error de conexión con la base de datos",
        True,
        ("Documentación 2.txt", "Documentación 4.json"),
    ),
    GoldCase(
        "No puedo iniciar sesión, usuario o contraseña incorrectos",
        True,
        ("Documentación 3.md",),
    ),
    GoldCase(
        "El catálogo carga muy lento, ¿qué puedo hacer?",
        True,
        ("Documentación 1.pdf",),
    ),
    GoldCase(
        "Ya existe un material registrado con ese código duplicado",
        True,
        ("Documentación 2.txt", "Documentación 4.json"),
    ),
    GoldCase(
        "No se guardan los cambios de un material",
        True,
        ("Documentación 1.pdf",),
    ),
    GoldCase("¿Cuál es la capital de Francia?", False),
    GoldCase("¿Cómo configuro mi cuenta de Gmail?", False),
)


@dataclass
class CaseResult:
    """Outcome of evaluating one gold case."""

    case: GoldCase
    got_has_context: bool
    top_sources: list[str]
    gate_ok: bool
    retrieval_ok: bool

    @property
    def passed(self) -> bool:
        """A case passes when the gate is right and (if in-domain) retrieval hit."""
        if not self.gate_ok:
            return False
        return self.retrieval_ok if self.case.expect_has_context else True


def evaluate_case(index: SearchIndex, case: GoldCase) -> CaseResult:
    """Run a single gold case against the index and score it."""
    hits = index.search(case.question)
    got_has_context = bool(hits)
    top_sources = [hit.chunk.metadata.source for hit in hits]

    gate_ok = got_has_context == case.expect_has_context
    if case.expect_sources:
        retrieval_ok = any(src in case.expect_sources for src in top_sources)
    else:
        # Out-of-domain: "retrieval" is satisfied as long as nothing was returned.
        retrieval_ok = not got_has_context

    return CaseResult(
        case=case,
        got_has_context=got_has_context,
        top_sources=top_sources,
        gate_ok=gate_ok,
        retrieval_ok=retrieval_ok,
    )


def print_report(results: list[CaseResult]) -> None:
    """Print a per-case table and summary metrics."""
    print("\n" + "=" * 78)
    print("RAG RETRIEVAL EVALUATION")
    print("=" * 78)
    print(f"{'STATUS':<7}{'GATE':<14}{'RETRIEVAL':<12}QUESTION")
    print("-" * 78)
    for r in results:
        status = "PASS" if r.passed else "FAIL"
        gate = f"{r.case.expect_has_context!s:>5}/{r.got_has_context!s:<5}"
        retrieval = "ok" if r.retrieval_ok else "miss"
        question = (r.case.question[:40] + "...") if len(r.case.question) > 43 else r.case.question
        print(f"{status:<7}{gate:<14}{retrieval:<12}{question}")

    total = len(results)
    passed = sum(1 for r in results if r.passed)
    gate_correct = sum(1 for r in results if r.gate_ok)
    in_domain = [r for r in results if r.case.expect_has_context]
    retrieval_hits = sum(1 for r in in_domain if r.retrieval_ok)

    print("-" * 78)
    print(f"Cases passed:        {passed}/{total}")
    print(f"Gate accuracy:       {gate_correct}/{total} ({gate_correct / total:.0%})")
    if in_domain:
        print(
            f"Retrieval hit rate:  {retrieval_hits}/{len(in_domain)} "
            f"({retrieval_hits / len(in_domain):.0%}) (in-domain top-k)"
        )
    print("=" * 78 + "\n")


def main() -> int:
    """Load the index, evaluate the gold set, print the report."""
    settings = get_settings()
    configure_logging(settings.log_level)

    index = SearchIndex(settings)
    try:
        index.load()
    except IndexNotReadyError as error:
        logger.error("%s", error)
        logger.error("Build the index first: python scripts/ingest_docs.py && python scripts/build_index.py")
        return 1

    results = [evaluate_case(index, case) for case in GOLD_SET]
    print_report(results)

    failed = [r for r in results if not r.passed]
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
