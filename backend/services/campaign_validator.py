import pandas as pd
from decimal import Decimal, InvalidOperation
from datetime import datetime, date

from backend.schemas.validation import ClaimMappingResult, ClaimValidation, ValidationResult
from backend.schemas.campaign import CampaignBrief
from backend.schemas.validation import ValidatedCampaign, CampaignValidationOutput

class CampaignValidator:

    @staticmethod
    def normalize_value(value, reference_value):
        if value is None or reference_value is None:
            raise ValueError("Missing value")

        if isinstance(reference_value, (pd.Timestamp, datetime, date)):
            return pd.to_datetime(value, errors="raise").date()

        if isinstance(reference_value, (int, float, Decimal)):
            cleaned = str(value).replace("$", "").replace(",", "").strip()
            return Decimal(cleaned)

        return str(value).strip().casefold()

    def validate(self, mapping: ClaimMappingResult, product: dict) -> ValidationResult:
        results = []

        for claim in mapping.claims:
            authoritative_value = None

            if claim.mapping_status == "unsupported":
                status = "unsupported"
            else:
                authoritative_value = product.get(claim.catalog_field)

                try:
                    campaign_value = self.normalize_value(claim.extracted_value, authoritative_value)
                    catalog_value = self.normalize_value(authoritative_value, authoritative_value)

                    status = "valid" if campaign_value == catalog_value else "corrected"

                except (ValueError, TypeError, InvalidOperation):
                    status = "needs_review"

            results.append(ClaimValidation(
                original_claim=claim.original_claim,
                catalog_field=claim.catalog_field,
                campaign_value=claim.extracted_value,
                authoritative_value=str(authoritative_value) if authoritative_value is not None else None,
                status=status
            ))

        return ValidationResult(product_sku=product["sku"], claims=results)

    
    def build_validated_campaign(
        self, campaign: CampaignBrief, product: dict, validation: ValidationResult
    ) -> CampaignValidationOutput:

        verified_facts = {}

        for claim in validation.claims:
            if claim.status in ("valid", "corrected"):
                field = claim.catalog_field
                value = product[field]

                if isinstance(value, (pd.Timestamp, datetime, date)):
                    value = value.strftime("%Y-%m-%d")

                verified_facts[field] = value

        validated_campaign = ValidatedCampaign(
            campaign_name=campaign.campaign_name,
            product_sku=product["sku"],
            product_name=product["product_name"],
            verified_product_facts=verified_facts,
            target_audience=campaign.target_audience,
            campaign_objectives=campaign.campaign_objectives,
            positioning=campaign.positioning,
            deliverables=campaign.deliverables,
            call_to_action=campaign.call_to_action,
            additional_requirements=campaign.additional_requirements
        )

        return CampaignValidationOutput(
            validated_campaign=validated_campaign, validation_report=validation
        )