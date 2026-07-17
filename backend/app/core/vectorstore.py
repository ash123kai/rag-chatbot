"""ChromaDB persistent client + collection.

Embeddings use Chroma's built-in default embedding function
(ONNX all-MiniLM-L6-v2, downloaded on first use) so no embeddings API key is
needed — Groq only provides chat, not embeddings.
"""

from __future__ import annotations

import chromadb
from chromadb.utils import embedding_functions

from ..config import settings

_client: chromadb.ClientAPI | None = None
_collection = None
_embedding_fn = None


def get_embedding_function():
    global _embedding_fn
    if _embedding_fn is None:
        _embedding_fn = embedding_functions.DefaultEmbeddingFunction()
    return _embedding_fn


def get_client() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=settings.chroma_dir)
    return _client


def get_collection():
    """Return the (cached) manuals collection, creating it if needed."""
    global _collection
    if _collection is None:
        _collection = get_client().get_or_create_collection(
            name=settings.collection_name,
            embedding_function=get_embedding_function(),
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def reset_collection() -> None:
    """Drop and recreate the collection (used by the /reset admin route)."""
    global _collection
    get_client().delete_collection(settings.collection_name)
    _collection = None
    get_collection()
