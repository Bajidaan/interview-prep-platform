"""Stand-in for a real AI, for tests and for local work without an API key."""

import json

from app.models.question import QuestionCategory
from app.services.ai.base import BaseLLMProvider, T
from app.services.ai.interviewer import (
    QUESTION_COUNT,
    AnswerEvaluation,
    EvaluationSet,
    GeneratedQuestion,
    QuestionSet,
)


class FakeProvider(BaseLLMProvider):
    """Returns sample text, labelled as such. Its scores mean nothing."""

    name = "fake"
    model = "sample"

    async def generate(self, system: str, user: str, schema: type[T]) -> T:
        """Return canned output for the schemas the interviewer uses."""
        content = json.loads(user)
        if schema is QuestionSet:
            return QuestionSet(  # type: ignore[return-value]
                questions=[
                    GeneratedQuestion(
                        text=f"[Sample question {n}] Tell me about your work as {content['role']}.",
                        category=QuestionCategory.BEHAVIORAL,
                        key_points=["A specific example", "Your own part in it", "The result"],
                    )
                    for n in range(1, QUESTION_COUNT + 1)
                ]
            )
        if schema is EvaluationSet:
            return EvaluationSet(  # type: ignore[return-value]
                evaluations=[self._evaluate(a) for a in content["answers"]]
            )
        raise NotImplementedError(schema.__name__)

    @staticmethod
    def _evaluate(answer: dict) -> AnswerEvaluation:
        score = min(100, len(answer["answer"].split()))
        return AnswerEvaluation(
            question_number=answer["question_number"],
            content_score=score,
            communication_score=score,
            structure_score=score,
            summary="[Sample feedback] No AI read this answer; the score is its word count.",
            strengths=["[Sample] You wrote an answer."],
            improvements=["[Sample] Add an API key to get real feedback."],
            example_answer="[Sample] A stronger answer would appear here.",
        )
