"""Question bank endpoints."""

from uuid import UUID

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, DbSession
from app.schemas.question import QuestionCreate, QuestionResponse
from app.repositories.question_repository import QuestionRepository

router = APIRouter()


@router.get("/", response_model=list[QuestionResponse])
async def list_questions(
    current_user: CurrentUser,
    db: DbSession,
    category: str | None = Query(None, description="Filter by category"),
    difficulty: str | None = Query(None, description="Filter by difficulty"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[QuestionResponse]:
    """List questions from the question bank."""
    question_repo = QuestionRepository(db)
    questions = await question_repo.get_all(
        category=category,
        difficulty=difficulty,
        limit=limit,
        offset=offset,
    )
    return [QuestionResponse.model_validate(q) for q in questions]


@router.get("/{question_id}", response_model=QuestionResponse)
async def get_question(
    question_id: UUID,
    current_user: CurrentUser,
    db: DbSession,
) -> QuestionResponse:
    """Get question by ID."""
    question_repo = QuestionRepository(db)
    question = await question_repo.get_by_id(question_id)
    return QuestionResponse.model_validate(question)


@router.post("/", response_model=QuestionResponse)
async def create_question(
    data: QuestionCreate,
    current_user: CurrentUser,
    db: DbSession,
) -> QuestionResponse:
    """Create a new question (admin only)."""
    # TODO: Add admin authorization
    question_repo = QuestionRepository(db)
    question = await question_repo.create(**data.model_dump())
    return QuestionResponse.model_validate(question)
