import json
from pathlib import Path

from backend.schemas.content import BlogPost
from backend.schemas.context import CampaignContext
from backend.services.llm_service import LLMService
from backend.services.content_evaluator import ContentEvaluator


def main():
    output_dir = Path("data/outputs")
    llm = LLMService(provider="openrouter")

    context = CampaignContext.model_validate_json((output_dir / "campaign_context.json").read_text())
    blog = BlogPost.model_validate_json((output_dir / "blog_draft.json").read_text())
    responses = json.loads((output_dir / "cleaned_survey.json").read_text())

    evaluator = ContentEvaluator(llm)
    evaluation = evaluator.evaluate("blog", blog, context, responses)

    output = evaluation.model_dump_json(indent=2)
    (output_dir / "blog_evaluation.json").write_text(output, encoding="utf-8")

    print(output)


if __name__ == "__main__":
    main()

  