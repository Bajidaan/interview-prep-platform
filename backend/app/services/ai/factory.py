"""Chooses the AI provider from the settings."""

from functools import lru_cache

from app.core.config import settings
from app.core.exceptions import AIServiceError
from app.core.logging import get_logger
from app.services.ai.anthropic_provider import AnthropicProvider
from app.services.ai.base import BaseLLMProvider
from app.services.ai.fake_provider import FakeProvider
from app.services.ai.openai_provider import OpenAIProvider

logger = get_logger(__name__)


@lru_cache
def get_llm_provider() -> BaseLLMProvider:
    """Return the configured provider, created once so its connections are reused."""
    name = settings.DEFAULT_LLM_PROVIDER
    if name == "fake":
        if settings.is_production():
            raise _not_set_up("DEFAULT_LLM_PROVIDER=fake is not allowed in production")
        return FakeProvider()
    if name == "anthropic":
        if not settings.ANTHROPIC_API_KEY:
            raise _not_set_up("ANTHROPIC_API_KEY is empty")
        return AnthropicProvider(settings.ANTHROPIC_MODEL, settings.ANTHROPIC_API_KEY)
    if not settings.OPENAI_API_KEY:
        raise _not_set_up("OPENAI_API_KEY is empty")
    return OpenAIProvider(settings.OPENAI_MODEL, settings.OPENAI_API_KEY)


def _not_set_up(reason: str) -> AIServiceError:
    logger.error(f"AI is not set up: {reason}")
    return AIServiceError("AI is not set up on this server")
