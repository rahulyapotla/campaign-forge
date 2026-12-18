import re
from pathlib import Path

import pandas as pd
from presidio_analyzer import AnalyzerEngine
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_anonymizer import AnonymizerEngine
import json

from backend.schemas.survey import SurveyInsights
from backend.services.llm_service import LLMService

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts/extract_survey_insights.txt"

class SurveyProcessor:

    def __init__(self, file_path: str):
        extension = Path(file_path).suffix.lower()

        if extension == ".csv":
            self.df = pd.read_csv(file_path)
        elif extension == ".xlsx":
            self.df = pd.read_excel(file_path)
        else:
            raise ValueError(f"Unsupported file format: {extension}")

        configuration = {
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "en", "model_name": "en_core_web_lg"}]
        }

        provider = NlpEngineProvider(nlp_configuration=configuration)
        self.analyzer = AnalyzerEngine(nlp_engine=provider.create_engine())
        self.anonymizer = AnonymizerEngine()

    def clean(self) -> pd.DataFrame:
        self.df.columns = self.df.columns.str.strip().str.lower()
        self.df = self.df.replace(r"^\s*$", None, regex=True)
        self.df = self.df.dropna(how="all").drop_duplicates()
        self.df = self.df.reset_index(drop=True)

        return self.df

    def get_columns(self) -> list[str]:
        return self.df.columns.tolist()

    def get_responses(self) -> list[dict]:
        return self.df.astype(object).where(pd.notna(self.df), None).to_dict(orient="records")

    @staticmethod
    def normalize_nps(value) -> int | None:
        if pd.isna(value):
            return None

        match = re.fullmatch(r"(\d+)(?:\.0+|\s*/\s*10)?", str(value).strip())

        if not match:
            return None

        score = int(match.group(1))
        return score if 0 <= score <= 10 else None

    def redact_text(self, text) -> str:
        if pd.isna(text):
            return ""

        text = str(text)

        text = re.sub(r"\b\d{3}-\d{4}\b", "<PHONE_NUMBER>", text)
        text = re.sub(r"\baccount\s+\d+\b", "<ACCOUNT_NUMBER>", text, flags=re.IGNORECASE)

        entities = [
            "PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER",
            "LOCATION", "US_SSN", "CREDIT_CARD"
        ]

        results = self.analyzer.analyze(text=text, language="en", entities=entities)

        return self.anonymizer.anonymize(text=text, analyzer_results=results).text

    def redact_pii(self) -> list[dict]:
        responses = []

        for index, row in self.df.iterrows():
            response = {
                "response_id": f"SR{index + 1:03d}",
                "customer_segment": "business_affiliated" if pd.notna(row["company"]) else "individual",
                "nps_score": self.normalize_nps(row["nps_score"]),
                "biggest_water_worry": self.redact_text(row["q1_biggest_water_worry"]),
                "additional_feedback": self.redact_text(row["q2_anything_else"])
            }

            responses.append(response)

        return responses

    def extract_insights(self, llm: LLMService, responses: list[dict]) -> SurveyInsights:
        if not responses:
            raise ValueError("No survey responses available")

        prompt_template = PROMPT_PATH.read_text(encoding="utf-8")
        prompt = prompt_template.format(responses=json.dumps(responses))

        result = llm.generate_structured(prompt=prompt, schema=SurveyInsights)

        valid_ids = {response["response_id"] for response in responses}

        for insight in result.insights:
            if not insight.supporting_response_ids:
                raise ValueError(f"Missing evidence for insight: {insight.insight_id}")

            if not set(insight.supporting_response_ids).issubset(valid_ids):
                raise ValueError(f"Invalid evidence IDs for insight: {insight.insight_id}")

        return result