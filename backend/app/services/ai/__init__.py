"""
AI Services Module - Universal AI Interface Pattern

This module implements the Universal AI Interface Pattern for LLM abstraction,
providing a provider-agnostic interface to interact with various LLM providers
(OpenAI, Anthropic, etc.) through a unified API.

Key Components:
- base.py: Abstract base class defining the LLM interface
- factory.py: Factory for creating LLM provider instances
- openai_provider.py: OpenAI implementation
- anthropic_provider.py: Anthropic/Claude implementation
"""

from app.services.ai.base import BaseLLMProvider, LLMResponse, Message
from app.services.ai.factory import LLMFactory, get_llm_provider
from app.services.ai.evaluator import AnswerEvaluator
from app.services.ai.feedback_generator import FeedbackGenerator
from app.services.ai.question_generator import QuestionGenerator

__all__ = [
    "BaseLLMProvider",
    "LLMResponse",
    "Message",
    "LLMFactory",
    "get_llm_provider",
    "AnswerEvaluator",
    "FeedbackGenerator",
    "QuestionGenerator",
]
