"""RAG orchestration: retrieve (PDF + semantic layer) -> sources -> answer."""

from __future__ import annotations

from collections.abc import Iterable

from ..config import settings
from ..models.schemas import Source
from . import llm, semantic
from .retrieval import retrieve

NO_DOCS_MSG = (
    "I don't have anything indexed yet. Upload your PLC / drive manuals from the "
    "sidebar, or seed the company semantic layer (machines, tags, parameters), and "
    "I'll be able to identify faults and generate PLC code grounded in your plant."
)

LLM_NOT_CONFIGURED_MSG = (
    "The Groq API key isn't set, so I can't generate an answer yet. Add a real "
    "`GROQ_API_KEY` to `backend/.env` and restart the server. I've still retrieved "
    "the most relevant context below."
)


def sources_from_hits(hits: list[dict]) -> list[Source]:
    """Dedupe hits by (source, page) and trim to short snippets for the UI."""
    seen: set[tuple] = set()
    sources: list[Source] = []
    for h in hits:
        key = (h.get("source"), h.get("page"))
        if key in seen:
            continue
        seen.add(key)
        snippet = " ".join((h.get("text") or "").split())
        if len(snippet) > 240:
            snippet = snippet[:240].rstrip() + "…"
        sources.append(
            Source(
                source=h.get("source") or "unknown",
                page=h.get("page"),
                snippet=snippet,
                score=h.get("score"),
            )
        )
    return sources


def prepare(question: str, top_k: int | None = None, machine: str | None = None) -> dict:
    """Gather PDF hits + semantic-layer context and merge their sources."""
    hits = retrieve(question, top_k)
    sem = semantic.build_context(question, machine)
    # Semantic sources first — they're the company ground truth.
    sources = sem["sources"] + sources_from_hits(hits)
    return {
        "hits": hits,
        "semantic_context": sem["text"],
        "sources": sources,
        "grounded": bool(hits or sem["text"]),
    }


def answer(
    question: str,
    top_k: int | None = None,
    history: Iterable | None = None,
    machine: str | None = None,
) -> dict:
    ctx = prepare(question, top_k, machine)
    if not ctx["grounded"]:
        return {"answer": NO_DOCS_MSG, "sources": []}

    if not settings.llm_configured:
        return {"answer": LLM_NOT_CONFIGURED_MSG, "sources": ctx["sources"]}

    try:
        text = llm.generate(question, ctx["hits"], history, ctx["semantic_context"])
    except Exception as exc:  # surface a clean message instead of a 500
        text = f"Sorry — the language model request failed: {exc}"
    return {"answer": text, "sources": ctx["sources"]}
