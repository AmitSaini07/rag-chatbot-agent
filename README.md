# Email Agent

An agentic AI that **researches a client, maps our AI services to their needs, and writes a personalized, human-sounding email** that follows your company SOP.

Built with **LangGraph · FastAPI · Pydantic · OpenAI · Gemini · uv**.

---

## 1. What it does

You give it 2 documents:

| Input | Contains |
|---|---|
| **SOP document** | Our services (Agentic AI, ReAct agents...) + email rules (subject word count, paragraphs, tone, forbidden phrases) |
| **Client data document** | Name, company, website, LinkedIn URL, location, etc. |

It returns a ready-to-send email plus the insights behind it.

### Workflow

```
 SOP + Client docs
        |
 1. parse_documents   LLM extracts services, rules and client profile (Pydantic)
        |
 2. deep_research     Website + LinkedIn snippets + News + Stocks + Web search (in parallel)
        |
 3. analyze_client    LLM builds pain points, growth signals, personalization hooks
        |
 4. map_services      LLM matches OUR services to THEIR needs (with evidence)
        |
 5. write_email  <-------------+
        |                      |  rewrite with the issues as feedback
 6. check_email  --- fails ----+  (max MAX_REWRITE_ATTEMPTS times)
        |
      Email
```

Step 6 is plain Python (`validator.py`), so SOP rules like "subject = 4-8 words" are **guaranteed by code**, not just requested from the LLM.

---

## 2. Quick start

```bash
# 1. Install uv (https://docs.astral.sh/uv/)
curl -LsSf https://astral.sh/uv/install.sh | sh        # Windows: powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# 2. Install dependencies (creates .venv automatically)
uv sync

# 3. Add your API keys
cp .env.example .env        # then edit .env

# 4a. Run from the command line (uses the sample files)
uv run email-agent --sop sample_data/sop.md --client sample_data/client.md

# 4b. ...or start the API
uv run uvicorn email_agent.api.main:app --reload
# open http://127.0.0.1:8000/docs
```

You need at least ONE key: `OPENAI_API_KEY` or `GEMINI_API_KEY`. If you set both, the second is used automatically as a **fallback** when the first fails.

---

## 3. API

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/generate-email` | Upload `sop_file` + `client_file` (pdf/docx/txt/md/json/csv). Optional form field `provider` = `openai` or `gemini` |
| POST | `/generate-email/text` | Same, but send JSON: `{"sop_text": "...", "client_text": "...", "provider": "gemini"}` |

Example:

```bash
curl -X POST http://127.0.0.1:8000/generate-email \
  -F "sop_file=@sample_data/sop.md" \
  -F "client_file=@sample_data/client.md" \
  -F "provider=openai"
```

Response (shortened):

```json
{
  "email_text": "Subject: ...\n\nHi Satya,\n\n...",
  "validation": {"passed": true, "issues": []},
  "insights": {"business_summary": "...", "personalization_hooks": ["..."]},
  "service_mapping": {"primary_pitch": "...", "matches": [...]},
  "research_sources": ["https://..."],
  "rewrite_attempts": 0
}
```

---

## 4. Project structure

```
email-agent/
├── pyproject.toml            # dependencies + `email-agent` command (uv)
├── .env.example              # copy to .env
├── sample_data/              # example SOP + client docs
├── tests/                    # pytest (no API keys needed)
└── src/email_agent/
    ├── config.py             # settings from .env
    ├── schemas.py            # ALL Pydantic models  <-- start reading here
    ├── prompts.py            # ALL LLM instructions <-- tune the agent here
    ├── llm.py                # ask_structured(): OpenAI/Gemini + fallback
    ├── document_loader.py    # pdf/docx/txt -> text
    ├── research.py           # runs all tools in parallel
    ├── validator.py          # SOP rule checker (plain Python)
    ├── service.py            # generate_email(): used by API + CLI
    ├── cli.py                # command line
    ├── tools/                # website.py, search.py (LinkedIn+web), news.py, stocks.py
    ├── graph/
    │   ├── state.py          # shared state
    │   ├── nodes.py          # one function per step
    │   └── workflow.py       # wires nodes into the LangGraph
    └── api/main.py           # FastAPI app
```

**Suggested reading order:** `schemas.py` → `graph/workflow.py` → `graph/nodes.py` → `prompts.py` → `tools/*` → `validator.py`.

---

## 5. How to extend

| I want to... | Do this |
|---|---|
| Add a research source (e.g. Crunchbase, GitHub) | Create `tools/mytool.py` returning `list[ResearchItem]`, add one line in `research.py` |
| Add a new SOP rule | Add a field to `EmailRules` in `schemas.py`, a check in `validator.py` |
| Change the writing style | Edit `WRITE_EMAIL` in `prompts.py` |
| Add a workflow step (e.g. human approval, send via SMTP) | Add a function in `nodes.py`, register it in `workflow.py` |
| Use a different model | Change `OPENAI_MODEL` / `GEMINI_MODEL` in `.env` |

---

## 6. Tests

```bash
uv run --group dev pytest
```

The workflow test replaces the LLM and the internet with fakes, so it runs offline and free.

---

## 7. Important notes

- **LinkedIn:** it blocks scraping and its terms forbid it. This project only reads *public search snippets* about the profile/company. For richer LinkedIn data, use an official/licensed provider and add it as a new tool.
- **Private companies** have no stock data, and some sites block bots. The agent handles this: missing sources are skipped and noted in `insights.confidence_notes`.
- **No hallucinated facts:** the prompts only allow facts from the research, and `facts_used` in the email lists what was referenced. Always give the email a quick human read before sending.
- **Respect privacy and anti-spam laws** (GDPR, CAN-SPAM, etc.) when emailing people.
- Models: defaults are `gpt-4o` and `gemini-2.5-flash`; change them in `.env` if your account uses different names.
