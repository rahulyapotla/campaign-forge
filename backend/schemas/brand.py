from typing import Literal
from pydantic import BaseModel


class BrandRule(BaseModel):
    rule_id: str
    category: str
    instruction: str
    severity: Literal["mandatory", "recommended"]
    source_text: str


class BrandGuidelines(BaseModel):
    brand_name: str
    rules: list[BrandRule]