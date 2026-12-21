"""OpenAI models."""

import openai
from pydantic import ValidationError

from app.services.ai.base import (
    MAX_OUTPUT_TOKENS,
    MAX_RETRIES,
    TIMEOUT_SECONDS,
    BaseLLMProvider,
    LLMError,
    LLMOutputError,
    T,
)


class OpenAIProvider(BaseLLMProvider):
    """GPT models through the Responses API with structured outputs."""

    name = "openai"

    def __init__(self, model: str, api_key: str, client: openai.AsyncOpenAI | None = None):
        self.model = model
        self.client = client or openai.AsyncOpenAI(
            api_key=api_key, timeout=TIMEOUT_SECONDS, max_retries=MAX_RETRIES
        )

    async def generate(self, system: str, user: str, schema: type[T]) -> T:
        """Ask the model for output that matches the schema."""
        try:
            response = await self.client.responses.parse(
                model=self.model,
                max_output_tokens=MAX_OUTPUT_TOKENS,
                instructions=system,
                input=user,
                reasoning={"effort": "medium"},
                text_format=schema,
                store=False,  # answers are personal, so don't keep them at OpenAI
            )
        except ValidationError as e:
            raise LLMOutputError(f"output did not match the schema ({e.error_count()} errors)") from e
        except openai.OpenAIError as e:
            raise LLMError(f"{type(e).__name__}: {e}") from e
        if response.status != "completed" or response.output_parsed is None:
            raise LLMOutputError(f"no usable output, status: {response.status}")
        return response.output_parsed
