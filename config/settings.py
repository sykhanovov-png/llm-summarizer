from __future__ import annotations

import logging
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)

# Load .env file if present
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    """Configuration via environment variables."""

    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    # LLM settings
    llm_api_key: str = ""
    llm_base_url: str = "https://gigachat.devices.aisber.sberdevices.ru/api/v1"
    llm_model: str = "gpt-4o-mini"
    llm_timeout: float = 30.0

    # GigaChat-specific settings
    gigachat_use_oauth: bool = False
    gigachat_token_url: str = "https://ngw.ru/ssoaas/api/v1/auth"
    gigachat_scope: str = "PERS:BASICS"

    # Cache settings
    cache_ttl_seconds: int = 300

    # Logging
    log_level: str = "INFO"

    @property
    def has_api_key(self) -> bool:
        """Return True if an API key is configured."""
        return bool(self.llm_api_key.strip())

    @property
    def is_gigachat(self) -> bool:
        """Return True when GigaChat OAuth mode is enabled."""
        return self.gigachat_use_oauth


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


def setup_logging(level: str = "INFO") -> None:
    """Configure root logger with the specified format."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    logger.info("Logging configured with level=%s", level)
