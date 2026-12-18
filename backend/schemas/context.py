from pydantic import BaseModel

from backend.schemas.validation import ValidatedCampaign
from backend.schemas.brand import BrandGuidelines
from backend.schemas.survey import SurveyInsights


class CampaignContext(BaseModel):
    campaign: ValidatedCampaign
    brand_guidelines: BrandGuidelines
    customer_insights: SurveyInsights