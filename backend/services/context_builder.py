from backend.schemas.context import CampaignContext
from backend.schemas.validation import ValidatedCampaign
from backend.schemas.brand import BrandGuidelines
from backend.schemas.survey import SurveyInsights


class ContextBuilder:

    def build(self, campaign: ValidatedCampaign, brand_guidelines: BrandGuidelines, insights: SurveyInsights) -> CampaignContext:
        return CampaignContext(
            campaign=campaign,
            brand_guidelines=brand_guidelines,
            customer_insights=insights
        )