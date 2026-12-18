from pathlib import Path
from typing import TypeVar
import asyncio
from pydantic import BaseModel

from backend.schemas.content import BlogPost, LinkedInPost, RetailerPresentation
from backend.schemas.context import CampaignContext
from backend.services.llm_service import LLMService

PROMPTS_DIR = Path(__file__).resolve().parents[1] / "prompts"

T = TypeVar("T", bound=BaseModel)


class ContentGenerator:

    def __init__(self, llm: LLMService):
        self.llm = llm

    def _generate(self, context: CampaignContext, prompt_file: str, schema: type[T]) -> T:
        template = (PROMPTS_DIR / prompt_file).read_text(encoding="utf-8")
        prompt = template.format(context=context.model_dump_json())

        return self.llm.generate_structured(prompt=prompt, schema=schema)

    def generate_blog(self, context: CampaignContext) -> BlogPost:
        return self._generate(context, "generate_blog.txt", BlogPost)

    def generate_linkedin(self, context: CampaignContext) -> LinkedInPost:
        return self._generate(context, "generate_linkedin.txt", LinkedInPost)

    def generate_presentation(self, context: CampaignContext) -> RetailerPresentation:
        return self._generate(context, "generate_presentation.txt", RetailerPresentation)

    async def _generate_and_save(self, generator, context: CampaignContext, output_path: Path, schema: type[BaseModel]):
        if output_path.exists():
            return schema.model_validate_json(output_path.read_text(encoding="utf-8"))

        draft = await asyncio.to_thread(generator, context)
        output_path.write_text(draft.model_dump_json(indent=2), encoding="utf-8")

        return draft

    async def generate_all(self, context: CampaignContext, output_dir: Path) -> dict:
        output_dir.mkdir(parents=True, exist_ok=True)

        tasks = {
            "blog": self._generate_and_save(self.generate_blog, context, output_dir / "blog_draft.json", BlogPost),
            "linkedin": self._generate_and_save(self.generate_linkedin, context, output_dir / "linkedin_draft.json", LinkedInPost),
            "presentation": self._generate_and_save(self.generate_presentation, context, output_dir / "presentation_draft.json", RetailerPresentation)
        }

        results = await asyncio.gather(*tasks.values(), return_exceptions=True)

        return dict(zip(tasks.keys(), results))