"""Summarization service — business logic layer."""

from __future__ import annotations

import hashlib
import logging
import time

from llm.client import LLMError, summarize_with_llm

logger = logging.getLogger(__name__)

# In-memory cache: sha256(text) -> (summary: str, expire_at: float)
_cache: dict[str, tuple[str, float]] = {}

FALLBACK_MESSAGE: str = (
    "The summarization service is temporarily unavailable. "
    "Please try again later."
)

MAX_SUMMARY_LENGTH: int = 2000


def _hash_text(text: str) -> str:
    """Return the SHA-256 hex digest of the given text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _get_cache(key: str) -> str | None:
    """Retrieve a cached summary if it exists and has not expired.

    Returns:
        The cached summary string, or None if not found/expired.
    """
    entry = _cache.get(key)
    if entry is None:
        logger.info("Cache miss (key not found)")
        return None

    summary, expire_at = entry
    if time.time() > expire_at:
        logger.info("Cache miss (expired)")
        del _cache[key]
        return None

    logger.info("Cache hit")
    return summary


def _set_cache(key: str, summary: str, ttl: int) -> None:
    """Store a summary in the cache with the given TTL in seconds."""
    expire_at = time.time() + ttl
    _cache[key] = (summary, expire_at)
    logger.info("Cache set (key=%s, ttl=%d)", key[:8], ttl)


def _postprocess(text: str) -> str:
    """Clean up and optionally truncate the summary text."""
    result = text.strip()
    if len(result) > MAX_SUMMARY_LENGTH:
        result = result[:MAX_SUMMARY_LENGTH] + "..."
    return result


def summarize(text: str, ttl: int = 300) -> dict:
    """Orchestrate the summarization pipeline.

    Pipeline: cache lookup → LLM call → post-processing → cache write.

    Args:
        text: The input text to summarize.
        ttl: Time-to-live for the cache entry in seconds.

    Returns:
        A dict with keys: summary (str), cached (bool), fallback (bool).
    """
    key = _hash_text(text)

    # Step 1: Check cache
    cached_summary = _get_cache(key)
    if cached_summary is not None:
        return {"summary": cached_summary, "cached": True, "fallback": False}

    # Step 2: Cache miss — call LLM
    logger.info("Cache miss — calling LLM for summarization")

    try:
        raw_summary = summarize_with_llm(text)
        summary = _postprocess(raw_summary)
    except LLMError:
        logger.error("LLMError during summarization — returning fallback")
        return {
            "summary": FALLBACK_MESSAGE,
            "cached": False,
            "fallback": True,
        }

    # Step 3: Store in cache
    _set_cache(key, summary, ttl)

    return {"summary": summary, "cached": False, "fallback": False}
