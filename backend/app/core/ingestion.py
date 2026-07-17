"""PDF ingestion: read -> chunk (per page, to keep page citations) -> store."""

from __future__ import annotations

import re
from pathlib import Path

import fitz  # PyMuPDF — cleaner word/table extraction than pypdf
from langchain_text_splitters import RecursiveCharacterTextSplitter

from ..config import settings
from .vectorstore import get_collection

_splitter = RecursiveCharacterTextSplitter(
    chunk_size=settings.chunk_size,
    chunk_overlap=settings.chunk_overlap,
    separators=["\n\n", "\n", ". ", " ", ""],
)

# Chroma embeds each add() call; keep batches modest for large manuals.
_ADD_BATCH = 128


def _clean(text: str) -> str:
    """Tidy extracted text: newlines, de-hyphenate wraps, collapse whitespace."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Join words hyphenated across a line break ("representa-\ntion"). Only when
    # both sides are lowercase, so part numbers like "A5E0048-03" are untouched.
    text = re.sub(r"(?<=[a-z])-\n(?=[a-z])", "", text)
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    text = re.sub(r"\n{3,}", "\n\n", text)  # collapse runs of blank lines
    text = re.sub(r"[ \t]{2,}", " ", text)  # collapse long space runs
    return text.strip()


def extract_pages(pdf_path: str | Path) -> list[str]:
    """Return the text of each page (index 0 == page 1) via PyMuPDF."""
    doc = fitz.open(str(pdf_path))
    try:
        return [page.get_text("text") for page in doc]
    finally:
        doc.close()


def delete_document(source: str) -> int:
    """Remove every chunk belonging to `source`. Returns count removed."""
    col = get_collection()
    existing = col.get(where={"source": source})
    ids = existing.get("ids", [])
    if ids:
        col.delete(ids=ids)
    return len(ids)


def ingest_pdf(pdf_path: str | Path, source: str | None = None) -> dict:
    """Ingest one PDF. Re-ingesting the same `source` replaces its old chunks."""
    pdf_path = Path(pdf_path)
    source = source or pdf_path.name
    col = get_collection()

    # Idempotent: clear any previous version of this manual first.
    delete_document(source)

    pages = extract_pages(pdf_path)
    ids: list[str] = []
    docs: list[str] = []
    metas: list[dict] = []

    for page_num, page_text in enumerate(pages, start=1):
        text = _clean(page_text)
        if not text:
            continue
        for idx, chunk in enumerate(_splitter.split_text(text)):
            if not chunk.strip():
                continue
            ids.append(f"{source}::p{page_num}::c{idx}")
            docs.append(chunk)
            metas.append({"source": source, "page": page_num, "chunk": idx})

    for start in range(0, len(docs), _ADD_BATCH):
        end = start + _ADD_BATCH
        col.add(ids=ids[start:end], documents=docs[start:end], metadatas=metas[start:end])

    return {"source": source, "chunks_added": len(docs), "pages": len(pages)}
