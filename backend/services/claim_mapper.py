import json
from pathlib import Path

from backend.schemas.campaign import CampaignBrief
from backend.schemas.validation import ClaimMappingResult
from backend.services.llm_service import LLMService

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts/map_claims.txt"


class ClaimMapper:

    def __init__(self, llm: LLMService):
        self.llm = llm
        self.prompt_template = PROMPT_PATH.read_text(encoding="utf-8")

    def map_claims(self, campaign: CampaignBrief, product: dict) -> ClaimMappingResult:
        catalog_fields = list(product.keys())

        prompt = self.prompt_template.format(
            campaign=campaign.model_dump_json(),
            catalog_fields=json.dumps(catalog_fields)
        )

        result = self.llm.generate_structured(prompt=prompt, schema=ClaimMappingResult)

        for claim in result.claims:
            if claim.mapping_status == "mapped":
                if claim.catalog_field not in catalog_fields:
                    raise ValueError(f"Invalid catalog field: {claim.catalog_field}")

                for claim in result.claims:
                    if claim.mapping_status == "mapped":
                        if claim.catalog_field not in catalog_fields:
                            raise ValueError(f"Invalid catalog field: {claim.catalog_field}")

                    elif claim.catalog_field is not None:
                        raise ValueError("Unsupported claim cannot have a catalog field")

            elif claim.catalog_field is not None:
                raise ValueError("Unsupported claim cannot have a catalog field")

        return result