"""Groq integration: streaming chat completions and speech-to-text.

The API key is read from the environment on the server only; it is never sent to the browser.
"""
from __future__ import annotations

import logging
from typing import Iterator

from .config import settings

log = logging.getLogger("copilot.ai")


class AIError(RuntimeError):
    """An error that is safe to show to the user."""


_client = None


def get_client():
    """Return a cached Groq client (created lazily so the app can start without a key)."""
    global _client
    if _client is None:
        if not settings.GROQ_API_KEY:
            raise AIError(
                "The server has no GROQ_API_KEY configured. Add it to your environment "
                "variables (or .env file) and restart the app."
            )
        from groq import Groq

        _client = Groq(api_key=settings.GROQ_API_KEY, max_retries=2, timeout=60)
    return _client


def _friendly_error(exc: Exception) -> AIError:
    name = type(exc).__name__
    log.warning("Groq error: %s: %s", name, exc)
    if name == "AuthenticationError":
        return AIError("The Groq API key was rejected. Please check GROQ_API_KEY on the server.")
    if name == "RateLimitError":
        return AIError("The AI service is busy (rate limit reached). Please wait a moment and try again.")
    if name in {"APIConnectionError", "APITimeoutError"}:
        return AIError("Could not reach the AI service. Please try again.")
    if name == "BadRequestError" and "context" in str(exc).lower():
        return AIError("This conversation is too long for the model. Please start a new chat.")
    if name == "NotFoundError" or ("model" in str(exc).lower() and "decommissioned" in str(exc).lower()):
        return AIError(f"The model '{settings.GROQ_MODEL}' is not available. Set GROQ_MODEL to a current Groq model.")
    return AIError("The AI service returned an error. Please try again.")


def stream_chat(messages: list[dict]) -> Iterator[str]:
    """Yield the assistant reply in text chunks."""
    client = get_client()
    try:
        stream = client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=messages,
            temperature=settings.TEMPERATURE,
            max_completion_tokens=settings.MAX_OUTPUT_TOKENS,
            stream=True,
        )
        for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
    except AIError:
        raise
    except Exception as exc:  # groq.* errors
        raise _friendly_error(exc) from exc


def transcribe(audio: bytes, filename: str, language: str | None = None) -> str:
    """Convert recorded speech to text with Groq Whisper."""
    client = get_client()
    try:
        kwargs = {"model": settings.GROQ_WHISPER_MODEL, "file": (filename, audio), "response_format": "json"}
        if language:
            kwargs["language"] = language
        result = client.audio.transcriptions.create(**kwargs)
        return (getattr(result, "text", "") or "").strip()
    except AIError:
        raise
    except Exception as exc:
        raise _friendly_error(exc) from exc
