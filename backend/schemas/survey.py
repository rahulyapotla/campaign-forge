from typing import Literal
from pydantic import BaseModel


class CustomerInsight(BaseModel):
    insight_id: str
    category: Literal["pain_point", "preference", "purchase_motivation", "complaint", "positive_feedback"]
    theme: str
    description: str
    customer_segments: list[str]
    supporting_response_ids: list[str]


class SurveyInsights(BaseModel):
    insights: list[CustomerInsight]