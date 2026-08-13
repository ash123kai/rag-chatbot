"""FastAPI application entry point.

Run from the backend/ directory:
    ./venv/bin/uvicorn app.main:app --reload --port 8000
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .routers import chat, documents, health, semantic


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure data directories exist before the first request.
    Path(settings.chroma_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.manuals_dir).mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(
    title="Factory Manuals RAG API",
    description="Ask for derived-field formulas from the MHI / SCADA / PLC manuals.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(semantic.router, prefix="/api")


@app.get("/")
def root() -> dict:
    return {
        "name": "Factory Manuals RAG API",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/api/health",
    }
