from collections import Counter
from decimal import Decimal, InvalidOperation

from backend.schemas.validation import ValidationResult


class ClaimGrader:

    @staticmethod
    def normalize_value(value):
        if value is None:
            return None

        value = str(value).strip()

        try:
            cleaned = value.replace("$", "").replace(",", "")
            return format(Decimal(cleaned).normalize(), "f")
        except InvalidOperation:
            return value.casefold()

    def get_claim_key(self, claim: dict) -> tuple:
        status = claim["status"]
        value = self.normalize_value(claim["campaign_value"])

        if status == "unsupported":
            value = None

        return claim["catalog_field"], value, status

    def grade(self, expected: list[dict], actual: ValidationResult) -> dict:
        expected_claims = Counter(self.get_claim_key(claim) for claim in expected)
        actual_claims = Counter(self.get_claim_key(claim.model_dump()) for claim in actual.claims)

        missing = expected_claims - actual_claims
        unexpected = actual_claims - expected_claims

        return {
            "passed": expected_claims == actual_claims,
            "expected_count": sum(expected_claims.values()),
            "actual_count": sum(actual_claims.values()),
            "matched_count": sum((expected_claims & actual_claims).values()),
            "missing_claims": list(missing.elements()),
            "unexpected_claims": list(unexpected.elements())
        }