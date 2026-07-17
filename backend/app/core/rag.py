"""RAG orchestration: retrieve -> build sources -> generate answer."""

from __future__ import annotations

from collections.abc import Iterable

from ..config import settings
from ..models.schemas import Source
from . import llm
from .retrieval import retrieve

NO_DOCS_MSG = (
    "I don't have any manuals indexed yet. Upload your PLC / drive manuals "
    "(Siemens, Allen-Bradley, Mitsubishi …) from the sidebar and I'll be able to "
    "identify the fault code and generate the PLC code to fix it."
)

LLM_NOT_CONFIGURED_MSG = (
    "The Groq API key isn't set, so I can't generate an answer yet. Add a real "
    "`GROQ_API_KEY` to `backend/.env` and restart the server. I've still retrieved "
    "the most relevant manual excerpts below."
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


def answer(question: str, top_k: int | None = None, history: Iterable | None = None) -> dict:
    hits = retrieve(question, top_k)
    if not hits:
        return {"answer": NO_DOCS_MSG, "sources": []}

    sources = sources_from_hits(hits)
    if not settings.llm_configured:
        return {"answer": LLM_NOT_CONFIGURED_MSG, "sources": sources}

    try:
        text = llm.generate(question, hits, history)
    except Exception as exc:  # surface a clean message instead of a 500
        text = f"Sorry — the language model request failed: {exc}"
    return {"answer": text, "sources": sources}
