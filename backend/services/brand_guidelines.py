from pathlib import Path

from backend.schemas.brand import BrandGuidelines
from backend.services.document_parser import parse_docx
from backend.services.llm_service import LLMService

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts/extract_brand_guidelines.txt"


class BrandGuidelinesService:

    def __init__(self, llm: LLMService):
        self.llm = llm
        self.prompt_template = PROMPT_PATH.read_text(encoding="utf-8")

    def extract(self, file_path: str) -> BrandGuidelines:
        guidelines = parse_docx(file_path)

        if not guidelines.strip():
            raise ValueError("Brand guidelines document is empty")

        prompt = self.prompt_template.format(guidelines=guidelines)
        result = self.llm.generate_structured(prompt=prompt, schema=BrandGuidelines)

        rule_ids = [rule.rule_id for rule in result.rules]

        if len(rule_ids) != len(set(rule_ids)):
            raise ValueError("Duplicate brand rule IDs")

        return result