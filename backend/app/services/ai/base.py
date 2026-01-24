"""
Universal AI Interface Pattern - Base LLM Provider

This module defines the abstract interface for LLM providers,
enabling provider-agnostic code that can work with any LLM backend.

The pattern provides:
- Unified message format
- Standardized response structure
- Common interface for chat, completion, and streaming
- Error handling abstraction
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncGenerator


class MessageRole(str, Enum):
    """Message role enum following OpenAI convention."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


@dataclass
class Message:
    """Universal message format for LLM communication."""

    role: MessageRole
    content: str
    name: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for API calls."""
        result = {"role": self.role.value, "content": self.content}
        if self.name:
            result["name"] = self.name
        return result


@dataclass
class LLMResponse:
    """Standardized LLM response."""

    content: str
    model: str
    provider: str
    usage: dict[str, int] = field(default_factory=dict)
    finish_reason: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def total_tokens(self) -> int:
        """Get total tokens used."""
        return self.usage.get("total_tokens", 0)


class BaseLLMProvider(ABC):
    """
    Abstract base class for LLM providers.

    Implements the Universal AI Interface Pattern, providing a
    provider-agnostic interface for LLM operations.

    Subclasses must implement:
    - chat(): Synchronous chat completion
    - chat_async(): Asynchronous chat completion
    - stream_chat_async(): Streaming chat completion

    Usage:
        provider = LLMFactory.create("openai")
        response = await provider.chat_async([
            Message(role=MessageRole.SYSTEM, content="You are a helpful assistant."),
            Message(role=MessageRole.USER, content="Hello!"),
        ])
    """

    def __init__(self, model: str, api_key: str, **kwargs: Any) -> None:
        """
        Initialize the LLM provider.

        Args:
            model: The model identifier to use
            api_key: API key for authentication
            **kwargs: Additional provider-specific configuration
        """
        self.model = model
        self.api_key = api_key
        self.config = kwargs

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the provider name (e.g., 'openai', 'anthropic')."""
        pass

    @abstractmethod
    async def chat_async(
        self,
        messages: list[Message],
        temperature: float = 0.7,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """
        Perform async chat completion.

        Args:
            messages: List of messages in the conversation
            temperature: Sampling temperature (0.0-2.0)
            max_tokens: Maximum tokens in response
            **kwargs: Additional provider-specific parameters

        Returns:
            LLMResponse with the model's response
        """
        pass

    @abstractmethod
    async def stream_chat_async(
        self,
        messages: list[Message],
        temperature: float = 0.7,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """
        Stream chat completion responses.

        Args:
            messages: List of messages in the conversation
            temperature: Sampling temperature (0.0-2.0)
            max_tokens: Maximum tokens in response
            **kwargs: Additional provider-specific parameters

        Yields:
            String chunks of the response as they're generated
        """
        pass

    def chat(
        self,
        messages: list[Message],
        temperature: float = 0.7,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """
        Synchronous wrapper for chat completion.

        Default implementation uses asyncio.run().
        Override if the provider has a native sync API.
        """
        import asyncio

        return asyncio.run(self.chat_async(messages, temperature, max_tokens, **kwargs))

    async def generate_embeddings(self, texts: list[str]) -> list[list[float]]:
        """
        Generate embeddings for the given texts.

        Override in subclasses that support embeddings.

        Args:
            texts: List of texts to embed

        Returns:
            List of embedding vectors
        """
        raise NotImplementedError(f"{self.provider_name} does not support embeddings")
