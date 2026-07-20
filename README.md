# Factory PLC — Fix Assistant (RAG)

A retrieval-augmented chatbot for factory automation. Describe a symptom or error —
**"furnace overheating"**, **"drive tripped on overcurrent"** — and it answers from your
equipment manuals: identifying the **fault code** and generating the **PLC code to fix it**,
with a citation to the manual name + page. It also answers general questions about your
equipment conversationally (it only writes code when you ask for it).

In the plant, data from **PLC / SCADA / HMI** flows through **Kepware** into **Ignition**.
Engineers rely on vendor manuals (Siemens SINAMICS / SIMATIC, Allen-Bradley, Mitsubishi,
MHI …) to diagnose faults, look up parameters, and write corrective logic. This app indexes
those manuals so that knowledge is one question away.

```
PLC ─┐
SCADA ├─► Kepware ─► Ignition
HMI ─┘                    │
                          ▼
       ┌──────────────────────────────────────┐
       │  This app: describe a fault           │
       │  → retrieves from manual PDFs         │
       │  → fault code + PLC fix code, cited   │
       └──────────────────────────────────────┘
```

---

## Architecture

| Layer | Tech |
|-------|------|
| Frontend | Vite + React 19 (**plain JS/JSX**), Tailwind v4, shadcn/ui-style components, react-markdown + KaTeX (math) + highlight.js (code blocks) |
| Backend | FastAPI + Uvicorn |
| Retrieval | ChromaDB (persistent), local **all-MiniLM-L6-v2** embeddings (no embeddings API key needed) |
| LLM | **Groq** via the official `groq` SDK (default `llama-3.3-70b-versatile`) |
| Ingestion | **PyMuPDF** + LangChain `RecursiveCharacterTextSplitter`, chunked per page for accurate citations |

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
│   │   │   ├── llm.py          # Groq chat + SYSTEM_PROMPT (bot behavior)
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

## Setup (local install)

**Prerequisites**
- **Python 3.11+** (tested on 3.13)
- **Node.js 20.19+** (or 22.12+) and npm
- A **Groq API key** — free at <https://console.groq.com/keys>

### 1. Clone

```bash
git clone <your-repo-url> rag-chatbot
cd rag-chatbot
```

### 2. Backend

```bash
cd backend

# create + activate a virtual environment
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# install Python dependencies
pip install --upgrade pip
pip install -r requirements.txt

# create your env file, then add your Groq key
cp .env.example .env
#   edit .env  →  GROQ_API_KEY=gsk_...
```

### 3. Frontend

```bash
cd ../frontend

# install Node dependencies
npm install
```

---

## Running it

You need **two terminals** — backend and frontend.

### Terminal 1 — backend (port 8000)

```bash
cd backend
source venv/bin/activate          # Windows: venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
```

> Don't want to activate the venv? Use `./venv/bin/uvicorn app.main:app --reload --port 8000`

- Health check: <http://localhost:8000/api/health>
- Interactive API docs: <http://localhost:8000/docs>

### Terminal 2 — frontend (port 5173)

```bash
cd frontend
npm run dev
```

Open <http://localhost:5173>.

> In development the frontend calls the backend **directly** at `http://localhost:8000/api`
> (CORS is enabled server-side) rather than through the Vite proxy — the dev proxy buffers
> Server-Sent Events, which stalls token streaming. Production builds use same-origin `/api`.
> Override the base URL with `VITE_API_BASE` if your backend runs elsewhere.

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
> Scanned/image-only PDFs won't extract text — OCR isn't wired up yet. Text drawn *inside*
> diagrams may also extract garbled if the PDF uses a broken embedded font.

**Tip:** for accurate fault codes, index the vendor's *fault/alarm reference* manual (e.g. the
SINAMICS **List Manual**) — commissioning/"Getting Started" guides usually have no fault tables.

---

## Configuration (`backend/.env`)

| Variable | Default | Notes |
|----------|---------|-------|
| `GROQ_API_KEY` | _(placeholder)_ | **Required** for answers. Retrieval works without it. |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Any Groq chat model |
| `LLM_TEMPERATURE` / `LLM_MAX_TOKENS` | `0.2` / `1024` | Determinism / answer length cap |
| `TOP_K` | `5` | Chunks retrieved per question |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `1000` / `150` | Ingestion chunking (re-ingest to apply) |
| `CORS_ORIGINS` | `localhost:5173` | Comma-separated; any localhost port also allowed |

**To change how the bot behaves** (tone, when it writes code, answer format), edit
`SYSTEM_PROMPT` in `backend/app/core/llm.py`. That's the main tuning knob — this is a RAG
system, so behavior comes from the prompt + retrieval settings, not model training.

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
