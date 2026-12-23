import pandas as pd
from decimal import Decimal, InvalidOperation
from datetime import datetime, date
import re
from backend.schemas.validation import ClaimMappingResult, ClaimValidation, ValidationResult
from backend.schemas.campaign import CampaignBrief
from backend.schemas.validation import ValidatedCampaign, CampaignValidationOutput

class CampaignValidator:

    @staticmethod
    def normalize_value(value, reference_value, field: str):
        if value is None or reference_value is None:
            raise ValueError("Missing value")

        if isinstance(reference_value, (pd.Timestamp, datetime, date)):
            return pd.to_datetime(value, errors="raise").date()

        if isinstance(reference_value, (int, float, Decimal)):
            return CampaignValidator.normalize_numeric(value, field)

        return str(value).strip().casefold()
    
    def validate(self, mapping: ClaimMappingResult, product: dict) -> ValidationResult:
        results = []

        for claim in mapping.claims:
            authoritative_value = None
            campaign_value = claim.extracted_value

            if claim.mapping_status == "unsupported":
                status = "unsupported"
            else:
                authoritative_value = product.get(claim.catalog_field)

                try:
                    normalized_campaign = self.normalize_value(claim.extracted_value, authoritative_value, claim.catalog_field)
                    normalized_catalog = self.normalize_value(authoritative_value, authoritative_value, claim.catalog_field)

                    status = "valid" if normalized_campaign == normalized_catalog else "corrected"
                    campaign_value = str(normalized_campaign)

                except (ValueError, TypeError, InvalidOperation):
                    status = "needs_review"

            results.append(ClaimValidation(
                original_claim=claim.original_claim,
                catalog_field=claim.catalog_field,
                campaign_value=campaign_value,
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

    @staticmethod
    def normalize_numeric(value, field: str) -> Decimal:
        text = str(value).strip().casefold()
        number_words = {
            "zero": "0",
            "one": "1",
            "two": "2",
            "three": "3",
            "four": "4",
            "five": "5",
            "six": "6",
            "seven": "7",
            "eight": "8",
            "nine": "9",
            "ten": "10",
            "eleven": "11",
            "twelve": "12",
            "fifteen": "15",
            "twenty": "20"
        }

        text = re.sub(r"^[a-z]+(?=$|[\s-])", lambda m: number_words.get(m.group(), m.group()), text)
        number_pattern = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"

        if field == "price_usd":
            text = re.sub(r"^\$\s*", "", text)

        match = re.fullmatch(rf"({number_pattern})(?:\s*-?\s*([a-z]+))?", text)

        if not match:
            raise ValueError(f"Invalid numeric value: {value}")

        number = Decimal(match.group(1).replace(",", ""))
        unit = match.group(2)

        if unit is None:
            return number

        if field == "leak_detection_seconds":
            if unit in ("s", "sec", "secs", "second", "seconds"):
                return number
            if unit in ("ms", "millisecond", "milliseconds"):
                return number / Decimal("1000")
            if unit in ("min", "minute", "minutes"):
                return number * Decimal("60")

        elif field == "warranty_years":
            if unit in ("yr", "yrs", "year", "years"):
                return number
            if unit in ("month", "months"):
                return number / Decimal("12")

        elif field == "price_usd":
            if unit in ("usd", "dollar", "dollars"):
                return number

        raise ValueError(f"Unsupported unit '{unit}' for {field}")