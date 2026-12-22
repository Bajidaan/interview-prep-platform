"""API v1 routes."""

from fastapi import APIRouter

from app.api.v1 import auth, interviews, questions, users

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(interviews.router, prefix="/interviews", tags=["Interviews"])
api_router.include_router(questions.router, prefix="/questions", tags=["Questions"])

__all__ = ["api_router"]
