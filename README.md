# Document Q&A RAG Chatbot

A production-style Retrieval-Augmented Generation (RAG) web app. Upload PDF
or DOCX files, ask natural-language questions, and get answers that are
**strictly grounded in the uploaded content** — if the answer isn't in your
documents, the bot says so instead of guessing.

Built with **FastAPI + LangChain + Qdrant**, managed with **[uv](https://docs.astral.sh/uv/)**,
and a plain HTML/JS frontend (no build step). **Google Gemini** is the
default LLM + embeddings provider (OpenAI / Anthropic also supported).

---

## ✨ Features

- **Upload** one or more PDF / DOCX files, see them listed, add or remove any time.
- **Chunking + embeddings** via LangChain's `RecursiveCharacterTextSplitter` and a dedicated **Qdrant** collection per chat session.
- **Grounded answers only** — a similarity threshold filters out irrelevant chunks *before* calling the LLM, and a strict system prompt instructs the model to refuse to answer from outside knowledge.
- **Multi-document reasoning** — retrieval pulls the most relevant chunks across *all* uploaded files.
- **Source citations** — each answer shows which file(s)/pages it came from.
- **Session persistence** — Qdrant persists on its own (server-side or embedded-to-disk); a session's documents are transparently recoverable by `session_id` even after a backend restart.
- **Token usage tracking** — every LLM call's input/output/total token counts are logged and accumulated in a process-wide running total (see [Token Tracking](#-token-tracking) below). Tracking failures never crash a request — they're caught and logged as a warning.
- **Swappable providers** — flip between Gemini, OpenAI, and Anthropic for generation via one env var; embeddings default to Gemini too, so a single API key is enough to run the whole app.
- **Dockerized Qdrant** — the provided `docker-compose.yml` spins up Qdrant with a persistent volume in one command.

---

## 🏗 Architecture

```
Browser (vanilla HTML/CSS/JS)
        │  fetch() calls
        ▼
FastAPI backend (backend/src/main.py)
        │
        ├── endpoints/
        │     ├── health.py        → GET /api/health  (liveness + token usage totals)
        │     ├── session.py       → POST/GET /api/session  (create/fetch a chat session)
        │     ├── document.py      → POST /api/upload, DELETE /api/documents/...
        │     └── chatbot.py       → POST /api/chat  (also serves the static frontend)
        ├── core/
        │     ├── document_processor.py → load PDF/DOCX, split into chunks
        │     ├── vector_store.py       → Qdrant collection per session (add/delete/search)
        │     └── session_manager.py    → in-memory session registry + Qdrant-backed recovery
        ├── llm/
        │     └── qa_chain.py      → LangChain prompt + LLM call, grounded-only logic, token tracking
        ├── schemas/
        │     └── models.py        → Pydantic request/response schemas
        └── utils/                 → shared logic used by every module above
              ├── config.py        → env-driven settings (Settings/get_settings)
              ├── constants.py     → provider names, default models, shared strings
              ├── exceptions.py    → typed exception hierarchy (no generic Exception)
              ├── logger.py        → one consistent logging setup for the whole app
              └── token_tracker.py → safe, provider-agnostic LLM token usage tracker
                                            │
                                            ▼
                                   Qdrant (vector database)
                     one collection per session: "rag_session_<session_id>"
```

**Request flow for a question:**
1. Embed the question and run a cosine-similarity query against the session's Qdrant collection.
2. Drop any retrieved chunk below `SIMILARITY_SCORE_THRESHOLD` — if nothing survives, immediately return the "no context" message *without calling the LLM*.
3. Otherwise, feed the surviving chunks into a strict system prompt ("answer ONLY from this context, otherwise reply with the exact fallback sentence") and call the LLM.
4. Log the LLM call's token usage (see below), then return the answer plus the source chunks/pages used.

This two-layer defense (retrieval threshold + prompt constraint) is what
keeps the bot from hallucinating on out-of-scope questions.

---

## 📁 Project structure

```
rag-chatbot-agent/
├── backend/
│   ├── src/
│   │   ├── main.py                 # FastAPI app, router wiring, lifespan/scheduler
│   │   ├── endpoints/               # HTTP route handlers
│   │   │   ├── health.py
│   │   │   ├── session.py
│   │   │   ├── document.py
│   │   │   └── chatbot.py
│   │   ├── core/                    # domain logic
│   │   │   ├── document_processor.py
│   │   │   ├── vector_store.py
│   │   │   └── session_manager.py
│   │   ├── llm/
│   │   │   └── qa_chain.py          # LangChain RAG chain (Gemini/OpenAI/Anthropic)
│   │   ├── schemas/
│   │   │   └── models.py            # Pydantic request/response schemas
│   │   └── utils/                   # shared logic (config, constants, exceptions, logger, token_tracker)
│   └── storage/                     # local file storage / embedded Qdrant data
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
├── pyproject.toml                   # uv project + dependency definitions (root level)
├── .env.example                     # copy to .env at the root and fill in your values
├── Dockerfile                       # root level - builds backend/src into a deployable image
├── docker-compose.yml               # starts Qdrant (used for local/F5/uv development)
├── .devcontainer/                   # Dev Container definition (VS Code "Reopen in Container")
├── .vscode/                         # launch.json (F5 debugging) + settings.json
└── README.md
```

---

## ✅ Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/) installed (manages the Python version and virtual environment for you) — needed for **every** non-devcontainer run mode below.
- [Docker](https://docs.docker.com/get-docker/) + Docker Compose — needed to run Qdrant (or the Dev Container).
- An API key for at least one LLM provider (Gemini is the default and has a free tier — see [Getting a Gemini API key](#-getting-a-gemini-api-key)).

`.env`, `pyproject.toml`, and the `Dockerfile` all live at the **project
root** (not inside `backend/`), so every command below is run from the repo
root unless stated otherwise.

```bash
cd rag-chatbot-agent
cp .env.example .env
# edit .env and set GOOGLE_API_KEY (get one free at https://aistudio.google.com/apikey)
```

---

## 🐳 Step 1 — Start Qdrant (needed for every run mode below)

The provided `docker-compose.yml` starts **only Qdrant** (pinned to
`qdrant/qdrant:v1.18.2`), with its data persisted to a named Docker volume.
The backend itself (local, F5, or Dev Container) always talks to this same
Qdrant instance over `QDRANT_URL=http://localhost:6333` (the default in
`.env.example`).

```bash
docker compose up -d          # starts Qdrant in the background
docker compose ps             # confirm the "qdrant" service is healthy
docker compose logs -f qdrant # tail its logs
```

Verify it's up:

```bash
curl http://localhost:6333/healthz
# -> "healthz check passed"
```

Qdrant's REST API is on `6333` and its gRPC API on `6334`. Data survives
container restarts because it's written to the `qdrant_storage` named
volume. To stop it (keeping data): `docker compose stop`. To stop **and**
wipe all vector data: `docker compose down -v`.

> Don't want to run Docker at all? Set `QDRANT_URL=:memory:` (ephemeral, no
> persistence) or `QDRANT_URL=./storage/qdrant_local` (embedded, file-persisted,
> no server) in `.env` instead — see the table in the next section.

---

## 🚀 Step 2 — Run the backend

You have three equivalent ways to run the app locally. All of them expect
Qdrant to already be running (Step 1) and `.env` to exist at the project root.

### Option A — Plain `uv` commands (no IDE, no debugger)

```bash
uv sync                                                   # creates .venv/ at the project root and installs dependencies
uv run uvicorn src.main:app --app-dir backend --reload --host 0.0.0.0 --port 8000
```

`--app-dir backend` puts `backend/` on the Python path so the app's
`from src....` imports resolve correctly, without needing to `cd` into it.

Open **http://localhost:8000** — the FastAPI server also serves the
frontend, so there's nothing else to run.

### Option B — VS Code, with F5 debugging (no Dev Container)

1. Open the project root folder in VS Code and select the `uv`-managed
   interpreter at `.venv/bin/python` (created by `uv sync`, see Option A) —
   or just let VS Code prompt you.
2. Make sure Qdrant is running (Step 1) and `.env` exists at the project root.
3. Press **F5** to run with the debugger attached (breakpoints work), or
   **Ctrl+F5 / "Run Without Debugging"** to run the exact same launch
   config *without* the debugger.

Both use the `.vscode/launch.json` config, which launches `uvicorn
src.main:app --app-dir backend --reload` with `cwd` set to the project
root (so `backend/` is added to `sys.path` and the app's `from src....`
imports resolve, matching Option A) and loads env vars from the root
`.env` via `envFile`.

### Option C — VS Code Dev Container (F5 inside the container)

The Dev Container gives you a fully pre-provisioned environment (Python,
`uv`, extensions) without installing anything on your host machine.

1. Install the **Dev Containers** VS Code extension.
2. Open the project root folder in VS Code, then **"Dev Containers: Reopen
   in Container"** (Command Palette, `Ctrl+Shift+P` / `Cmd+Shift+P`). This
   builds `.devcontainer/Dockerfile` and runs `uv sync` for you
   automatically (`onCreateCommand`/`postStartCommand` in
   `.devcontainer/devcontainer.json`).
3. From your **host machine** (not inside the container), start Qdrant:
   `docker compose up -d` — the devcontainer reaches it via
   `http://host.docker.internal:6333`. Set `QDRANT_URL` in `.env`
   accordingly if you're connecting from inside the container (see the
   comment above `DEFAULT_QDRANT_URL` in `backend/src/utils/constants.py`).
4. Once the container is attached, press **F5** exactly as in Option B —
   the same `.vscode/launch.json` config is used inside the container too.

Open **http://localhost:8000** on your host (the Dev Container forwards the port automatically).

### Choosing how Qdrant runs (`QDRANT_URL` in `.env`)

| Value | Mode | Notes |
|---|---|---|
| `http://localhost:6333` (default) | Real Qdrant server | Run it with `docker compose up -d` (Step 1 above) |
| `http://host.docker.internal:6333` | Real Qdrant server, from inside a container | Use this instead of `localhost` when the backend itself is running inside the Dev Container / Docker and Qdrant is running on the host |
| `:memory:` | Ephemeral, in-process | Zero setup, but data is lost when the app stops — great for quick demos/tests |
| `./storage/qdrant_local` (any non-URL path) | Embedded, file-persisted | No server needed, data survives restarts, single-process only |

---

## 🐳 Building & running the full app as a Docker image

The root-level `Dockerfile` builds the backend (+ frontend) into a
standalone, `uv`-managed image you can run anywhere Qdrant is reachable —
useful for production-style deployment or CI, independent of the
Qdrant-only `docker-compose.yml` used for local development above.

```bash
# Build, tagging the image explicitly (avoid relying on an implicit ":latest")
docker build -t rag-chatbot-agent:1.0.0 .

# Run it, pointing at the Qdrant started in Step 1 (host networking / host.docker.internal
# lets the app container reach the Qdrant container published on the host):
docker run --rm -p 8000:8000 \
  --env-file .env \
  -e QDRANT_URL=http://host.docker.internal:6333 \
  rag-chatbot-agent:1.0.0
```

Open **http://localhost:8000**. The image's `HEALTHCHECK` hits
`/api/health` every 30s.

---

## 🔑 Getting a Gemini API key

1. Go to **https://aistudio.google.com/apikey**.
2. Sign in and click "Create API key".
3. Paste it into `.env` (project root) as `GOOGLE_API_KEY=...`.

That single key powers both the LLM (`gemini-2.5-flash` by default) and the
embeddings (`models/text-embedding-004` by default) — no other provider
account is required.

---

## ⚙️ Configuration reference (`.env`)

| Variable | Default | Description |
|---|---|---|
| `LLM_PROVIDER` | `gemini` | `gemini`, `openai`, or `anthropic` |
| `LLM_MODEL` | `gemini-2.5-flash` | Model name for the chosen provider |
| `LLM_TEMPERATURE` | `0` | Lower = more deterministic/grounded |
| `GOOGLE_API_KEY` | — | Required if `LLM_PROVIDER=gemini` or `EMBEDDING_PROVIDER=gemini` (also accepts `GEMINI_API_KEY`) |
| `OPENAI_API_KEY` | — | Required if `LLM_PROVIDER=openai` or `EMBEDDING_PROVIDER=openai` |
| `ANTHROPIC_API_KEY` | — | Required if `LLM_PROVIDER=anthropic` |
| `EMBEDDING_PROVIDER` | `gemini` | `gemini` or `openai` (both API-key based) |
| `EMBEDDING_MODEL` | `models/text-embedding-004` | Embedding model name |
| `QDRANT_URL` | `http://localhost:6333` | Server URL, `:memory:`, or a local path (see table above) |
| `QDRANT_API_KEY` | — | Only needed for Qdrant Cloud / secured deployments |
| `QDRANT_COLLECTION_PREFIX` | `rag_session_` | Each session's collection is named `<prefix><session_id>` |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `1000` / `150` | Text splitting parameters |
| `RETRIEVAL_TOP_K` | `4` | Chunks retrieved per question |
| `SIMILARITY_SCORE_THRESHOLD` | `0.2` | Minimum relevance (0-1) to consider a chunk usable |
| `PERSIST_SESSIONS` | `true` | `true`: expired sessions are only forgotten from memory, their Qdrant data stays recoverable. `false`: their Qdrant collection is also deleted. |
| `SESSION_TTL_MINUTES` | `720` | Auto-cleanup of inactive sessions |
| `MAX_FILE_SIZE_MB` | `25` | Per-file upload limit |
| `LOG_LEVEL` | `INFO` | Logging verbosity (`DEBUG`, `INFO`, `WARNING`, ...) |

> **API-key only, by design.** This project intentionally has no local/offline
> embeddings option — `EMBEDDING_PROVIDER` supports `gemini` or `openai` only,
> both calling out to the provider's embeddings API. This keeps the
> dependency footprint (and `uv sync` time) small: earlier revisions also
> supported a local `huggingface` embeddings provider via
> `langchain-huggingface` + `sentence-transformers`, but that pulls in
> `torch` (plus, on Linux, several NVIDIA CUDA wheels as transitive
> dependencies) which alone can put `.venv` in the multi-GB range and make
> `uv sync` take several minutes. If you need a free/offline embeddings
> option, add those two packages back to `pyproject.toml` and reintroduce a
> `EMBEDDING_PROVIDER_HUGGINGFACE` branch in `core/vector_store.py`'s
> `get_embeddings()`.

---

## 🔌 API reference

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/session` | Create a new chat session |
| `GET` | `/api/session/{session_id}` | Fetch session + document list |
| `POST` | `/api/upload` | Upload files (`multipart/form-data`: `session_id`, `files[]`) |
| `DELETE` | `/api/documents/{session_id}/{doc_id}` | Remove one document |
| `POST` | `/api/chat` | `{ "session_id": "...", "question": "..." }` → grounded answer |
| `GET` | `/api/health` | Liveness probe + running token-usage totals |

Interactive Swagger docs are available at **`/docs`** once the server is running.

---

## 📊 Token Tracking

Every LLM call made in `llm/qa_chain.py` is logged and accumulated by
`backend/src/utils/token_tracker.py`:

- After each `llm.invoke(...)` call, `token_tracker.track(response, context=...)` extracts input/output/total token counts from the response (LangChain's normalized `usage_metadata`, with a fallback to raw provider `response_metadata` for older integrations).
- It logs a line per call (`Token usage [chat:gemini:gemini-2.5-flash]: input=... output=... total=...`) plus the running process-wide totals, and keeps those totals in memory.
- The current running totals are exposed at `GET /api/health` under `"token_usage"`.
- **Failure isolation**: if usage data can't be found or extraction raises for any reason, `token_tracker.track()` catches the error, logs a `WARNING` (not an `ERROR`), and returns `None` — it never raises, so a token-tracking problem can never fail a chat request.

---

## 🔧 Extending for production

- **Vector store scaling**: point `QDRANT_URL` at a managed Qdrant Cloud cluster, or a self-hosted multi-node Qdrant deployment, for high availability and horizontal scale — no code changes needed.
- **Session store**: replace the in-memory `SessionManager` registry with Redis or a database so session metadata is visible across multiple backend replicas (Qdrant itself is already shareable across replicas).
- **Auth**: add API-key or JWT auth middleware in front of `/api/*`.
- **Streaming answers**: swap `llm.invoke()` for `llm.stream()` and use Server-Sent Events / WebSockets for token-by-token responses.
- **Observability**: add LangSmith tracing (`LANGCHAIN_TRACING_V2=true`) to inspect retrieval + generation steps, or export `token_tracker` totals to a metrics backend (Prometheus, StatsD) instead of just logging them.
- **File storage**: persist original uploaded files (e.g., to S3) if you need re-processing or audit trails.
- **Adding a new LLM/embedding provider**: add its name to `backend/src/utils/constants.py`, a branch in `_get_llm()` (`llm/qa_chain.py`) or `get_embeddings()` (`core/vector_store.py`), and add the corresponding `langchain-*` package to `pyproject.toml`.

---

## ❓ How out-of-context questions are handled

Example:

> **Q:** Who won the FIFA World Cup in 2022?
> **A:** I don't have enough context in the uploaded document(s) to answer that question.

This happens because either (a) no retrieved chunk clears the similarity
threshold, or (b) the LLM itself determines the retrieved context doesn't
answer the question and is instructed to return that exact sentence — both
paths are surfaced to the UI with `grounded: false`, and neither one counts
against the LLM token totals for path (a), since the LLM is never called.
