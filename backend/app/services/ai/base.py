"""The interface every AI provider implements."""

from abc import ABC, abstractmethod
from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

# Room for the model's reasoning as well as its answer
MAX_OUTPUT_TOKENS = 16_000
TIMEOUT_SECONDS = 90
MAX_RETRIES = 1  # the SDKs retry dropped connections, rate limits and server errors


class LLMError(Exception):
    """The provider could not be reached or rejected the request."""


class LLMOutputError(LLMError):
    """The provider answered, but not with usable output. Asking again may help."""


class BaseLLMProvider(ABC):
    """Turns a prompt into a validated object, whichever company runs the model."""

    name: str
    model: str

    @property
    def label(self) -> str:
        """Provider and model, stored with each piece of feedback."""
        return f"{self.name}:{self.model}"

    @abstractmethod
    async def generate(self, system: str, user: str, schema: type[T]) -> T:
        """Return the model's answer as an instance of `schema`, or raise LLMError."""
