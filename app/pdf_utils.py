"""PDF text extraction and lightweight retrieval of relevant passages for Q&A."""
from __future__ import annotations

import io
import math
import re
from collections import Counter

from pypdf import PdfReader

CHUNK_CHARS = 1500
CHUNK_OVERLAP = 200

SUMMARY_WORDS = re.compile(
    r"\b(summar\w*|overview|tl;?dr|gist|outline|key (points|takeaways|ideas|concepts)|"
    r"main (points|ideas)|what is (this|the) (pdf|document|file|paper) about|explain (this|the) (pdf|document|file|paper))\b",
    re.I,
)

STOPWORDS = set(
    "a an the and or but if then so of to in on at for from by with about as is are was were be been being "
    "this that these those it its i you he she we they me my your our their what which who whom how why when "
    "where do does did can could should would will shall may might must not no yes please tell explain give "
    "pdf document file paper page".split()
)


class PDFError(ValueError):
    pass


def extract_text(data: bytes) -> tuple[str, int]:
    """Return (text, page_count). Each page is prefixed with a [Page N] marker."""
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception as exc:
                raise PDFError("This PDF is password-protected.") from exc
        parts = []
        for i, page in enumerate(reader.pages, start=1):
            try:
                txt = page.extract_text() or ""
            except Exception:
                txt = ""
            txt = re.sub(r"[ \t]+", " ", txt)
            txt = re.sub(r"\n{3,}", "\n\n", txt).strip()
            if txt:
                parts.append(f"[Page {i}]\n{txt}")
        text = "\n\n".join(parts).replace("\x00", "")
        return text, len(reader.pages)
    except PDFError:
        raise
    except Exception as exc:
        raise PDFError("Could not read this file. Is it a valid PDF?") from exc


def _tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9ऀ-ॿ]+", text.lower()) if t not in STOPWORDS and len(t) > 1]


def chunk_text(text: str) -> list[str]:
    chunks, start = [], 0
    while start < len(text):
        end = min(len(text), start + CHUNK_CHARS)
        if end < len(text):  # try to break on a paragraph / sentence boundary
            cut = max(text.rfind("\n\n", start, end), text.rfind(". ", start, end))
            if cut > start + CHUNK_CHARS // 2:
                end = cut + 1
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - CHUNK_OVERLAP, start + 1)
    return [c for c in chunks if c]


def _bm25_rank(query: str, chunks: list[str]) -> list[int]:
    q = _tokens(query)
    docs = [_tokens(c) for c in chunks]
    if not q:
        return list(range(len(chunks)))
    n = len(docs)
    avgdl = sum(len(d) for d in docs) / max(n, 1)
    df = Counter(t for d in docs for t in set(d))
    k1, b = 1.5, 0.75
    scores = []
    for i, d in enumerate(docs):
        tf = Counter(d)
        s = 0.0
        for t in q:
            if t not in tf:
                continue
            idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
            s += idf * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b + b * len(d) / max(avgdl, 1)))
        scores.append((s, -i))
    return [-neg_i for _, neg_i in sorted(scores, reverse=True)]


def build_context(question: str, documents: list[tuple[str, str]], budget: int) -> str:
    """Pick the document text to send with the question, staying within `budget` characters.

    documents: list of (filename, text).
    - Small documents are sent whole.
    - For summary-style questions on large documents, evenly spaced sections are sampled
      so the summary covers the whole file.
    - Otherwise the passages most relevant to the question are retrieved (BM25).
    """
    if not documents:
        return ""
    per_doc = max(budget // len(documents), 2000)
    blocks = []
    for filename, text in documents:
        if len(text) <= per_doc:
            body = text
        else:
            chunks = chunk_text(text)
            max_chunks = max(1, per_doc // CHUNK_CHARS)
            if SUMMARY_WORDS.search(question):
                step = len(chunks) / max_chunks
                picked = sorted({int(i * step) for i in range(max_chunks)})
                note = "(evenly sampled sections of a long document)"
            else:
                ranked = _bm25_rank(question, chunks)
                picked = sorted(ranked[:max_chunks])
                note = "(most relevant excerpts of a long document)"
            body = note + "\n\n" + "\n\n[...]\n\n".join(chunks[i] for i in picked)
        blocks.append(f'<document name="{filename}">\n{body}\n</document>')
    return "\n\n".join(blocks)
