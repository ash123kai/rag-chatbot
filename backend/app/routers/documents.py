"""Manual (PDF) management: upload/ingest, list, delete."""

from __future__ import annotations

import shutil
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from ..config import settings
from ..core import ingestion
from ..core.vectorstore import get_collection
from ..models.schemas import DocumentInfo, DocumentList, IngestResult

router = APIRouter(prefix="/documents", tags=["documents"])

_MANUALS = Path(settings.manuals_dir)


@router.get("", response_model=DocumentList)
def list_documents() -> DocumentList:
    col = get_collection()
    got = col.get(include=["metadatas"])

    chunk_counts: dict[str, int] = {}
    page_sets: dict[str, set] = {}
    for m in got.get("metadatas", []):
        if not m:
            continue
        src = m.get("source") or "unknown"
        chunk_counts[src] = chunk_counts.get(src, 0) + 1
        page_sets.setdefault(src, set()).add(m.get("page"))

    documents = [
        DocumentInfo(source=src, chunks=chunk_counts[src], pages=len(page_sets[src]))
        for src in sorted(chunk_counts)
    ]
    return DocumentList(documents=documents, total_chunks=sum(chunk_counts.values()))


@router.post("/upload", response_model=IngestResult)
async def upload_document(file: UploadFile = File(...)) -> IngestResult:
    filename = file.filename or ""
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    _MANUALS.mkdir(parents=True, exist_ok=True)
    dest = _MANUALS / Path(filename).name
    try:
        with dest.open("wb") as out:
            shutil.copyfileobj(file.file, out)
    finally:
        await file.close()

    try:
        result = ingestion.ingest_pdf(dest, source=dest.name)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to ingest PDF: {exc}") from exc

    if result["chunks_added"] == 0:
        raise HTTPException(
            status_code=422,
            detail=(
                "No text could be extracted from this PDF. It may be a scanned "
                "image — OCR isn't set up yet."
            ),
        )

    return IngestResult(
        source=result["source"],
        chunks_added=result["chunks_added"],
        pages=result["pages"],
        message=f"Indexed {result['chunks_added']} chunks from {result['pages']} pages.",
    )


@router.delete("/{source}")
def delete_document(source: str) -> dict:
    removed = ingestion.delete_document(source)
    file_path = _MANUALS / source
    if file_path.exists():
        file_path.unlink()
    if removed == 0:
        raise HTTPException(status_code=404, detail="Document not found in the index.")
    return {"source": source, "removed_chunks": removed}
