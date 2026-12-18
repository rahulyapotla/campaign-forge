from pydantic import BaseModel, Field


class BlogSection(BaseModel):
    heading: str
    body: str


class BlogPost(BaseModel):
    title: str
    introduction: str
    sections: list[BlogSection]
    conclusion: str
    call_to_action: str
    ignored_campaign_instructions: list[str]
    customer_insight_ids: list[str]

class LinkedInPost(BaseModel):
    hook: str
    body: str
    call_to_action: str
    hashtags: list[str]
    ignored_campaign_instructions: list[str]
    customer_insight_ids: list[str]


class Slide(BaseModel):
    slide_number: int
    title: str
    bullet_points: list[str]
    speaker_notes: str


class RetailerPresentation(BaseModel):
    title: str
    slides: list[Slide] = Field(min_length=5, max_length=5)
    ignored_campaign_instructions: list[str]
    customer_insight_ids: list[str]