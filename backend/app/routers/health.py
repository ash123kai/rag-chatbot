"""Health / status endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from ..config import settings
from ..core import semantic
from ..core.vectorstore import get_collection
from ..models.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    chunks = 0
    documents = 0
    try:
        col = get_collection()
        chunks = col.count()
        got = col.get(include=["metadatas"])
        documents = len({m.get("source") for m in got.get("metadatas", []) if m})
    except Exception:
        pass

    sem = semantic.stats()
    return HealthResponse(
        status="ok",
        llm_configured=settings.llm_configured,
        model=settings.groq_model,
        documents=documents,
        chunks=chunks,
        semantic_available=sem["available"],
        machines=sem["machines"],
        parameters=sem["parameters"],
    )
