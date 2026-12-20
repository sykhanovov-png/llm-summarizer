"""Summarization service — business logic layer."""

from __future__ import annotations

import hashlib
import logging
import threading
import time
from collections import OrderedDict
from typing import TypedDict

from config.settings import get_settings
from llm.client import LLMError, summarize_with_llm

logger = logging.getLogger(__name__)


class SummarizeResult(TypedDict):
    """Result of the summarization pipeline."""

    summary: str
    cached: bool
    fallback: bool


# In-memory cache: sha256(text) -> (summary: str, expire_at: float).
# Ordered by insertion/access order to support LRU-style eviction.
_cache: OrderedDict[str, tuple[str, float]] = OrderedDict()
# Guards access to the cache across worker threads.
_cache_lock = threading.Lock()

FALLBACK_MESSAGE: str = "Сервис суммаризации временно недоступен. Пожалуйста, попробуйте позже."

MAX_SUMMARY_LENGTH: int = 2000


def _hash_text(text: str) -> str:
    """Return the SHA-256 hex digest of the given text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _get_cache(key: str) -> str | None:
    """Retrieve a cached summary if it exists and has not expired.

    Returns:
        The cached summary string, or None if not found/expired.
    """
    with _cache_lock:
        entry = _cache.get(key)
        if entry is None:
            logger.info("Cache miss (key not found)")
            return None

        summary, expire_at = entry
        if time.time() > expire_at:
            logger.info("Cache miss (expired)")
            del _cache[key]
            return None

        # Mark as recently used for LRU eviction.
        _cache.move_to_end(key)
        logger.info("Cache hit")
        return summary


def _set_cache(key: str, summary: str, ttl: int) -> None:
    """Store a summary in the cache with the given TTL in seconds."""
    with _cache_lock:
        expire_at = time.time() + ttl
        _cache[key] = (summary, expire_at)
        _cache.move_to_end(key)

        max_size = get_settings().cache_max_size
        while len(_cache) > max_size:
            evicted_key, _ = _cache.popitem(last=False)
            logger.info("Cache evicted oldest entry (key=%s)", evicted_key[:8])

        logger.info("Cache set (key=%s, ttl=%d)", key[:8], ttl)


def clear_cache() -> None:
    """Remove all entries from the in-memory cache (useful for tests)."""
    with _cache_lock:
        _cache.clear()


def _postprocess(text: str) -> str:
    """Clean up and optionally truncate the summary text."""
    result = text.strip()
    if len(result) > MAX_SUMMARY_LENGTH:
        result = result[:MAX_SUMMARY_LENGTH] + "..."
    return result


def summarize(text: str, ttl: int = 300) -> SummarizeResult:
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
