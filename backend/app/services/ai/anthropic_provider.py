"""Claude models."""

import anthropic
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


class AnthropicProvider(BaseLLMProvider):
    """Claude through the Messages API with structured outputs."""

    name = "anthropic"

    def __init__(self, model: str, api_key: str, client: anthropic.AsyncAnthropic | None = None):
        self.model = model
        self.client = client or anthropic.AsyncAnthropic(
            api_key=api_key, timeout=TIMEOUT_SECONDS, max_retries=MAX_RETRIES
        )

    async def generate(self, system: str, user: str, schema: type[T]) -> T:
        """Ask Claude for output that matches the schema."""
        try:
            response = await self.client.messages.parse(
                model=self.model,
                max_tokens=MAX_OUTPUT_TOKENS,
                system=system,
                messages=[{"role": "user", "content": user}],
                output_config={"effort": "medium"},
                output_format=schema,
            )
        except ValidationError as e:
            raise LLMOutputError(f"output did not match the schema ({e.error_count()} errors)") from e
        except anthropic.AnthropicError as e:
            raise LLMError(f"{type(e).__name__}: {e}") from e
        if response.stop_reason != "end_turn" or response.parsed_output is None:
            raise LLMOutputError(f"stopped early: {response.stop_reason}")
        return response.parsed_output
