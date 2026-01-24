"""
Universal AI Interface Pattern - Anthropic Provider

Anthropic/Claude implementation of the BaseLLMProvider interface.
Supports Claude models and streaming.
"""

from typing import Any, AsyncGenerator

import anthropic
from anthropic import AsyncAnthropic

from app.services.ai.base import BaseLLMProvider, LLMResponse, Message, MessageRole


class AnthropicProvider(BaseLLMProvider):
    """
    Anthropic/Claude LLM provider implementation.

    Supports:
    - Claude 3 Opus, Sonnet, Haiku models
    - Streaming responses
    """

    def __init__(self, model: str, api_key: str, **kwargs: Any) -> None:
        """Initialize Anthropic provider."""
        super().__init__(model, api_key, **kwargs)
        self.client = AsyncAnthropic(api_key=api_key)
        self.max_tokens_default = kwargs.get("max_tokens_default", 4096)

    @property
    def provider_name(self) -> str:
        """Return provider name."""
        return "anthropic"

    def _convert_messages(self, messages: list[Message]) -> tuple[str | None, list[dict]]:
        """
        Convert messages to Anthropic format.

        Anthropic uses a separate 'system' parameter, so we extract
        system messages and return them separately.

        Returns:
            Tuple of (system_prompt, messages_list)
        """
        system_prompt = None
        converted_messages = []

        for msg in messages:
            if msg.role == MessageRole.SYSTEM:
                system_prompt = msg.content
            else:
                converted_messages.append({
                    "role": msg.role.value,
                    "content": msg.content,
                })

        return system_prompt, converted_messages

    async def chat_async(
        self,
        messages: list[Message],
        temperature: float = 0.7,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Perform async chat completion with Anthropic."""
        try:
            system_prompt, converted_messages = self._convert_messages(messages)

            params = {
                "model": self.model,
                "messages": converted_messages,
                "temperature": temperature,
                "max_tokens": max_tokens or self.max_tokens_default,
            }

            if system_prompt:
                params["system"] = system_prompt

            response = await self.client.messages.create(**params)

            # Extract content from response
            content = ""
            if response.content:
                content = response.content[0].text

            return LLMResponse(
                content=content,
                model=response.model,
                provider=self.provider_name,
                usage={
                    "prompt_tokens": response.usage.input_tokens,
                    "completion_tokens": response.usage.output_tokens,
                    "total_tokens": response.usage.input_tokens + response.usage.output_tokens,
                },
                finish_reason=response.stop_reason,
                metadata={"id": response.id},
            )

        except anthropic.APIError as e:
            raise RuntimeError(f"Anthropic API error: {e}") from e

    async def stream_chat_async(
        self,
        messages: list[Message],
        temperature: float = 0.7,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """Stream chat completion responses from Anthropic."""
        try:
            system_prompt, converted_messages = self._convert_messages(messages)

            params = {
                "model": self.model,
                "messages": converted_messages,
                "temperature": temperature,
                "max_tokens": max_tokens or self.max_tokens_default,
            }

            if system_prompt:
                params["system"] = system_prompt

            async with self.client.messages.stream(**params) as stream:
                async for text in stream.text_stream:
                    yield text

        except anthropic.APIError as e:
            raise RuntimeError(f"Anthropic API streaming error: {e}") from e
