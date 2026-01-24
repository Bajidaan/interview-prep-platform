"""
Universal AI Interface Pattern - OpenAI Provider

OpenAI implementation of the BaseLLMProvider interface.
Supports GPT models, embeddings, and streaming.
"""

from typing import Any, AsyncGenerator

import openai
from openai import AsyncOpenAI

from app.services.ai.base import BaseLLMProvider, LLMResponse, Message


class OpenAIProvider(BaseLLMProvider):
    """
    OpenAI LLM provider implementation.

    Supports:
    - GPT-4, GPT-4-Turbo, GPT-3.5-Turbo models
    - Streaming responses
    - Embeddings via text-embedding-3-small/large
    """

    def __init__(self, model: str, api_key: str, **kwargs: Any) -> None:
        """Initialize OpenAI provider."""
        super().__init__(model, api_key, **kwargs)
        self.client = AsyncOpenAI(api_key=api_key)
        self.embedding_model = kwargs.get("embedding_model", "text-embedding-3-small")

    @property
    def provider_name(self) -> str:
        """Return provider name."""
        return "openai"

    async def chat_async(
        self,
        messages: list[Message],
        temperature: float = 0.7,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Perform async chat completion with OpenAI."""
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[m.to_dict() for m in messages],
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs,
            )

            choice = response.choices[0]
            usage = response.usage

            return LLMResponse(
                content=choice.message.content or "",
                model=response.model,
                provider=self.provider_name,
                usage={
                    "prompt_tokens": usage.prompt_tokens if usage else 0,
                    "completion_tokens": usage.completion_tokens if usage else 0,
                    "total_tokens": usage.total_tokens if usage else 0,
                },
                finish_reason=choice.finish_reason,
                metadata={"id": response.id},
            )

        except openai.APIError as e:
            raise RuntimeError(f"OpenAI API error: {e}") from e

    async def stream_chat_async(
        self,
        messages: list[Message],
        temperature: float = 0.7,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        """Stream chat completion responses from OpenAI."""
        try:
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=[m.to_dict() for m in messages],
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
                **kwargs,
            )

            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except openai.APIError as e:
            raise RuntimeError(f"OpenAI API streaming error: {e}") from e

    async def generate_embeddings(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings using OpenAI's embedding models."""
        try:
            response = await self.client.embeddings.create(
                model=self.embedding_model,
                input=texts,
            )
            return [item.embedding for item in response.data]

        except openai.APIError as e:
            raise RuntimeError(f"OpenAI embedding error: {e}") from e
