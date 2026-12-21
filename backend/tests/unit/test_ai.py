"""The AI layer. The real SDKs run here, against a pretend HTTP server."""

import json

import anthropic
import httpx2
import openai
import pytest

from app.core.config import settings
from app.core.exceptions import AIServiceError
from app.services.ai import factory
from app.services.ai.anthropic_provider import AnthropicProvider
from app.services.ai.base import LLMError, LLMOutputError
from app.services.ai.interviewer import AnswerEvaluation, QuestionSet
from app.services.ai.openai_provider import OpenAIProvider

GOOD = json.dumps({"questions": [{"text": "Why?", "category": "Technical", "key_points": ["a"]}]})
BLANK = json.dumps({"questions": [{"text": " ", "category": "technical", "key_points": []}]})


def claude(output=GOOD, stop_reason="end_turn"):
    thinking = {"type": "thinking", "thinking": "", "signature": "s"}
    return {
        "id": "msg_1", "type": "message", "role": "assistant", "model": "m",
        "content": [thinking, *([{"type": "text", "text": output}] if output else [])],
        "stop_reason": stop_reason, "stop_sequence": None,
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }  # fmt: skip


def gpt(output=GOOD, status="completed", refusal=None):
    part = (
        {"type": "refusal", "refusal": refusal}
        if refusal
        else {"type": "output_text", "text": output, "annotations": []}
    )
    message = {
        "id": "o", "type": "message", "role": "assistant", "status": status, "content": [part]
    }  # fmt: skip
    return {
        "id": "r", "object": "response", "created_at": 0, "model": "m", "status": status,
        "output": [message], "parallel_tool_calls": True, "tool_choice": "auto", "tools": [],
    }  # fmt: skip


def make(kind, status, body):
    """A provider whose HTTP requests get a fixed reply, and the list of request bodies."""
    sent = []

    def reply(request):
        sent.append(json.loads(request.content))
        return httpx2.Response(status, json=body)

    http = httpx2.AsyncClient(transport=httpx2.MockTransport(reply))
    if kind == "claude":
        client = anthropic.AsyncAnthropic(api_key="x", http_client=http, max_retries=0)
        return AnthropicProvider("some-model", "x", client), sent
    client = openai.AsyncOpenAI(api_key="x", http_client=http, max_retries=0)
    return OpenAIProvider("some-model", "x", client), sent


@pytest.mark.parametrize(("kind", "body"), [("claude", claude()), ("gpt", gpt())])
async def test_good_answer(kind, body):
    provider, sent = make(kind, 200, body)
    result = await provider.generate("the rules", "the job", QuestionSet)
    assert result.questions[0].category.value == "technical"

    assert sent[0]["model"] == "some-model"
    assert "temperature" not in sent[0]  # current models reject it
    if kind == "claude":
        assert sent[0]["system"] == "the rules"
        assert sent[0]["output_config"]["effort"] == "medium"
        assert sent[0]["output_config"]["format"]["type"] == "json_schema"
    else:
        assert sent[0]["instructions"] == "the rules"
        assert sent[0]["store"] is False
        assert sent[0]["text"]["format"]["strict"] is True


@pytest.mark.parametrize(
    ("kind", "body"),
    [
        ("claude", claude(BLANK)),
        ("claude", claude(GOOD[:30], "max_tokens")),
        ("claude", claude(None, "refusal")),
        ("gpt", gpt(BLANK)),
        ("gpt", gpt(GOOD[:30], "incomplete")),
        ("gpt", gpt(refusal="No")),
    ],
)
async def test_unusable_output(kind, body):
    provider, _ = make(kind, 200, body)
    with pytest.raises(LLMOutputError):
        await provider.generate("s", "u", QuestionSet)


@pytest.mark.parametrize("kind", ["claude", "gpt"])
@pytest.mark.parametrize("status", [400, 401, 429, 500])
async def test_api_errors(kind, status):
    provider, _ = make(kind, status, {"error": {"type": "x", "message": "y"}})
    with pytest.raises(LLMError) as caught:
        await provider.generate("s", "u", QuestionSet)
    assert not isinstance(caught.value, LLMOutputError)


def test_overall_score_is_weighted():
    evaluation = AnswerEvaluation(
        question_number=1, content_score=80, communication_score=60, structure_score=40,
        summary="s", strengths=[], improvements=["i"], example_answer="e",
    )  # fmt: skip
    assert evaluation.overall_score == 65


@pytest.fixture
def choose(monkeypatch):
    def choose(**values):
        for name, value in values.items():
            monkeypatch.setattr(settings, name, value)
        return factory.get_llm_provider.__wrapped__()

    return choose


def test_factory(choose):
    assert choose(DEFAULT_LLM_PROVIDER="fake").label == "fake:sample"
    chosen = choose(DEFAULT_LLM_PROVIDER="anthropic", ANTHROPIC_API_KEY="k", ANTHROPIC_MODEL="m")
    assert chosen.label == "anthropic:m"
    chosen = choose(DEFAULT_LLM_PROVIDER="openai", OPENAI_API_KEY="k", OPENAI_MODEL="m")
    assert chosen.label == "openai:m"


@pytest.mark.parametrize(
    "values",
    [
        {"DEFAULT_LLM_PROVIDER": "anthropic", "ANTHROPIC_API_KEY": ""},
        {"DEFAULT_LLM_PROVIDER": "openai", "OPENAI_API_KEY": ""},
        {"DEFAULT_LLM_PROVIDER": "fake", "ENVIRONMENT": "production"},
    ],
)
def test_factory_refuses(choose, values):
    with pytest.raises(AIServiceError, match="not set up"):
        choose(**values)
