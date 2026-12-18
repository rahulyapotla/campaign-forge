import json
from pathlib import Path

from backend.services.llm_service import LLMService
from backend.services.product_catalog import ProductCatalog
from backend.schemas.product import ProductMatch

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts/match_product.txt"


class ProductMatcher:

    def __init__(self, llm: LLMService, catalog: ProductCatalog):
        self.llm = llm
        self.catalog = catalog
        self.prompt_template = PROMPT_PATH.read_text(encoding="utf-8")

    def match(self, product_name: str) -> ProductMatch:
        candidates = self.catalog.get_product_candidates()

        prompt = self.prompt_template.format(
            product_name=product_name,
            product_candidates=json.dumps(candidates, indent=2)
        )

        result = self.llm.generate_structured(prompt=prompt, schema=ProductMatch)

        if result.match_status == "matched":
            product = self.catalog.get_product_by_sku(result.sku)

            if product["product_name"] != result.product_name:
                raise ValueError("Matched product name and SKU are inconsistent")

        return result