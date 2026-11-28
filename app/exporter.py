"""Export conversations / single responses as TXT or PDF."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

import logging

from fpdf import FPDF

logging.getLogger("fontTools").setLevel(logging.WARNING)

FONT_DIR = Path(__file__).resolve().parent / "fonts"
ROLE_LABEL = {"user": "You", "assistant": "My AI Copilot"}


def _fmt_time(dt: datetime | None) -> str:
    return dt.strftime("%Y-%m-%d %H:%M UTC") if dt else ""


def safe_filename(name: str, ext: str) -> str:
    base = re.sub(r"[^A-Za-z0-9 _-]+", "", name).strip().replace(" ", "_")[:60] or "chat"
    return f"{base}.{ext}"


# ---------------------------------------------------------------- TXT
def to_txt(title: str, messages: list, app_name: str = "My AI Copilot") -> str:
    lines = [f"{app_name} - {title}", f"Exported: {_fmt_time(datetime.now(timezone.utc))}", "=" * 60, ""]
    for m in messages:
        lines.append(f"[{ROLE_LABEL.get(m.role, m.role)}]  {_fmt_time(m.created_at)}")
        lines.append(m.content.strip())
        lines.append("")
        lines.append("-" * 60)
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------- PDF
_INLINE = [
    (re.compile(r"!\[([^\]]*)\]\([^)]*\)"), r"\1"),          # images -> alt text
    (re.compile(r"\[([^\]]+)\]\(([^)]+)\)"), r"\1 (\2)"),     # links -> text (url)
    (re.compile(r"(\*\*|__)(.+?)\1"), r"\2"),                 # bold
    (re.compile(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?!\w)"), r"\1"),  # italic
    (re.compile(r"`([^`]+)`"), r"\1"),                        # inline code
]


def _plain(text: str) -> str:
    for rx, rep in _INLINE:
        text = rx.sub(rep, text)
    return text


class _PDF(FPDF):
    def __init__(self, title: str):
        super().__init__(format="A4")
        self.doc_title = title
        self.add_font("DejaVu", "", str(FONT_DIR / "DejaVuSans.ttf"))
        self.add_font("DejaVu", "B", str(FONT_DIR / "DejaVuSans-Bold.ttf"))
        self.add_font("DejaVuMono", "", str(FONT_DIR / "DejaVuSansMono.ttf"))
        # Any extra .ttf placed in app/fonts (e.g. NotoSansDevanagari-Regular.ttf for Hindi)
        # is used automatically for characters DejaVu does not cover.
        fallbacks = []
        for i, f in enumerate(sorted(FONT_DIR.glob("*.ttf"))):
            if not f.name.startswith("DejaVu"):
                self.add_font(f"fallback{i}", "", str(f))
                fallbacks.append(f"fallback{i}")
        if fallbacks:
            self.set_fallback_fonts(fallbacks, exact_match=False)
            try:  # complex scripts (Devanagari, Arabic...) need shaping: pip install uharfbuzz
                import uharfbuzz  # noqa: F401
                self.set_text_shaping(True)
            except ImportError:
                pass
        self.set_auto_page_break(auto=True, margin=18)
        self.set_margins(18, 18, 18)

    def footer(self):
        self.set_y(-12)
        self.set_font("DejaVu", "", 8)
        self.set_text_color(140, 140, 140)
        self.cell(0, 6, f"{self.doc_title}  ·  page {self.page_no()}", align="C")


def _render_markdown(pdf: _PDF, text: str) -> None:
    w = pdf.epw
    in_code = False
    for raw in text.replace("\r\n", "\n").split("\n"):
        line = raw.rstrip()
        if line.strip().startswith("```"):
            in_code = not in_code
            pdf.ln(1)
            continue
        if in_code:
            pdf.set_font("DejaVuMono", "", 8.5)
            pdf.set_fill_color(243, 244, 248)
            pdf.set_text_color(40, 40, 60)
            pdf.multi_cell(w, 4.6, line or " ", fill=True, new_x="LMARGIN", new_y="NEXT")
            continue
        pdf.set_text_color(33, 33, 45)
        if not line.strip():
            pdf.ln(2.5)
            continue
        m = re.match(r"^(#{1,6})\s+(.*)", line)
        if m:
            size = {1: 14, 2: 13, 3: 12}.get(len(m.group(1)), 11)
            pdf.ln(1.5)
            pdf.set_font("DejaVu", "B", size)
            pdf.multi_cell(w, size * 0.5, _plain(m.group(2)), new_x="LMARGIN", new_y="NEXT")
            continue
        if re.match(r"^\s*([-*_])\s*\1\s*\1[\s\1]*$", line):  # horizontal rule
            y = pdf.get_y() + 2
            pdf.set_draw_color(210, 210, 220)
            pdf.line(pdf.l_margin, y, pdf.l_margin + w, y)
            pdf.ln(4)
            continue
        if re.match(r"^\s*\|?\s*:?-{2,}", line) and set(line.strip()) <= set("|:- "):
            continue  # table separator row
        pdf.set_font("DejaVu", "", 10)
        bm = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)", line)
        if bm:
            indent = min(len(bm.group(1)) // 2, 4) * 4 + 3
            bullet = "•" if bm.group(2) in "-*+" else bm.group(2)
            pdf.set_x(pdf.l_margin + indent)
            pdf.multi_cell(w - indent, 5.2, f"{bullet}  {_plain(bm.group(3))}", new_x="LMARGIN", new_y="NEXT")
            continue
        if line.lstrip().startswith(">"):
            pdf.set_text_color(90, 90, 110)
            pdf.set_x(pdf.l_margin + 4)
            pdf.multi_cell(w - 4, 5.2, _plain(line.lstrip("> ")), new_x="LMARGIN", new_y="NEXT")
            continue
        if line.strip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            line = "   |   ".join(_plain(c) for c in cells)
            pdf.multi_cell(w, 5.2, line, new_x="LMARGIN", new_y="NEXT")
            continue
        pdf.multi_cell(w, 5.2, _plain(line), new_x="LMARGIN", new_y="NEXT")


def to_pdf(title: str, messages: list, app_name: str = "My AI Copilot") -> bytes:
    pdf = _PDF(title)
    pdf.add_page()
    # Header band
    pdf.set_fill_color(37, 99, 235)
    pdf.rect(0, 0, pdf.w, 4, style="F")
    pdf.set_font("DejaVu", "B", 17)
    pdf.set_text_color(20, 24, 40)
    pdf.multi_cell(pdf.epw, 8, title, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("DejaVu", "", 9)
    pdf.set_text_color(120, 120, 135)
    pdf.cell(0, 6, f"{app_name}  ·  exported {_fmt_time(datetime.now(timezone.utc))}  ·  {len(messages)} messages",
             new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    for m in messages:
        is_user = m.role == "user"
        pdf.set_font("DejaVu", "B", 10)
        pdf.set_text_color(*((37, 99, 235) if is_user else (124, 58, 237)))
        pdf.cell(0, 6, f"{ROLE_LABEL.get(m.role, m.role)}", new_x="END")
        pdf.set_font("DejaVu", "", 8)
        pdf.set_text_color(150, 150, 160)
        pdf.cell(0, 6, "   " + _fmt_time(m.created_at), new_x="LMARGIN", new_y="NEXT")
        _render_markdown(pdf, m.content)
        pdf.ln(3)
        pdf.set_draw_color(228, 230, 238)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.l_margin + pdf.epw, pdf.get_y())
        pdf.ln(4)
    return bytes(pdf.output())
