from pydantic import BaseModel, Field


class Deliverable(BaseModel):
    content_type: str
    quantity: int
    audience: str | None = None
    slide_count: int | None = None


class CampaignBrief(BaseModel):
    campaign_name: str
    product_name: str
    product_description: str | None = None
    launch_date: str | None = None
    price: str | None = None
    target_audience: list[str] = Field(default_factory=list)
    campaign_objectives: list[str] = Field(default_factory=list)
    product_claims: list[str] = Field(default_factory=list)
    positioning: str | None = None
    deliverables: list[Deliverable] = Field(default_factory=list)
    call_to_action: str | None = None
    additional_requirements: list[str] = Field(default_factory=list)