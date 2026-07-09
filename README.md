# AI-First HCP CRM — Log Interaction Module

A working demo of the "Log HCP Interaction" screen: a structured form and a
conversational AI assistant that both write to the **same** interaction
record, backed by a LangGraph agent running on Groq.

## Architecture

```
React (Redux Toolkit)  <-->  FastAPI  <-->  LangGraph agent  <-->  Groq API
        |                        |
   form + chat UI          Postgres / MySQL
                          (SQLite fallback for
                           zero-setup demo)
```

### Why this shape

- **Same Redux store, two input methods.** The form and the chat panel both
  read/write `interaction` slice state. When the AI extracts a field, it's
  merged in via `fieldsMergedFromAgent` — never overwriting something the rep
  already typed.
- **Two Groq models, used for different reasons** (`backend/app/groq_client.py`):
  - `gemma2-9b-it` — small and fast. Runs on **every** chat turn to pull
    structured fields (HCP name, topics, sentiment, etc.) out of free text,
    and to write the short confirmation/clarifying reply. Latency here
    directly affects how "live" the chat feels.
  - `llama-3.3-70b-versatile` — bigger and slower. Only invoked when the
    input looks like a long dictation/voice-note transcript (60+ words),
    to condense rambling speech into clean discussion points before
    extraction runs. Using the small model for that step tends to drop
    detail; using the big model for every short turn wastes latency.
- **LangGraph, not a single prompt.** The agent is a small state graph
  (`backend/app/agent.py`) so each concern is a separate, testable node:
  `classify_input → [summarize] → extract_fields → validate → respond`.
  This is what lets the assignment's requirement — "conversational OR
  form, same underlying data" — actually work: `extract_fields` merges
  into `current_form` sent up from Redux on every call.

## Project layout

```
backend/
  app/
    main.py         FastAPI app: /api/hcps, /api/interactions, /api/chat
    agent.py        LangGraph state graph (the core AI logic)
    groq_client.py  Groq API wrapper, model selection
    models.py       SQLAlchemy models (HCP, Interaction)
    schemas.py      Pydantic request/response contracts
    database.py     DB engine — Postgres/MySQL via DATABASE_URL, else SQLite
  seed_data.py      Populates a few sample HCPs
  requirements.txt
  .env.example

frontend/
  src/
    store/          Redux Toolkit slices: interactionSlice, chatSlice
    components/
      LogInteractionForm.jsx   structured form (left panel)
      AIChatPanel.jsx          chat UI (right panel), calls /api/chat
    api/client.js    axios wrapper
  index.html         Google Inter font loaded here
```

## Running it

### 1. Backend

```bash
cd backend
python3 -m venv venv && source venv/bin/activate   # optional but recommended
pip install -r requirements.txt
cp .env.example .env
# edit .env and paste your Groq key from https://console.groq.com/keys
python seed_data.py     # adds a few sample HCPs so the search box has data
uvicorn app.main:app --reload --port 8000
```

By default this uses a local SQLite file (`hcp_crm.db`) — no Postgres/MySQL
setup needed to try the demo. To point at real Postgres or MySQL, set
`DATABASE_URL` in `.env` (examples are in the file) and install the matching
driver (`psycopg2-binary` is already in requirements; for MySQL add
`pymysql`).

### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env    # points VITE_API_URL at the backend
npm run dev
```

Open http://localhost:5173.

## Try it

Type into the AI Assistant panel, e.g.:

> Met Dr. Aditya Sharma today, discussed Prodo-X efficacy in diabetic
> patients, he seemed positive, shared a brochure and samples

The agent will extract `hcp_name`, `topics_discussed`, `sentiment`,
`materials_shared`, fill the form fields on the left in real time, and reply
in the chat confirming what it captured (or ask for whatever's still
missing — `hcp_name` and `interaction_type` are the required fields).

Paste a long, rambling paragraph (60+ words) and you'll see the
`llama-3.3-70b-versatile` summarization step kick in first before
extraction — check the backend logs / add a print in `agent.py` if you want
to see the intermediate condensed text.

## Extending this

- Add a `voice_note` mode: transcribe audio client-side (or via a Groq
  Whisper endpoint) and pipe the transcript into the same `/api/chat`
  endpoint — the long-input path already exists for it.
- Add a `clarify` loop: right now `respond` asks one question in text: a
  real product would re-render the form's next-clicked field instead.
- Swap `gemma2-9b-it` for a fine-tuned/smaller model once you have labeled
  extraction data from real reps — the node boundary makes this a one-line
  change in `groq_client.py`.
