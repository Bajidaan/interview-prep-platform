"""AI-related background tasks."""

from app.tasks.celery_app import celery_app


@celery_app.task(bind=True, max_retries=3)
def evaluate_answer_task(self, response_id: str, question: str, answer: str):
    """Background task to evaluate an answer using AI."""
    try:
        # TODO: Implement async evaluation in sync context
        # from app.services.ai import AnswerEvaluator
        # evaluator = AnswerEvaluator()
        # result = asyncio.run(evaluator.evaluate(question, answer))
        return {"status": "completed", "response_id": response_id}
    except Exception as exc:
        self.retry(exc=exc, countdown=60)


@celery_app.task(bind=True, max_retries=3)
def generate_feedback_task(self, response_id: str, evaluation: dict):
    """Background task to generate detailed feedback."""
    try:
        # TODO: Implement feedback generation
        return {"status": "completed", "response_id": response_id}
    except Exception as exc:
        self.retry(exc=exc, countdown=60)
