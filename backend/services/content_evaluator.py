import json
from pathlib import Path

from pydantic import BaseModel

from backend.schemas.context import CampaignContext
from backend.schemas.evaluation import EvaluationResult
from backend.services.llm_service import LLMService

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts/evaluate_content.txt"


class ContentEvaluator:

    def __init__(self, llm: LLMService):
        self.llm = llm
        self.prompt_template = PROMPT_PATH.read_text(encoding="utf-8")

    def evaluate(self, deliverable_type: str, content: BaseModel, context: CampaignContext, survey_responses: list[dict]) -> EvaluationResult:
        prompt = self.prompt_template.format(
            deliverable_type=deliverable_type,
            context=context.model_dump_json(),
            survey_responses=json.dumps(survey_responses),
            content=content.model_dump_json()
        )

        result = self.llm.generate_structured(prompt=prompt, schema=EvaluationResult)
        result.passed = self._check_pass_criteria(result)

        return result

    @staticmethod
    def _check_pass_criteria(result: EvaluationResult) -> bool:
        scores = result.scores

        blocking_issues = any(
            issue.severity in ("critical", "major") for issue in result.issues
        )

        return (
            not blocking_issues
            and scores.factual_accuracy >= 9
            and scores.brand_compliance >= 9
            and scores.audience_relevance >= 8
            and scores.customer_insight_grounding >= 8
            and scores.content_quality >= 8
        )