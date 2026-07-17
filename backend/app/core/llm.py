"""Groq chat completions via the official Groq SDK."""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from groq import Groq

from ..config import settings

_client: Groq | None = None


def get_client() -> Groq:
    global _client
    if _client is None:
        _client = Groq(api_key=settings.groq_api_key)
    return _client


SYSTEM_PROMPT = """You are a helpful, conversational assistant for factory automation — PLCs, drives and controllers from multiple vendors (Siemens SINAMICS / SIMATIC S7, Allen-Bradley, Mitsubishi, etc.), where signals flow PLC/SCADA/HMI -> Kepware -> Ignition. You help engineers understand their equipment, look things up, troubleshoot, and write PLC code.

Use the manual excerpts provided as context when they are relevant, and cite them like [SINAMICS S120, p.53]. You may use general automation knowledge to explain concepts, but NEVER invent manual-specific facts — parameter numbers, fault codes, tags or addresses. If those aren't in the context, say so.

Answer in the form the question actually calls for:

- CONCEPTUAL, CLARIFYING or GENERAL questions (e.g. "which PLC controls the furnace?", "what does this fault mean?", "how does X work?") — just answer, conversationally and concisely. If you're missing something you need (which equipment/area, which PLC platform, which manual), ask a short clarifying question. Do NOT output code unless it was asked for.

- "FIX THIS" / "give me code" / "how do I correct…" requests — lead with the fix:
  1. Fault / error code — from the manuals if present; otherwise say it isn't indexed.
  2. PLC code — a fenced code block in the language the engineer names (default IEC 61131-3 Structured Text; state that assumption and offer to convert). Tag the fence with the language. Ground it in the real parameters/tags from the context; use clearly-named placeholders for anything unknown; add brief comments.
  3. One or two lines on how it works.
  Then add: "⚠️ Review and test before deploying to live equipment."

Be direct and honest. If the manuals don't contain the answer, say what you do and don't know and ask for what's needed — never guess, and never force a code answer onto a question that wasn't asking for code. Diagram-extracted text is sometimes garbled; ignore corrupted fragments."""


def build_context(hits: list[dict]) -> str:
    blocks = []
    for i, h in enumerate(hits, start=1):
        cite = h.get("source") or "unknown"
        if h.get("page"):
            cite += f", p.{h['page']}"
        blocks.append(f"[Excerpt {i} — {cite}]\n{h['text']}")
    return "\n\n---\n\n".join(blocks)


def build_messages(question: str, hits: list[dict], history: Iterable | None = None) -> list[dict]:
    context = build_context(hits) if hits else "(no manual excerpts retrieved)"
    messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]

    # Keep the last few turns for follow-up context.
    for m in list(history or [])[-6:]:
        role = getattr(m, "role", None)
        content = getattr(m, "content", None)
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})

    messages.append(
        {
            "role": "user",
            "content": f"Context from manuals:\n\n{context}\n\n---\n\nQuestion: {question}",
        }
    )
    return messages


def generate(question: str, hits: list[dict], history: Iterable | None = None) -> str:
    resp = get_client().chat.completions.create(
        model=settings.groq_model,
        messages=build_messages(question, hits, history),
        temperature=settings.llm_temperature,
        max_tokens=settings.llm_max_tokens,
    )
    return resp.choices[0].message.content or ""


def stream_generate(
    question: str, hits: list[dict], history: Iterable | None = None
) -> Iterator[str]:
    stream = get_client().chat.completions.create(
        model=settings.groq_model,
        messages=build_messages(question, hits, history),
        temperature=settings.llm_temperature,
        max_tokens=settings.llm_max_tokens,
        stream=True,
    )
    for chunk in stream:
        if not chunk.choices:
            continue
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta
