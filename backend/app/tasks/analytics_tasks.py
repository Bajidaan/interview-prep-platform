"""Analytics aggregation background tasks."""

from app.tasks.celery_app import celery_app


@celery_app.task
def aggregate_daily_analytics():
    """Daily task to aggregate analytics data."""
    # TODO: Implement daily aggregation
    pass


@celery_app.task
def calculate_user_insights(user_id: str):
    """Calculate insights for a specific user."""
    # TODO: Implement user insights calculation
    pass
