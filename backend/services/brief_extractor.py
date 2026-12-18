from pathlib import Path

from backend.services.document_parser import parse_docx
from backend.services.llm_service import LLMService
from backend.schemas.campaign import CampaignBrief

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts/extract_campaign.txt"


class BriefExtractor:

    def __init__(self, llm: LLMService):
        self.llm = llm
        self.prompt_template = PROMPT_PATH.read_text(encoding="utf-8")

    def extract(self, file_path: str) -> CampaignBrief:
        brief = parse_docx(file_path)

        if not brief.strip():
            raise ValueError("Campaign brief is empty")

        prompt = self.prompt_template.format(brief=brief)
        return self.llm.generate_structured(prompt=prompt, schema=CampaignBrief)