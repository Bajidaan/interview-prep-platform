"""API v1 Routes."""

from app.api.v1.auth import router as auth_router
from app.api.v1.users import router as users_router
from app.api.v1.interviews import router as interviews_router
from app.api.v1.questions import router as questions_router
from app.api.v1.feedback import router as feedback_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.media import router as media_router
from app.api.v1.payments import router as payments_router

__all__ = [
    "auth_router",
    "users_router", 
    "interviews_router",
    "questions_router",
    "feedback_router",
    "analytics_router",
    "media_router",
    "payments_router",
]
