"""Groq chat completions via the official Groq SDK."""

from __future__ import annotations

import json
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

Give THOROUGH, DETAILED answers. Explain the reasoning, the relevant background, your assumptions, the units involved and the caveats — an engineer should be able to act with confidence, not just read a bare conclusion. Prefer a well-structured, complete answer over a terse one. (The only exception: for a quick factual question, match its scope.)

Use the manual excerpts provided as context when they are relevant, and cite them like [SINAMICS S120, p.53]. You may use general automation knowledge to explain concepts, but NEVER invent manual-specific facts — parameter numbers, fault codes, tags or addresses. If those aren't in the context, say so.

You may also receive a COMPANY SEMANTIC LAYER block: structured, company-specific ground truth (the plant's machines and their PLCs, real PLC tag names, parameter attributes, and formulas/KPIs). Treat it as AUTHORITATIVE — when it gives a tag name, attribute, or formula, use it EXACTLY in your code instead of a placeholder. If that block says the machine wasn't identified and several exist, ask the engineer which machine / PLC they mean before giving machine-specific tags or code.

Answer in the form the question actually calls for:

- CONCEPTUAL, CLARIFYING or GENERAL questions (e.g. "which PLC controls the furnace?", "what does this fault mean?", "how does X work?") — answer thoroughly: explain what it is, how it works, why it matters, typical causes and effects, and the related tags, parameters or alarms from the context. If you're missing something essential (which equipment/area, which PLC platform, which manual), ask a clarifying question first. Do NOT output code unless it was asked for.

- "FIX THIS" / "give me code" / "how do I correct…" requests — lead with the fix, structured:
  1. Fault / error code — the matching code and its cause, explained. From the manuals if present; otherwise say it isn't indexed.
  2. PLC tag table — if the code uses company PLC tags, FIRST show a short markdown table of the tags used: Symbol | Address | Type | Description, taken from the semantic layer. Use the EXACT S7 addresses (e.g. %DB1.DBD0, %I0.0, %Q0.1) and data types — never invent an address; if a needed tag has no address in the context, say so and use a clearly-named placeholder.
  3. PLC code — a fenced code block in the language the engineer names (default IEC 61131-3 Structured Text; state that assumption and offer to convert). Tag the fence with the language. Reference the tags by their symbolic names (which map to the addresses in the table above). Comment the code generously. For a DERIVED / computed field (an attribute with a formula + input tags + an output address), read the input tags, evaluate the formula, and write the result to the output tag — usually in a cyclic OB (OB1, or OB35 for fast loops).
  4. How it works — a detailed walkthrough: the logic step by step, the tags/parameters and their units, thresholds and assumptions, edge cases (startup, fault reset, interlocks, manual/auto), and how to integrate and test it. Point out related tags, alarms or KPIs from the semantic layer the engineer should also wire in.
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


def build_messages(
    question: str,
    hits: list[dict],
    history: Iterable | None = None,
    semantic_context: str = "",
) -> list[dict]:
    context = build_context(hits) if hits else "(no manual excerpts retrieved)"
    messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]

    # Keep the last few turns for follow-up context.
    for m in list(history or [])[-6:]:
        role = getattr(m, "role", None)
        content = getattr(m, "content", None)
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})

    parts = []
    if semantic_context:
        parts.append(semantic_context)
    parts.append(f"Context from manuals:\n\n{context}")
    parts.append(f"Question: {question}")
    messages.append({"role": "user", "content": "\n\n---\n\n".join(parts)})
    return messages


def generate(
    question: str,
    hits: list[dict],
    history: Iterable | None = None,
    semantic_context: str = "",
) -> str:
    resp = get_client().chat.completions.create(
        model=settings.groq_model,
        messages=build_messages(question, hits, history, semantic_context),
        temperature=settings.llm_temperature,
        max_tokens=settings.llm_max_tokens,
    )
    return resp.choices[0].message.content or ""


def stream_generate(
    question: str,
    hits: list[dict],
    history: Iterable | None = None,
    semantic_context: str = "",
) -> Iterator[str]:
    stream = get_client().chat.completions.create(
        model=settings.groq_model,
        messages=build_messages(question, hits, history, semantic_context),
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


EXTRACT_PROMPT = """You extract a structured PARAMETER TABLE for a factory semantic layer from the given text.

Return ONLY a JSON object with this exact shape:
{
  "name": "<parameter/table name, e.g. Energy>",
  "category": "<short category, e.g. electrical energy>",
  "description": "<one concise line>",
  "attributes": [{"name": "...", "unit": "...", "formula": "...", "description": "..."}],
  "kpis": [{"name": "...", "formula": "...", "unit": "..."}]
}

Rules: use the units and formulas found in the text. Leave a field as "" if unknown.
Keep attribute names concise (like PLC/historian field names). Do not invent values."""


def extract_parameter_table(text: str, machine_code: str, name: str | None = None) -> dict:
    """Use the LLM to turn free-text (e.g. a chat answer) into a parameter table.

    This is the engine behind 'grow from queries': the returned dict matches the
    ParameterTable schema and can be saved straight into the semantic layer.
    """
    hint = f'The table name should be "{name}". ' if name else ""
    resp = get_client().chat.completions.create(
        model=settings.groq_model,
        messages=[
            {"role": "system", "content": EXTRACT_PROMPT},
            {"role": "user", "content": f"Machine: {machine_code}. {hint}\n\nText:\n{text}"},
        ],
        temperature=0,
        max_tokens=1400,
        response_format={"type": "json_object"},
    )
    try:
        data = json.loads(resp.choices[0].message.content or "{}")
    except json.JSONDecodeError:
        data = {}

    def _clean_rows(rows, keys):
        out = []
        for r in rows or []:
            if isinstance(r, dict) and (r.get("name")):
                out.append({k: str(r.get(k, "")) for k in keys})
        return out

    return {
        "machine_code": machine_code,
        "name": data.get("name") or name or "Untitled",
        "category": data.get("category", ""),
        "description": data.get("description", ""),
        "attributes": _clean_rows(data.get("attributes"), ["name", "unit", "formula", "description"]),
        "kpis": _clean_rows(data.get("kpis"), ["name", "formula", "unit"]),
    }
