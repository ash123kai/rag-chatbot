# Factory Manuals — Formula Assistant (RAG)

A retrieval-augmented chatbot that answers **"what is the formula for _X_?"** using your
factory equipment manuals (MHI / SCADA / PLC).

In the plant, data from **PLC / SCADA / HMI** flows through **Kepware** into **Ignition**.
Ignition has most runtime signals (energy consumption, surface temperature, flow, …), but some
fields are **derived** — they aren't measured directly and must be computed with formulas that
live in the equipment manuals. This app indexes those manuals and returns the exact formula,
its variables/units, and a **citation to the manual name + page**.

```
PLC ─┐
SCADA ├─► Kepware ─► Ignition ──►  (some fields missing / derived)
HMI ─┘                                     │
                                           ▼
                        ┌─────────────────────────────────────┐
                        │  This app: ask for a formula         │
                        │  → retrieves from manual PDFs         │
                        │  → LLM answers with citation          │
                        └─────────────────────────────────────┘
```

> **Status:** structural scaffold. It runs today with **zero manuals** (answers gracefully
> say none are indexed). Drop the real PDFs in when they arrive and everything works.

---

## Architecture

| Layer | Tech |
|-------|------|
| Frontend | Vite + React 19 (**plain JS/JSX**), Tailwind v4, shadcn/ui-style components, reactbits-style motion, react-markdown + KaTeX for formula rendering |
| Backend | FastAPI + Uvicorn |
| Retrieval | ChromaDB (persistent), local **all-MiniLM-L6-v2** embeddings (no embeddings API key needed) |
| LLM | **Groq** via its OpenAI-compatible API (default `llama-3.3-70b-versatile`) |
| Ingestion | pypdf + LangChain `RecursiveCharacterTextSplitter`, chunked per page for accurate citations |

```
rag-chatbot/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app + routers + CORS
│   │   ├── config.py          # settings from .env
│   │   ├── models/schemas.py  # request/response models
│   │   ├── core/
│   │   │   ├── vectorstore.py  # Chroma client + collection
│   │   │   ├── ingestion.py    # PDF → chunks → index
│   │   │   ├── retrieval.py    # similarity search
│   │   │   ├── llm.py          # Groq chat (stream + non-stream)
│   │   │   └── rag.py          # retrieve → build sources → answer
│   │   └── routers/            # health, chat, documents
│   ├── scripts/ingest.py      # bulk-ingest data/manuals/*.pdf
│   ├── data/manuals/          # ← drop manual PDFs here
│   └── requirements.txt
└── frontend/
    └── src/
        ├── App.jsx
        ├── lib/api.js         # fetch + SSE client
        ├── hooks/useChat.js   # chat state + streaming
        └── components/        # ui/ chat/ layout/ reactbits/
```

---

## Running it

You need **two terminals** (backend + frontend). Both the Python venv and the npm packages
are already installed.

### 1. Backend (port 8000)

```bash
cd backend

# add your Groq key (get one at https://console.groq.com/keys)
#   edit .env  →  GROQ_API_KEY=gsk_...

./venv/bin/uvicorn app.main:app --reload --port 8000
```

- Health check: http://localhost:8000/api/health
- Interactive API docs: http://localhost:8000/docs

### 2. Frontend (port 5173)

```bash
cd frontend
npm run dev
```

Open http://localhost:5173. The dev server proxies `/api` → `http://localhost:8000`,
so no CORS setup is needed during development.

---

## Adding manuals

Two ways — both do the same thing (extract text → chunk → embed → store in Chroma):

1. **From the app** — drag the PDFs onto the sidebar "Manuals" panel (or click *Choose files*).
2. **From the CLI** — drop PDFs in `backend/data/manuals/` and run:
   ```bash
   cd backend && ./venv/bin/python scripts/ingest.py
   ```

Re-uploading the same filename replaces its old chunks (idempotent).

> The first ingest downloads the ~80 MB local embedding model once (needs internet).
> Scanned/image-only PDFs won't extract text — OCR isn't wired up yet.

---

## Configuration (`backend/.env`)

| Variable | Default | Notes |
|----------|---------|-------|
| `GROQ_API_KEY` | _(placeholder)_ | **Required** for answers. Retrieval works without it. |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Any Groq chat model |
| `TOP_K` | `5` | Chunks retrieved per question |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `1000` / `150` | Ingestion chunking |
| `CORS_ORIGINS` | `localhost:5173` | Comma-separated |

---

## API

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/health` | status, model, doc/chunk counts, key configured? |
| `POST` | `/api/chat` | `{question, history?, top_k?}` → `{answer, sources[]}` |
| `POST` | `/api/chat/stream` | same, streamed over SSE (`sources` → `token`… → `done`) |
| `GET` | `/api/documents` | list indexed manuals |
| `POST` | `/api/documents/upload` | multipart PDF upload → ingested |
| `DELETE`| `/api/documents/{source}` | remove a manual |
