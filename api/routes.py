"""FastAPI routes for the summarization service."""

from __future__ import annotations

import logging

from fastapi import APIRouter
from pydantic import BaseModel, Field, field_validator

from config.settings import get_settings
from services.summarize_service import SummarizeResult, summarize

logger = logging.getLogger(__name__)


class SummarizeRequest(BaseModel):
    """Request body for the summarize endpoint."""

    text: str = Field(
        ...,
        min_length=10,
        max_length=10000,
        description="Text to summarize (10–10000 characters)",
    )

    @field_validator("text")
    @classmethod
    def text_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("text must not be blank or whitespace only")
        return v


class SummarizeResponse(BaseModel):
    """Response body for the summarize endpoint."""

    summary: str
    cached: bool = False
    fallback: bool = False


router = APIRouter()


@router.post("/summarize", response_model=SummarizeResponse, status_code=200)
def summarize_endpoint(payload: SummarizeRequest) -> SummarizeResult:
    """Summarize the provided text using an LLM.

    The service checks an in-memory cache first. If the text has been
    summarized recently, the cached result is returned immediately.
    Otherwise the LLM is called and the result is cached for future use.
    """
    logger.info("Received summarize request (text_length=%d)", len(payload.text))

    settings = get_settings()
    return summarize(payload.text, ttl=settings.cache_ttl_seconds)
