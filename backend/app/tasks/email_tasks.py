"""Email sending background tasks."""

from app.tasks.celery_app import celery_app


@celery_app.task(bind=True, max_retries=3)
def send_email_task(self, to_email: str, subject: str, body: str, html: str | None = None):
    """Background task to send an email."""
    try:
        # TODO: Implement email sending
        return {"status": "sent", "to": to_email}
    except Exception as exc:
        self.retry(exc=exc, countdown=60)


@celery_app.task
def send_interview_summary_email(user_id: str, interview_id: str):
    """Send interview summary email after completion."""
    # TODO: Implement summary email
    pass
