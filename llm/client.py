"""LLM client module for text summarization."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from config.settings import Settings, get_settings

logger = logging.getLogger(__name__)

# Cached GigaChat access token: (token_value, expire_at_timestamp)
_gigachat_token: str | None = None
_gigachat_expire_at: float = 0.0


class LLMError(Exception):
    """Custom exception for LLM-related errors."""


SYSTEM_PROMPT: str = (
    "You are a summarization assistant. "
    "Summarize the user's text in 3-5 concise bullet points. "
    "Output only the summary."
)


def _build_payload(text: str) -> dict[str, Any]:
    """Build the request payload for the LLM API."""
    return {
        "model": get_settings().llm_model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        "max_tokens": 1024,
        "temperature": 0.3,
    }


def _get_gigachat_token(settings: Settings) -> str | None:
    """Obtain a GigaChat OAuth access token using the API key.

    The token is cached and reused until expiration.

    Returns:
        The access token string, or None on failure.
    """
    global _gigachat_token, _gigachat_expire_at

    # Return cached token if still valid
    if _gigachat_token is not None and _gigachat_expire_at > __import__("time").time():
        return _gigachat_token

    logger.info("Requesting GigaChat OAuth token")

    try:
        with httpx.Client(timeout=settings.llm_timeout) as client:
            response = client.post(
                settings.gigachat_token_url,
                headers={
                    "Authorization": f"Bearer {settings.llm_api_key}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                json={"scope": settings.gigachat_scope},
            )
            response.raise_for_status()

    except httpx.TimeoutException:
        logger.error("GigaChat token request timed out")
        return None
    except httpx.HTTPStatusError as exc:
        logger.error(
            "GigaChat token request failed with HTTP %d: %s",
            exc.response.status_code,
            exc.response.text,
        )
        return None
    except Exception as exc:  # noqa: BLE001
        logger.error("GigaChat token request failed: %s", exc)
        return None

    try:
        data: dict[str, Any] = response.json()
        token = data.get("access_token", "")
        expires_in = data.get("expires_in", 1800)

        if not token:
            logger.error("GigaChat token response missing access_token")
            return None

        # Cache the token with a 60-second safety margin
        import time

        _gigachat_token = token
        _gigachat_expire_at = time.time() + expires_in - 60

        logger.info("GigaChat OAuth token obtained (expires in %ds)", expires_in)
        return token

    except (KeyError, ValueError) as exc:
        logger.error("Failed to parse GigaChat token response: %s", exc)
        return None


def summarize_with_llm(text: str) -> str:
    """Call the LLM API to summarize the given text.

    Args:
        text: The text to summarize.

    Returns:
        The summarized text.

    Raises:
        LLMError: If the LLM API call fails for any reason.
    """
    settings = get_settings()
    url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
    timeout = settings.llm_timeout

    headers: dict[str, str] = {
        "Content-Type": "application/json",
    }

    # Determine authorization method
    if settings.is_gigachat:
        token = _get_gigachat_token(settings)
        if token is None:
            raise LLMError("Failed to obtain GigaChat OAuth token")
        headers["Authorization"] = f"Bearer {token}"
        logger.info("Using GigaChat OAuth token for auth")
    elif settings.has_api_key:
        headers["Authorization"] = f"Bearer {settings.llm_api_key}"

    payload = _build_payload(text)

    logger.info("Calling LLM API: url=%s model=%s", url, settings.llm_model)

    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.post(url, json=payload, headers=headers)
            response.raise_for_status()

    except httpx.TimeoutException:
        logger.error("LLM API call timed out after %s seconds", timeout)
        raise LLMError(
            f"LLM API call timed out after {timeout} seconds"
        ) from None

    except httpx.HTTPStatusError as exc:
        logger.error(
            "LLM API returned HTTP %d: %s", exc.response.status_code, exc.response.text
        )
        raise LLMError(
            f"LLM API returned HTTP {exc.response.status_code}: {exc.response.text}"
        ) from None

    except Exception as exc:  # noqa: BLE001
        logger.error("Unexpected error calling LLM API: %s", exc)
        raise LLMError(f"Unexpected error calling LLM API: {exc}") from None

    # Parse response
    try:
        data: dict[str, Any] = response.json()
        choices = data.get("choices", [])

        if not choices:
            logger.error("LLM API returned empty choices")
            raise LLMError("LLM API returned empty choices")

        content = choices[0].get("message", {}).get("content", "")

        if not content:
            logger.error("LLM API returned empty content")
            raise LLMError("LLM API returned empty content")

        logger.info("LLM API returned summary (%d chars)", len(content))
        return content

    except (KeyError, IndexError, ValueError) as exc:
        logger.error("Failed to parse LLM API response: %s", exc)
        raise LLMError(f"Failed to parse LLM API response: {exc}") from None
