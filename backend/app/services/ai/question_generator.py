"""Question generation service using Universal AI Interface."""

from app.services.ai.base import Message, MessageRole
from app.services.ai.factory import get_llm_provider


class QuestionGenerator:
    """
    Generates interview questions using the Universal AI Interface.

    Dynamically creates questions based on role, difficulty,
    and previous answers for adaptive interviews.
    """

    def __init__(self, provider_name: str | None = None) -> None:
        """Initialize question generator."""
        self.provider = get_llm_provider(provider_name)

    async def generate_question(
        self,
        category: str,
        difficulty: str,
        target_role: str | None = None,
        previous_questions: list[str] | None = None,
    ) -> dict:
        """
        Generate a new interview question.

        Args:
            category: Question category (behavioral, technical, etc.)
            difficulty: Difficulty level (easy, medium, hard)
            target_role: Optional target job role
            previous_questions: List of already asked questions to avoid

        Returns:
            Dictionary with question text and metadata
        """
        system_prompt = """You are an expert interview question designer.
        Create realistic, challenging interview questions that assess
        candidates appropriately for the specified role and difficulty."""

        previous_qs = previous_questions or []
        previous_list = "\n".join([f"- {q}" for q in previous_qs[-5:]]) if previous_qs else "None"

        user_prompt = f"""Generate a {difficulty} {category} interview question.
Target Role: {target_role or 'General'}

Previously Asked Questions (avoid similar):
{previous_list}

Provide the question and 3-5 key points that a good answer should cover."""

        messages = [
            Message(role=MessageRole.SYSTEM, content=system_prompt),
            Message(role=MessageRole.USER, content=user_prompt),
        ]

        response = await self.provider.chat_async(
            messages=messages,
            temperature=0.7,
        )

        return {
            "question": response.content,
            "category": category,
            "difficulty": difficulty,
            "llm_provider": self.provider.provider_name,
        }

    async def generate_follow_up(
        self,
        original_question: str,
        user_answer: str,
    ) -> str:
        """
        Generate a follow-up question based on the user's answer.

        Args:
            original_question: The question that was asked
            user_answer: User's response to probe further

        Returns:
            Follow-up question string
        """
        system_prompt = """You are an interviewer asking thoughtful follow-up questions.
        Probe deeper into the candidate's experience or clarify important points."""

        user_prompt = f"""Original Question: {original_question}

Candidate's Answer: {user_answer}

Generate a brief follow-up question that either:
1. Probes deeper into a specific detail they mentioned
2. Asks for clarification on an important point
3. Explores a related aspect they didn't cover"""

        messages = [
            Message(role=MessageRole.SYSTEM, content=system_prompt),
            Message(role=MessageRole.USER, content=user_prompt),
        ]

        response = await self.provider.chat_async(
            messages=messages,
            temperature=0.6,
        )

        return response.content
