"""Analytics schemas."""

from datetime import date

from pydantic import BaseModel


class UserAnalytics(BaseModel):
    """User analytics summary."""

    total_interviews: int
    total_questions_answered: int
    average_score: float
    strengths: list[str]
    areas_for_improvement: list[str]


class PerformanceTrend(BaseModel):
    """Performance trend data point."""

    date: date
    score: float
    interviews_count: int
