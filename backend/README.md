# Backend — Factory Manuals RAG API

FastAPI service that ingests manual PDFs into ChromaDB and answers formula questions with
Groq, citing the manual + page.

## Run

```bash
# from backend/
#   1. set GROQ_API_KEY in .env
./venv/bin/uvicorn app.main:app --reload --port 8000
```

Docs at http://localhost:8000/docs.

## Ingest manuals

```bash
# drop PDFs in data/manuals/ then:
./venv/bin/python scripts/ingest.py
```

## Layout

- `app/config.py` — env-driven settings (`.env`).
- `app/core/vectorstore.py` — Chroma persistent client + collection (local MiniLM embeddings).
- `app/core/ingestion.py` — PDF → per-page chunks → index (idempotent per filename).
- `app/core/retrieval.py` — cosine similarity search.
- `app/core/llm.py` — Groq chat (OpenAI-compatible SDK), streaming + non-streaming.
- `app/core/rag.py` — orchestration; graceful messages when no manuals / no API key.
- `app/routers/` — `health`, `chat` (+ `/chat/stream` SSE), `documents`.

## Notes

- **Embeddings are local** (ChromaDB default ONNX all-MiniLM-L6-v2) — Groq has no embeddings
  API, and only a Groq key is available. The model downloads once on first ingest/query.
- The vector DB lives in `data/chroma/` (gitignored). Delete that folder to reset the index.
- `requirements.txt` mirrors what's already in `./venv`. To recreate elsewhere:
  `python -m venv venv && ./venv/bin/pip install -r requirements.txt`.
