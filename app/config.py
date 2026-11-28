"""Application configuration, loaded from environment variables (or a local .env file)."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "My AI Copilot")

    # --- Groq (secret: only ever read on the server) ---
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "").strip()
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    GROQ_WHISPER_MODEL: str = os.getenv("GROQ_WHISPER_MODEL", "whisper-large-v3-turbo")
    TEMPERATURE: float = _float("TEMPERATURE", 0.6)
    MAX_OUTPUT_TOKENS: int = _int("MAX_OUTPUT_TOKENS", 2048)

    # --- Database ---
    # SQLite by default. For a persistent cloud database, set DATABASE_URL to a
    # PostgreSQL URL (Neon, Supabase, Render, Railway ...).
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'data' / 'copilot.db'}")

    # --- Limits ---
    MAX_PDF_MB: int = _int("MAX_PDF_MB", 15)
    MAX_AUDIO_MB: int = _int("MAX_AUDIO_MB", 20)
    MAX_MESSAGE_CHARS: int = _int("MAX_MESSAGE_CHARS", 8000)
    HISTORY_MESSAGES: int = _int("HISTORY_MESSAGES", 20)
    HISTORY_CHARS: int = _int("HISTORY_CHARS", 12000)
    # How much PDF text is sent to the model per question (~4 chars per token).
    DOC_CONTEXT_CHARS: int = _int("DOC_CONTEXT_CHARS", 14000)
    RATE_LIMIT_PER_MINUTE: int = _int("RATE_LIMIT_PER_MINUTE", 20)

    SYSTEM_PROMPT: str = os.getenv(
        "SYSTEM_PROMPT",
        "You are My AI Copilot, a friendly, knowledgeable and precise AI assistant. "
        "Answer clearly and helpfully. Use Markdown formatting (headings, bullet lists, "
        "tables and fenced code blocks with a language tag) when it improves readability. "
        "Keep answers focused; be concise for simple questions and thorough for complex ones. "
        "If you are not sure about something, say so honestly.",
    )


settings = Settings()
