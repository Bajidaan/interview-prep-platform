"""API Routes Module."""

from fastapi import APIRouter

from app.api.v1 import auth, users, interviews, questions, feedback, analytics, media, payments

api_router = APIRouter()

# Auth router already has /auth prefix defined in the router itself
api_router.include_router(auth.router)
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(interviews.router, prefix="/interviews", tags=["Interviews"])
api_router.include_router(questions.router, prefix="/questions", tags=["Questions"])
api_router.include_router(feedback.router, prefix="/feedback", tags=["Feedback"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
api_router.include_router(media.router, prefix="/media", tags=["Media"])
api_router.include_router(payments.router, prefix="/payments", tags=["Payments"])
