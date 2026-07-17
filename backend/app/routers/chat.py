"""Chat endpoints — non-streaming JSON and SSE streaming."""

from __future__ import annotations

import json

from fastapi import APIRouter
from sse_starlette.sse import EventSourceResponse

from ..config import settings
from ..core import llm, rag
from ..core.retrieval import retrieve
from ..models.schemas import ChatRequest, ChatResponse

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    result = rag.answer(req.question, req.top_k, req.history)
    return ChatResponse(**result)


@router.post("/chat/stream")
def chat_stream(req: ChatRequest) -> EventSourceResponse:
    """Stream the answer token-by-token over SSE.

    Events (all payloads are JSON):
      - sources : list[Source]        (sent first)
      - token   : {"text": "..."}     (repeated)
      - error   : {"message": "..."}
      - done    : {}
    """
    hits = retrieve(req.question, req.top_k)
    sources = rag.sources_from_hits(hits)

    def event_stream():
        yield {"event": "sources", "data": json.dumps([s.model_dump() for s in sources])}

        if not hits:
            yield {"event": "token", "data": json.dumps({"text": rag.NO_DOCS_MSG})}
            yield {"event": "done", "data": "{}"}
            return

        if not settings.llm_configured:
            yield {"event": "token", "data": json.dumps({"text": rag.LLM_NOT_CONFIGURED_MSG})}
            yield {"event": "done", "data": "{}"}
            return

        try:
            for token in llm.stream_generate(req.question, hits, req.history):
                yield {"event": "token", "data": json.dumps({"text": token})}
        except Exception as exc:
            yield {"event": "error", "data": json.dumps({"message": str(exc)})}

        yield {"event": "done", "data": "{}"}

    return EventSourceResponse(event_stream())
