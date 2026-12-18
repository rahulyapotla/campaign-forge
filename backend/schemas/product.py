from typing import Literal
from pydantic import BaseModel


class ProductMatch(BaseModel):
    sku: str | None
    product_name: str | None
    match_status: Literal["matched", "ambiguous", "not_found"]
    reasoning: str