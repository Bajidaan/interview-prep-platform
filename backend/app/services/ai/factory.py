"""
Universal AI Interface Pattern - LLM Provider Factory

Factory for creating LLM provider instances based on configuration.
Supports dynamic provider selection and fallback mechanisms.
"""

from functools import lru_cache
from typing import Type

from app.core.config import settings
from app.core.exceptions import ExternalServiceError
from app.services.ai.base import BaseLLMProvider


class LLMFactory:
    """
    Factory for creating LLM provider instances.

    Implements the factory pattern for provider-agnostic LLM instantiation.
    Supports registration of new providers and fallback mechanisms.

    Usage:
        # Get default provider
        provider = LLMFactory.create()

        # Get specific provider
        provider = LLMFactory.create("anthropic")

        # Register custom provider
        LLMFactory.register("custom", CustomLLMProvider)
    """

    _providers: dict[str, Type[BaseLLMProvider]] = {}

    @classmethod
    def register(cls, name: str, provider_class: Type[BaseLLMProvider]) -> None:
        """
        Register a new LLM provider.

        Args:
            name: Provider identifier (e.g., "openai", "anthropic")
            provider_class: Provider class implementing BaseLLMProvider
        """
        cls._providers[name.lower()] = provider_class

    @classmethod
    def create(
        cls,
        provider_name: str | None = None,
        model: str | None = None,
        **kwargs,
    ) -> BaseLLMProvider:
        """
        Create an LLM provider instance.

        Args:
            provider_name: Provider to use (defaults to settings.DEFAULT_LLM_PROVIDER)
            model: Model to use (defaults to provider's default model)
            **kwargs: Additional configuration passed to provider

        Returns:
            Configured LLM provider instance

        Raises:
            ExternalServiceError: If provider is not registered or misconfigured
        """
        provider_name = (provider_name or settings.DEFAULT_LLM_PROVIDER).lower()

        # Lazy import and register providers
        if not cls._providers:
            cls._register_default_providers()

        if provider_name not in cls._providers:
            raise ExternalServiceError(
                service="LLM",
                message=f"Unknown provider: {provider_name}. Available: {list(cls._providers.keys())}",
            )

        provider_class = cls._providers[provider_name]

        # Get provider-specific configuration
        if provider_name == "openai":
            api_key = settings.OPENAI_API_KEY
            default_model = settings.OPENAI_MODEL
        elif provider_name == "anthropic":
            api_key = settings.ANTHROPIC_API_KEY
            default_model = settings.ANTHROPIC_MODEL
        else:
            api_key = kwargs.get("api_key", "")
            default_model = kwargs.get("model", "")

        if not api_key:
            raise ExternalServiceError(
                service="LLM",
                message=f"API key not configured for {provider_name}",
            )

        return provider_class(
            model=model or default_model,
            api_key=api_key,
            **kwargs,
        )

    @classmethod
    def _register_default_providers(cls) -> None:
        """Register built-in providers."""
        from app.services.ai.openai_provider import OpenAIProvider
        from app.services.ai.anthropic_provider import AnthropicProvider

        cls.register("openai", OpenAIProvider)
        cls.register("anthropic", AnthropicProvider)

    @classmethod
    def available_providers(cls) -> list[str]:
        """Get list of available provider names."""
        if not cls._providers:
            cls._register_default_providers()
        return list(cls._providers.keys())


@lru_cache
def get_llm_provider(provider_name: str | None = None) -> BaseLLMProvider:
    """
    Get a cached LLM provider instance.

    Use this for singleton-like access to providers.

    Args:
        provider_name: Provider to use (defaults to settings.DEFAULT_LLM_PROVIDER)

    Returns:
        LLM provider instance
    """
    return LLMFactory.create(provider_name)
