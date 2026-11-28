"""End-to-end API tests with the Groq calls mocked (no API key or network needed).

Run:  pip install pytest httpx  &&  pytest -q
"""
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["GROQ_API_KEY"] = "test-key"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from fpdf import FPDF  # noqa: E402

from app import ai, main  # noqa: E402

REAL_STREAM = ai.stream_chat

H = {"X-Client-Id": "test-client-0001"}
H2 = {"X-Client-Id": "other-client-0002"}
captured = {}


def fake_stream(messages):
    captured["messages"] = messages
    for part in ["Hello", " from **Copilot**", " — ünïcödé ✓\n\n```python\nprint(1)\n```"]:
        yield part


@pytest.fixture(scope="module")
def client():
    main.ai.stream_chat = fake_stream
    main.ai.transcribe = lambda data, name, lang=None: "what is the capital of france"
    with TestClient(main.app) as c:
        yield c


def read_stream(resp):
    return [json.loads(line) for line in resp.text.splitlines() if line.strip()]


def make_pdf() -> bytes:
    pdf = FPDF()
    for i in range(1, 4):
        pdf.add_page()
        pdf.set_font("Helvetica", size=12)
        pdf.multi_cell(0, 8, f"Page {i}. The mitochondria is the powerhouse of the cell. Topic number {i} " * 5)
    return bytes(pdf.output())


def test_index_and_config(client):
    r = client.get("/")
    assert r.status_code == 200 and "My AI Copilot" in r.text
    cfg = client.get("/api/config").json()
    assert cfg["ai_ready"] is True and "GROQ_API_KEY" not in json.dumps(cfg) and "test-key" not in json.dumps(cfg)
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/static/app.js").status_code == 200


def test_requires_client_id(client):
    assert client.get("/api/chats").status_code == 400


def test_full_chat_flow(client):
    chat = client.post("/api/chats", json={}, headers=H).json()
    cid = chat["id"]
    r = client.post(f"/api/chats/{cid}/messages", json={"content": "Hi there, who are you?"}, headers=H)
    assert r.status_code == 200
    events = read_stream(r)
    assert events[0]["type"] == "start" and events[0]["title"] == "Hi there, who are you?"
    assert "".join(e["text"] for e in events if e["type"] == "delta").startswith("Hello")
    done = events[-1]
    assert done["type"] == "done" and done["message"]["id"]

    # second turn includes history
    client.post(f"/api/chats/{cid}/messages", json={"content": "And again?"}, headers=H)
    roles = [m["role"] for m in captured["messages"]]
    assert roles == ["system", "user", "assistant", "user"]

    data = client.get(f"/api/chats/{cid}", headers=H).json()
    assert len(data["messages"]) == 4

    # history list, isolation between visitors
    assert any(c["id"] == cid and c["message_count"] == 4 for c in client.get("/api/chats", headers=H).json())
    assert client.get(f"/api/chats/{cid}", headers=H2).status_code == 404
    assert client.get("/api/chats", headers=H2).json() == []

    # rename
    assert client.patch(f"/api/chats/{cid}", json={"title": "Renamed"}, headers=H).json()["title"] == "Renamed"

    # exports
    t = client.get(f"/api/chats/{cid}/export?format=txt", headers=H)
    assert t.status_code == 200 and "Hello from **Copilot**" in t.text and "attachment" in t.headers["content-disposition"]
    p = client.get(f"/api/chats/{cid}/export?format=pdf", headers=H)
    assert p.status_code == 200 and p.content.startswith(b"%PDF")
    mp = client.get(f"/api/messages/{done['message']['id']}/export?format=pdf", headers=H)
    assert mp.status_code == 200 and mp.content.startswith(b"%PDF")
    assert client.get(f"/api/messages/{done['message']['id']}/export?format=pdf", headers=H2).status_code == 404

    # delete
    assert client.delete(f"/api/chats/{cid}", headers=H).status_code == 204
    assert client.get(f"/api/chats/{cid}", headers=H).status_code == 404


def test_pdf_assistant(client):
    cid = client.post("/api/chats", json={}, headers=H).json()["id"]
    up = client.post(f"/api/chats/{cid}/documents", files={"file": ("biology.pdf", make_pdf(), "application/pdf")}, headers=H)
    assert up.status_code == 201, up.text
    doc = up.json()
    assert doc["pages"] == 3 and doc["chat_title"] == "PDF: biology.pdf"
    client.post(f"/api/chats/{cid}/messages", json={"content": "Summarize this PDF"}, headers=H)
    sys_msgs = [m["content"] for m in captured["messages"] if m["role"] == "system"]
    assert len(sys_msgs) == 2 and "mitochondria" in sys_msgs[1] and "[Page 2]" in sys_msgs[1]

    bad = client.post(f"/api/chats/{cid}/documents", files={"file": ("x.pdf", b"not a pdf", "application/pdf")}, headers=H)
    assert bad.status_code == 415
    assert client.delete(f"/api/chats/{cid}/documents/{doc['id']}", headers=H).status_code == 204
    assert client.get(f"/api/chats/{cid}", headers=H).json()["documents"] == []


def test_retrieval_large_doc():
    from app import pdf_utils
    text = "\n\n".join(f"[Page {i}]\n" + ("filler words about nothing. " * 60) for i in range(1, 40))
    text += "\n\n[Page 40]\nThe secret launch code is PINEAPPLE-42."
    ctx = pdf_utils.build_context("what is the secret launch code?", [("big.pdf", text)], 6000)
    assert "PINEAPPLE-42" in ctx and len(ctx) < 9000
    summ = pdf_utils.build_context("summarize the document", [("big.pdf", text)], 6000)
    assert "evenly sampled" in summ


def test_ai_error_rolls_back(client):
    def boom(_):
        raise ai.AIError("The AI service is busy (rate limit reached).")
        yield  # pragma: no cover

    main.ai.stream_chat = boom
    try:
        cid = client.post("/api/chats", json={}, headers=H).json()["id"]
        ev = read_stream(client.post(f"/api/chats/{cid}/messages", json={"content": "hello"}, headers=H))
        assert ev[-1]["type"] == "error" and ev[-1]["rollback"] is True
        assert client.get(f"/api/chats/{cid}", headers=H).json()["messages"] == []
    finally:
        main.ai.stream_chat = fake_stream


def test_transcribe(client):
    r = client.post("/api/transcribe", files={"audio": ("speech.webm", b"\x1a" * 2000, "audio/webm")}, headers=H)
    assert r.status_code == 200 and r.json()["text"] == "what is the capital of france"


def test_clear_all(client):
    client.post("/api/chats", json={}, headers=H)
    assert client.delete("/api/chats", headers=H).status_code == 204
    assert client.get("/api/chats", headers=H).json() == []


def test_missing_key_message(monkeypatch):
    monkeypatch.setattr(ai.settings, "GROQ_API_KEY", "")
    monkeypatch.setattr(ai, "_client", None)
    with pytest.raises(ai.AIError):
        list(REAL_STREAM([{"role": "user", "content": "x"}]))


def test_stop_endpoint(client):
    cid = client.post("/api/chats", json={}, headers=H).json()["id"]
    assert client.post(f"/api/chats/{cid}/stop", headers=H).status_code == 204
    assert client.post(f"/api/chats/{cid}/stop", headers=H2).status_code == 404
