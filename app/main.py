"""My AI Copilot - FastAPI backend.

Serves the web UI and a JSON API for chats, AI streaming (Groq), PDF Q&A, voice
transcription and conversation exports.
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import iterate_in_threadpool
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from . import ai, exporter, pdf_utils
from .config import settings
from .database import Chat, Document, Message, SessionLocal, get_db, init_db, utcnow

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("copilot")

STATIC_DIR = Path(__file__).resolve().parent / "static"

@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    log.info("Database ready. Model: %s. Groq key configured: %s", settings.GROQ_MODEL, bool(settings.GROQ_API_KEY))
    yield


app = FastAPI(title=settings.APP_NAME, docs_url="/api/docs", redoc_url=None, lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Permissions-Policy", "microphone=(self)")
    return response


# ------------------------------------------------------------------ helpers
CLIENT_ID_RE = re.compile(r"^[A-Za-z0-9-]{8,64}$")


def client_id(x_client_id: str = Header(default="")) -> str:
    """Anonymous per-browser identity so each visitor only sees their own chats."""
    if not CLIENT_ID_RE.match(x_client_id or ""):
        raise HTTPException(400, "Missing or invalid X-Client-Id header.")
    return x_client_id


_hits: dict[str, deque] = defaultdict(deque)
_active_streams: dict[str, threading.Event] = {}
_background_tasks: set = set()


def rate_limit(key: str) -> None:
    now = time.monotonic()
    q = _hits[key]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= settings.RATE_LIMIT_PER_MINUTE:
        raise HTTPException(429, "Too many requests. Please wait a minute and try again.")
    q.append(now)


def get_chat(db: Session, chat_id: str, cid: str) -> Chat:
    chat = db.get(Chat, chat_id)
    if not chat or chat.client_id != cid:
        raise HTTPException(404, "Chat not found.")
    return chat


def msg_dict(m: Message) -> dict:
    return {"id": m.id, "role": m.role, "content": m.content, "created_at": m.created_at.isoformat()}


def doc_dict(d: Document) -> dict:
    return {"id": d.id, "filename": d.filename, "pages": d.pages, "chars": len(d.text)}


def make_title(text: str) -> str:
    t = re.sub(r"\s+", " ", text).strip()
    return (t[:57] + "...") if len(t) > 60 else (t or "New chat")


# ------------------------------------------------------------------ pages & meta
@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"status": "ok"}


@app.get("/api/config")
def config():
    return {
        "app_name": settings.APP_NAME,
        "model": settings.GROQ_MODEL,
        "ai_ready": bool(settings.GROQ_API_KEY),
        "max_pdf_mb": settings.MAX_PDF_MB,
        "max_message_chars": settings.MAX_MESSAGE_CHARS,
    }


# ------------------------------------------------------------------ chats
class ChatCreate(BaseModel):
    title: str | None = Field(default=None, max_length=200)


class ChatUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class MessageIn(BaseModel):
    content: str = Field(min_length=1)


@app.get("/api/chats")
def list_chats(cid: str = Depends(client_id), db: Session = Depends(get_db)):
    counts = (
        select(Message.chat_id, func.count(Message.id).label("n")).group_by(Message.chat_id).subquery()
    )
    rows = db.execute(
        select(Chat, func.coalesce(counts.c.n, 0))
        .outerjoin(counts, counts.c.chat_id == Chat.id)
        .where(Chat.client_id == cid)
        .order_by(Chat.updated_at.desc())
        .limit(300)
    ).all()
    return [
        {"id": c.id, "title": c.title, "updated_at": c.updated_at.isoformat(), "message_count": n}
        for c, n in rows
    ]


@app.post("/api/chats", status_code=201)
def create_chat(body: ChatCreate | None = None, cid: str = Depends(client_id), db: Session = Depends(get_db)):
    chat = Chat(client_id=cid, title=(body.title.strip() if body and body.title else "New chat"))
    db.add(chat)
    db.commit()
    return {"id": chat.id, "title": chat.title, "updated_at": chat.updated_at.isoformat(), "message_count": 0}


@app.get("/api/chats/{chat_id}")
def read_chat(chat_id: str, cid: str = Depends(client_id), db: Session = Depends(get_db)):
    chat = get_chat(db, chat_id, cid)
    return {
        "id": chat.id,
        "title": chat.title,
        "updated_at": chat.updated_at.isoformat(),
        "messages": [msg_dict(m) for m in chat.messages],
        "documents": [doc_dict(d) for d in chat.documents],
    }


@app.patch("/api/chats/{chat_id}")
def rename_chat(chat_id: str, body: ChatUpdate, cid: str = Depends(client_id), db: Session = Depends(get_db)):
    chat = get_chat(db, chat_id, cid)
    chat.title = body.title.strip()
    db.commit()
    return {"id": chat.id, "title": chat.title}


@app.delete("/api/chats/{chat_id}", status_code=204)
def delete_chat(chat_id: str, cid: str = Depends(client_id), db: Session = Depends(get_db)):
    chat = get_chat(db, chat_id, cid)
    db.delete(chat)
    db.commit()
    return Response(status_code=204)


@app.delete("/api/chats", status_code=204)
def delete_all_chats(cid: str = Depends(client_id), db: Session = Depends(get_db)):
    ids = db.scalars(select(Chat.id).where(Chat.client_id == cid)).all()
    if ids:
        db.execute(delete(Message).where(Message.chat_id.in_(ids)))
        db.execute(delete(Document).where(Document.chat_id.in_(ids)))
        db.execute(delete(Chat).where(Chat.id.in_(ids)))
        db.commit()
    return Response(status_code=204)


# ------------------------------------------------------------------ AI messaging
def build_prompt(db: Session, chat: Chat, user_text: str, exclude_id: int) -> list[dict]:
    messages: list[dict] = [{"role": "system", "content": settings.SYSTEM_PROMPT}]

    if chat.documents:
        context = pdf_utils.build_context(
            user_text, [(d.filename, d.text) for d in chat.documents], settings.DOC_CONTEXT_CHARS
        )
        names = ", ".join(d.filename for d in chat.documents)
        messages.append({
            "role": "system",
            "content": (
                f"The user has uploaded PDF document(s): {names}. Use the document text below to answer "
                "questions about it. Cite page numbers like (p. 3) when helpful, using the [Page N] markers. "
                "If the answer is not in the provided text, say so, and then answer from general knowledge "
                "only if appropriate, making clear which is which.\n\n" + context
            ),
        })

    history = db.scalars(
        select(Message)
        .where(Message.chat_id == chat.id, Message.id != exclude_id)
        .order_by(Message.id.desc())
        .limit(settings.HISTORY_MESSAGES)
    ).all()
    budget, kept = settings.HISTORY_CHARS, []
    for m in history:  # newest first
        if budget - len(m.content) < 0 and kept:
            break
        budget -= len(m.content)
        kept.append({"role": m.role, "content": m.content[: settings.HISTORY_CHARS]})
    messages.extend(reversed(kept))
    messages.append({"role": "user", "content": user_text})
    return messages


def _event(**data) -> str:
    return json.dumps(data, ensure_ascii=False) + "\n"


@app.post("/api/chats/{chat_id}/messages")
def send_message(
    chat_id: str, body: MessageIn, request: Request, cid: str = Depends(client_id), db: Session = Depends(get_db)
):
    text = body.content.strip()
    if not text:
        raise HTTPException(422, "Message is empty.")
    if len(text) > settings.MAX_MESSAGE_CHARS:
        raise HTTPException(413, f"Message is too long (max {settings.MAX_MESSAGE_CHARS} characters).")
    rate_limit(f"msg:{cid}")

    chat = get_chat(db, chat_id, cid)
    user_msg = Message(chat_id=chat.id, role="user", content=text)
    db.add(user_msg)
    if chat.title == "New chat":
        chat.title = make_title(text)
    chat.updated_at = utcnow()
    db.commit()

    prompt = build_prompt(db, chat, text, exclude_id=user_msg.id)
    user_msg_data, title = msg_dict(user_msg), chat.title

    stop_event = threading.Event()
    _active_streams[chat_id] = stop_event

    async def produce(queue: asyncio.Queue) -> None:
        """Generate the reply independently of the HTTP connection, so it is always saved."""
        parts: list[str] = []
        error: str | None = None
        saved = None
        source = ai.stream_chat(prompt)
        try:
            # The Groq SDK is synchronous; pull chunks in a worker thread so the server stays responsive.
            async for delta in iterate_in_threadpool(source):
                parts.append(delta)
                queue.put_nowait(("delta", delta))
                if stop_event.is_set() or await request.is_disconnected():
                    break  # user pressed "stop" or closed the tab
        except ai.AIError as exc:
            error = str(exc)
        except Exception:  # pragma: no cover
            log.exception("Unexpected streaming error")
            error = "Something went wrong while generating the answer."
        finally:
            try:
                source.close()  # stop pulling tokens from Groq
            except Exception:
                pass
            try:
                saved = _save_reply(chat_id, "".join(parts).strip(), error, user_msg_data["id"])
            except Exception:  # pragma: no cover
                log.exception("Could not save reply")
            if _active_streams.get(chat_id) is stop_event:
                _active_streams.pop(chat_id, None)
            queue.put_nowait(("end", error, saved))

    async def generate():
        queue: asyncio.Queue = asyncio.Queue()
        task = asyncio.create_task(produce(queue))
        _background_tasks.add(task)
        task.add_done_callback(_background_tasks.discard)
        yield _event(type="start", user_message=user_msg_data, title=title)
        while True:
            item = await queue.get()
            if item[0] == "delta":
                yield _event(type="delta", text=item[1])
                continue
            _, error, saved = item
            if error:
                yield _event(type="error", message=error, rollback=saved is None)
            else:
                yield _event(type="done", message=saved)
            break

    return StreamingResponse(
        generate(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/api/chats/{chat_id}/stop", status_code=204)
def stop_generation(chat_id: str, cid: str = Depends(client_id), db: Session = Depends(get_db)):
    get_chat(db, chat_id, cid)
    ev = _active_streams.get(chat_id)
    if ev:
        ev.set()
    return Response(status_code=204)


def _save_reply(chat_id: str, reply: str, error: str | None, user_msg_id: int) -> dict | None:
    with SessionLocal() as s:
        if reply:
            m = Message(chat_id=chat_id, role="assistant", content=reply)
            s.add(m)
            c = s.get(Chat, chat_id)
            if c:
                c.updated_at = utcnow()
            s.commit()
            return msg_dict(m)
        if error:  # nothing generated: roll back the user message so it can be retried
            um = s.get(Message, user_msg_id)
            if um:
                s.delete(um)
                s.commit()
        return None


# ------------------------------------------------------------------ PDFs
@app.post("/api/chats/{chat_id}/documents", status_code=201)
async def upload_pdf(
    chat_id: str, file: UploadFile = File(...), cid: str = Depends(client_id), db: Session = Depends(get_db)
):
    chat = get_chat(db, chat_id, cid)
    name = Path(file.filename or "document.pdf").name[:255]
    data = await file.read(settings.MAX_PDF_MB * 1024 * 1024 + 1)
    if len(data) > settings.MAX_PDF_MB * 1024 * 1024:
        raise HTTPException(413, f"PDF is larger than {settings.MAX_PDF_MB} MB.")
    if not data.startswith(b"%PDF"):
        raise HTTPException(415, "Please upload a PDF file.")
    try:
        text, pages = pdf_utils.extract_text(data)
    except pdf_utils.PDFError as exc:
        raise HTTPException(422, str(exc))
    if len(text.strip()) < 20:
        raise HTTPException(
            422, "No readable text found in this PDF. It may be a scanned image; try a text-based PDF."
        )
    doc = Document(chat_id=chat.id, filename=name, pages=pages, text=text)
    db.add(doc)
    if chat.title == "New chat":
        chat.title = make_title(f"PDF: {name}")
    chat.updated_at = utcnow()
    db.commit()
    return {**doc_dict(doc), "chat_title": chat.title}


@app.delete("/api/chats/{chat_id}/documents/{doc_id}", status_code=204)
def delete_pdf(chat_id: str, doc_id: int, cid: str = Depends(client_id), db: Session = Depends(get_db)):
    get_chat(db, chat_id, cid)
    doc = db.get(Document, doc_id)
    if not doc or doc.chat_id != chat_id:
        raise HTTPException(404, "Document not found.")
    db.delete(doc)
    db.commit()
    return Response(status_code=204)


# ------------------------------------------------------------------ voice
@app.post("/api/transcribe")
async def transcribe(
    audio: UploadFile = File(...), language: str = Form(default=""), cid: str = Depends(client_id)
):
    rate_limit(f"stt:{cid}")
    data = await audio.read(settings.MAX_AUDIO_MB * 1024 * 1024 + 1)
    if len(data) > settings.MAX_AUDIO_MB * 1024 * 1024:
        raise HTTPException(413, "Recording is too long.")
    if len(data) < 500:
        raise HTTPException(422, "The recording was empty. Please try again.")
    lang = language.strip().lower()[:2] or None
    try:
        text = ai.transcribe(data, Path(audio.filename or "speech.webm").name, lang)
    except ai.AIError as exc:
        raise HTTPException(502, str(exc))
    return {"text": text}


# ------------------------------------------------------------------ exports
def _export_response(title: str, messages: list, fmt: str) -> Response:
    if fmt == "txt":
        body = exporter.to_txt(title, messages, settings.APP_NAME).encode("utf-8")
        media, name = "text/plain; charset=utf-8", exporter.safe_filename(title, "txt")
    elif fmt == "pdf":
        body = exporter.to_pdf(title, messages, settings.APP_NAME)
        media, name = "application/pdf", exporter.safe_filename(title, "pdf")
    else:
        raise HTTPException(400, "format must be 'txt' or 'pdf'.")
    return Response(body, media_type=media, headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.get("/api/chats/{chat_id}/export")
def export_chat(chat_id: str, format: str = "txt", cid: str = Depends(client_id), db: Session = Depends(get_db)):
    chat = get_chat(db, chat_id, cid)
    if not chat.messages:
        raise HTTPException(400, "This chat has no messages yet.")
    return _export_response(chat.title, chat.messages, format)


@app.get("/api/messages/{message_id}/export")
def export_message(
    message_id: int, format: str = "txt", cid: str = Depends(client_id), db: Session = Depends(get_db)
):
    msg = db.get(Message, message_id)
    if not msg:
        raise HTTPException(404, "Message not found.")
    chat = get_chat(db, msg.chat_id, cid)
    return _export_response(f"{chat.title} - response", [msg], format)


@app.exception_handler(HTTPException)
async def http_error(_: Request, exc: HTTPException):
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
