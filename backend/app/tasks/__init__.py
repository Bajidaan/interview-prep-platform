"""Celery background tasks."""

from app.tasks.celery_app import celery_app
from app.tasks.ai_tasks import evaluate_answer_task, generate_feedback_task
from app.tasks.video_tasks import process_video_task
from app.tasks.email_tasks import send_email_task

__all__ = [
    "celery_app",
    "evaluate_answer_task",
    "generate_feedback_task",
    "process_video_task",
    "send_email_task",
]
