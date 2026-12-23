from typing import Literal
from pydantic import BaseModel, Field


class EvaluationScores(BaseModel):
    factual_accuracy: int = Field(ge=0, le=10)
    brand_compliance: int = Field(ge=0, le=10)
    audience_relevance: int = Field(ge=0, le=10)
    customer_insight_grounding: int = Field(ge=0, le=10)
    content_quality: int = Field(ge=0, le=10)


class EvaluationIssue(BaseModel):
    category: str
    severity: Literal["critical", "major", "minor"]
    offending_text: str
    explanation: str
    expected_correction: str
    reference_ids: list[str]


class EvaluationResult(BaseModel):
    passed: bool
    scores: EvaluationScores
    issues: list[EvaluationIssue]
    summary: str