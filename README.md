# My AI Copilot

A cloud-ready, Copilot-style AI assistant website. It runs on **Python (FastAPI)** with the **Groq API**,
stores chat history in a database (**SQLite** locally, **PostgreSQL** in the cloud) and has a responsive web
interface that works on laptops and phones.

## Features

| Area | What you get |
|---|---|
| **AI chat** | Copilot-style chat, live streaming answers, "Thinking…" indicator, Markdown, tables, code blocks with copy button, stop button, new chat |
| **Groq integration** | All AI calls go through the Python backend. The API key lives only in server environment variables and is never sent to the browser |
| **Chat history** | Every conversation is saved. Search, reopen and continue old chats, rename, delete one chat or clear all history |
| **PDF assistant** | Upload a PDF (button or drag-and-drop). The text is extracted on the server and used to answer questions, with page references. One-tap *Summarize*, *Key points*, *Explain simply* and *Make a quiz* |
| **Voice** | Microphone button records your question and turns it into text with Groq Whisper (works in Chrome, Edge, Safari and Firefox). *Read aloud* on every answer, plus an auto read-aloud toggle |
| **Downloads** | Download any single response (TXT/PDF) or the whole conversation (TXT/PDF) |
| **UI** | Sidebar history, central chat, bottom composer, light/dark theme, mobile slide-out menu |
| **Cloud** | Dockerfile, Render blueprint, Procfile, health check, PostgreSQL support, rate limiting |

Each browser gets an anonymous ID stored in `localStorage`, so every visitor only sees **their own** chats,
with no sign-up needed. (This is privacy separation, not a login. See *Going further*.)

---

## Project structure

```
my-ai-copilot/
├── app/
│   ├── main.py          # FastAPI app: API routes, streaming, uploads, exports
│   ├── ai.py            # Groq client: chat streaming + Whisper speech-to-text
│   ├── database.py      # SQLAlchemy models (chats, messages, documents)
│   ├── pdf_utils.py     # PDF text extraction + relevant-passage retrieval
│   ├── exporter.py      # TXT / PDF export
│   ├── config.py        # Settings from environment variables
│   ├── fonts/           # DejaVu fonts for Unicode PDF export
│   └── static/          # Frontend: index.html, styles.css, app.js, vendor/
├── tests/test_app.py    # API tests (Groq mocked)
├── requirements.txt
├── .env.example
├── Dockerfile
├── render.yaml          # Render one-click blueprint
└── Procfile             # Railway / Heroku-style start command
```

---

## 1. Get a Groq API key

1. Go to <https://console.groq.com/keys> and sign in (free).
2. Click **Create API Key** and copy it. Keep it secret.

## 2. Run on your computer

Requirements: **Python 3.10+**.

```bash
cd my-ai-copilot
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env          # Windows: copy .env.example .env
# open .env and paste your key:  GROQ_API_KEY=gsk_...

uvicorn app.main:app --reload
```

Open <http://localhost:8000>. Chats are saved to `data/copilot.db` (SQLite).

> The microphone works on `localhost` and on any `https://` site. Browsers block it on plain `http://` addresses.

Run the tests (no API key needed):

```bash
pip install pytest httpx
pytest -q
```

---

## 3. Deploy to the cloud

### Step A: a persistent database (recommended)

Most free cloud hosts wipe their local disk when they restart, which would delete an SQLite database. For history
that survives restarts and redeploys, use a free managed **PostgreSQL** database:

- **Neon** (<https://neon.tech>) or **Supabase** (<https://supabase.com>): create a project and copy the connection string,
  e.g. `postgresql://user:password@ep-xxx.neon.tech/neondb?sslmode=require`

Set it as `DATABASE_URL`. The app creates its tables automatically on first start. (`postgres://` and
`postgresql://` URLs are both accepted.)

### Step B: put the code on GitHub

```bash
cd my-ai-copilot
git init && git add . && git commit -m "My AI Copilot"
# create an empty repo on github.com, then:
git remote add origin https://github.com/<you>/my-ai-copilot.git
git push -u origin main
```

`.env` is in `.gitignore`, so your key is never committed.

### Option 1: Render (free tier, easiest)

1. Go to <https://dashboard.render.com> → **New → Blueprint** → pick your repo (it reads `render.yaml`).
2. When asked, fill in **GROQ_API_KEY** and **DATABASE_URL**. Render stores them as secrets.
3. Click **Apply**. After the build you get a link like `https://my-ai-copilot.onrender.com`. Share it!

Prefer the manual route? **New → Web Service** → your repo, then:
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Environment: add `GROQ_API_KEY` and `DATABASE_URL`

(Free Render services go to sleep after inactivity; the first visit afterwards takes ~30–60 s to wake up.)

### Option 2: Railway

1. <https://railway.app> → **New Project → Deploy from GitHub repo**.
2. Optional: **+ New → Database → PostgreSQL**, then in your web service add a variable
   `DATABASE_URL = ${{Postgres.DATABASE_URL}}`.
3. Add `GROQ_API_KEY` under **Variables**. Railway uses the `Procfile`/`Dockerfile` automatically.
4. **Settings → Networking → Generate Domain** to get your public link.

### Option 3: Any Docker host (Google Cloud Run, Fly.io, Azure, AWS, a VPS)

```bash
docker build -t my-ai-copilot .
docker run -p 8000:8000 -e GROQ_API_KEY=gsk_... -e DATABASE_URL=postgresql://... my-ai-copilot
```

Google Cloud Run example:

```bash
gcloud run deploy my-ai-copilot --source . --region asia-south1 --allow-unauthenticated \
  --set-env-vars DATABASE_URL=postgresql://... \
  --set-secrets GROQ_API_KEY=groq-api-key:latest   # store the key in Secret Manager first
```

To keep **SQLite** on a Docker host with a persistent volume instead of Postgres, mount a volume at `/app/data`:
`docker run -v copilot-data:/app/data ...`

### After deploying: quick check

- `https://<your-app>/api/health` returns `{"status":"ok"}` (database connected).
- The sidebar footer shows the model name with a **green dot**. A red dot with *API key missing* means `GROQ_API_KEY` isn't set.
- API docs: `https://<your-app>/api/docs`.

---

## Configuration (environment variables)

| Variable | Default | Purpose |
|---|---|---|
| `GROQ_API_KEY` | (required) | Your Groq key (server-side only) |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Chat model. Any current model from <https://console.groq.com/docs/models>, e.g. `openai/gpt-oss-120b` |
| `GROQ_WHISPER_MODEL` | `whisper-large-v3-turbo` | Speech-to-text model |
| `DATABASE_URL` | SQLite file in `data/` | PostgreSQL URL for cloud persistence |
| `APP_NAME` | `My AI Copilot` | Name shown in the UI and exports |
| `SYSTEM_PROMPT` | built-in | The assistant's personality/instructions |
| `TEMPERATURE` / `MAX_OUTPUT_TOKENS` | `0.6` / `2048` | Generation settings |
| `MAX_PDF_MB` | `15` | Upload size limit |
| `DOC_CONTEXT_CHARS` | `14000` | How much PDF text goes with each question (keep lower on Groq's free tier) |
| `HISTORY_MESSAGES` / `HISTORY_CHARS` | `20` / `12000` | How much earlier conversation is sent to the model |
| `RATE_LIMIT_PER_MINUTE` | `20` | Per-visitor message limit |

## How the PDF assistant works

Text is extracted with `pypdf` and stored with the chat. Small documents are sent to the model whole. For
long documents, the app picks the most relevant passages for your question (BM25 keyword ranking). For
"summarize / overview" requests it samples sections from across the whole file. Scanned image-only PDFs have
no text layer and are rejected with a clear message.

## Notes and limits

- **Run one server process** (the default start commands do). The stop button and rate limiter keep their state in memory.
- **PDF export fonts:** exports use DejaVu fonts (Latin, Greek, Cyrillic and more). For Hindi or other scripts in PDF
  exports, put a font such as `NotoSansDevanagari-Regular.ttf` into `app/fonts/` and `pip install uharfbuzz`.
  It is picked up automatically. TXT exports always keep every character.
- **Read-aloud** uses the browser's built-in voices, so the voice quality depends on the device (Edge and Chrome have good "Natural" voices).
- **Groq free tier** has per-minute token limits. If you see "rate limit reached", wait a moment or lower `DOC_CONTEXT_CHARS`.

## Going further

- **User accounts:** add a login (e.g. Auth0, Clerk or Supabase Auth) and use the user's ID in place of the anonymous `X-Client-Id`.
- **Custom domain:** Render, Railway and Cloud Run all let you attach your own domain with free HTTPS.
