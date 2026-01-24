"""Feedback generation service using Universal AI Interface."""

from app.services.ai.base import Message, MessageRole
from app.services.ai.factory import get_llm_provider


class FeedbackGenerator:
    """
    Generates detailed feedback using the Universal AI Interface.

    Provides constructive feedback, improvement suggestions,
    and example answers for interview responses.
    """

    def __init__(self, provider_name: str | None = None) -> None:
        """Initialize feedback generator."""
        self.provider = get_llm_provider(provider_name)

    async def generate_feedback(
        self,
        question: str,
        answer: str,
        evaluation_scores: dict,
    ) -> dict:
        """
        Generate detailed feedback for an answer.

        Args:
            question: The interview question
            answer: User's transcribed answer
            evaluation_scores: Scores from the evaluator

        Returns:
            Dictionary with detailed feedback
        """
        system_prompt = """You are an expert interview coach providing constructive feedback.
        Be encouraging but honest. Focus on specific, actionable improvements.
        Structure your feedback clearly with strengths and areas for improvement."""

        user_prompt = f"""Question: {question}

User's Answer: {answer}

Evaluation Scores:
- Overall: {evaluation_scores.get('overall_score', 'N/A')}/100
- Content: {evaluation_scores.get('content_score', 'N/A')}/100
- Communication: {evaluation_scores.get('communication_score', 'N/A')}/100
- Structure: {evaluation_scores.get('structure_score', 'N/A')}/100

Please provide:
1. 2-3 specific strengths in this answer
2. 2-3 areas for improvement with actionable suggestions
3. An example of how to strengthen the weakest part of the answer"""

        messages = [
            Message(role=MessageRole.SYSTEM, content=system_prompt),
            Message(role=MessageRole.USER, content=user_prompt),
        ]

        response = await self.provider.chat_async(
            messages=messages,
            temperature=0.5,
        )

        return {
            "detailed_feedback": response.content,
            "llm_provider": self.provider.provider_name,
        }
