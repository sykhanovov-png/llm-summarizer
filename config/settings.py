"""Application configuration loaded from environment variables."""

from __future__ import annotations

import logging
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """Configuration via environment variables (and an optional .env file)."""

    model_config = SettingsConfigDict(env_file=(".env", "local.env"), extra="ignore")

    # LLM settings
    llm_api_key: str = ""
    llm_base_url: str = "https://gigachat.devices.sberbank.ru/api/v1"
    llm_model: str = "GigaChat"
    llm_timeout: float = 30.0

    # GigaChat-specific settings
    gigachat_use_oauth: bool = False
    gigachat_token_url: str = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
    gigachat_scope: str = "GIGACHAT_API_PERS"
    # Optional client credentials. When both are set, OAuth uses HTTP Basic
    # auth (base64(client_id:client_secret)); otherwise the API key is sent
    # as a Bearer token for backwards compatibility with custom proxies.
    gigachat_client_id: str = ""
    gigachat_client_secret: str = ""

    # Cache settings
    cache_ttl_seconds: int = 300
    cache_max_size: int = 1000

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

    @property
    def has_gigachat_credentials(self) -> bool:
        """Return True when both GigaChat client credentials are configured."""
        return bool(self.gigachat_client_id.strip() and self.gigachat_client_secret.strip())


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
