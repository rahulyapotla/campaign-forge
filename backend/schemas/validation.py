from typing import Literal
from pydantic import BaseModel
from backend.schemas.campaign import Deliverable


class MappedClaim(BaseModel):
    original_claim: str
    catalog_field: str | None
    extracted_value: str | None
    mapping_status: Literal["mapped", "unsupported"]


class ClaimMappingResult(BaseModel):
    claims: list[MappedClaim]

class ClaimValidation(BaseModel):
    original_claim: str
    catalog_field: str | None
    campaign_value: str | None
    authoritative_value: str | None
    status: Literal["valid", "corrected", "unsupported", "needs_review"]


class ValidationResult(BaseModel):
    product_sku: str
    claims: list[ClaimValidation]

class ValidatedCampaign(BaseModel):
    campaign_name: str
    product_sku: str
    product_name: str
    verified_product_facts: dict
    target_audience: list[str]
    campaign_objectives: list[str]
    positioning: str | None
    deliverables: list[Deliverable]
    call_to_action: str | None
    additional_requirements: list[str]


class CampaignValidationOutput(BaseModel):
    validated_campaign: ValidatedCampaign
    validation_report: ValidationResult