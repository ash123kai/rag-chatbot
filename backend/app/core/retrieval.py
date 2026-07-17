"""Similarity search over the manuals collection."""

from __future__ import annotations

from ..config import settings
from .vectorstore import get_collection


def retrieve(query: str, top_k: int | None = None) -> list[dict]:
    """Return the top matching chunks with source/page and a similarity score."""
    col = get_collection()
    count = col.count()
    if count == 0:
        return []

    n = min(top_k or settings.top_k, count)
    res = col.query(
        query_texts=[query],
        n_results=n,
        include=["documents", "metadatas", "distances"],
    )

    docs = (res.get("documents") or [[]])[0]
    metas = (res.get("metadatas") or [[]])[0]
    dists = (res.get("distances") or [[]])[0]

    hits: list[dict] = []
    for doc, meta, dist in zip(docs, metas, dists):
        meta = meta or {}
        hits.append(
            {
                "text": doc,
                "source": meta.get("source"),
                "page": meta.get("page"),
                # cosine distance -> similarity in [0, 1]
                "score": round(1 - dist, 4) if dist is not None else None,
            }
        )
    return hits
