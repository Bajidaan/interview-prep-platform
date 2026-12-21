"""Question bank endpoints."""

from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentSuperuser, CurrentUser, DbSession
from app.core.exceptions import QuestionNotFoundError
from app.repositories.question_repository import QuestionRepository
from app.schemas.question import QuestionCreate, QuestionResponse

router = APIRouter()


@router.get("", response_model=list[QuestionResponse])
async def list_questions(
    current_user: CurrentUser,
    db: DbSession,
    category: str | None = Query(None, description="Filter by category"),
    difficulty: str | None = Query(None, description="Filter by difficulty"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[QuestionResponse]:
    """List active questions from the question bank."""
    questions = await QuestionRepository(db).search(
        category=category, difficulty=difficulty, limit=limit, offset=offset
    )
    return [QuestionResponse.model_validate(q) for q in questions]


@router.get("/{question_id}", response_model=QuestionResponse)
async def get_question(
    question_id: UUID, current_user: CurrentUser, db: DbSession
) -> QuestionResponse:
    """Get question by ID."""
    question = await QuestionRepository(db).get_from_bank(question_id)
    if question is None:
        raise QuestionNotFoundError(question_id)
    return QuestionResponse.model_validate(question)


@router.post("", response_model=QuestionResponse, status_code=status.HTTP_201_CREATED)
async def create_question(
    data: QuestionCreate, current_admin: CurrentSuperuser, db: DbSession
) -> QuestionResponse:
    """Create a new question (admin only)."""
    question = await QuestionRepository(db).create(data)
    return QuestionResponse.model_validate(question)
