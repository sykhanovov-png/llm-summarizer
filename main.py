"""FastAPI application entry point."""

from __future__ import annotations

import logging

from fastapi import FastAPI

from api.routes import router
from config.settings import get_settings, setup_logging

# Load configuration and configure logging
_settings = get_settings()
setup_logging(_settings.log_level)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="LLM Summarizer",
    description="Service for summarizing text using LLM with caching.",
    version="1.0.0",
)

app.include_router(router)


@app.get("/health", tags=["health"])
def health_check() -> dict:
    """Simple health-check endpoint."""
    return {"status": "ok"}
