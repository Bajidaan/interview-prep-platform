"""Answer evaluation service using Universal AI Interface."""

from app.services.ai.base import Message, MessageRole
from app.services.ai.factory import get_llm_provider
from app.services.ai.prompts.evaluation import EVALUATION_SYSTEM_PROMPT, EVALUATION_USER_PROMPT


class AnswerEvaluator:
    """
    Evaluates user answers using the Universal AI Interface.

    Uses the configured LLM provider to analyze interview responses
    and generate scores and feedback.
    """

    def __init__(self, provider_name: str | None = None) -> None:
        """
        Initialize evaluator with an LLM provider.

        Args:
            provider_name: Optional specific provider to use
        """
        self.provider = get_llm_provider(provider_name)

    async def evaluate(
        self,
        question: str,
        answer: str,
        question_category: str = "general",
        ideal_answer_points: str | None = None,
    ) -> dict:
        """
        Evaluate a user's answer to an interview question.

        Args:
            question: The interview question
            answer: User's transcribed answer
            question_category: Category (behavioral, technical, etc.)
            ideal_answer_points: Optional ideal answer criteria

        Returns:
            Dictionary with scores and feedback
        """
        messages = [
            Message(
                role=MessageRole.SYSTEM,
                content=EVALUATION_SYSTEM_PROMPT,
            ),
            Message(
                role=MessageRole.USER,
                content=EVALUATION_USER_PROMPT.format(
                    category=question_category,
                    question=question,
                    answer=answer,
                    ideal_points=ideal_answer_points or "Not provided",
                ),
            ),
        ]

        response = await self.provider.chat_async(
            messages=messages,
            temperature=0.3,  # Lower temperature for more consistent evaluation
        )

        # Parse the structured response
        # TODO: Implement JSON parsing of evaluation response
        return {
            "overall_score": 75,
            "content_score": 80,
            "communication_score": 70,
            "structure_score": 75,
            "summary": response.content,
            "llm_provider": self.provider.provider_name,
        }
