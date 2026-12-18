import asyncio
import json
from pathlib import Path

from backend.services.llm_service import LLMService
from backend.services.brief_extractor import BriefExtractor
from backend.services.product_catalog import ProductCatalog
from backend.services.product_matcher import ProductMatcher
from backend.services.claim_mapper import ClaimMapper
from backend.services.campaign_validator import CampaignValidator
from backend.services.brand_guidelines import BrandGuidelinesService
from backend.services.survey_processor import SurveyProcessor
from backend.services.context_builder import ContextBuilder
from backend.services.content_generator import ContentGenerator

from backend.schemas.campaign import CampaignBrief
from backend.schemas.product import ProductMatch
from backend.schemas.validation import ClaimMappingResult
from backend.schemas.brand import BrandGuidelines
from backend.schemas.survey import SurveyInsights


async def main():
    llm = LLMService()

    input_dir = Path("data/inputs")
    output_dir = Path("data/outputs")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: Campaign brief extraction
    campaign_path = output_dir / "campaign_brief.json"

    if campaign_path.exists():
        campaign = CampaignBrief.model_validate_json(campaign_path.read_text())
    else:
        extractor = BriefExtractor(llm)
        campaign = extractor.extract(str(input_dir / "campaign_brief.docx"))
        campaign_path.write_text(campaign.model_dump_json(indent=2), encoding="utf-8")

    print("Step 1: Campaign brief extracted")

    # Step 2: Product matching
    catalog = ProductCatalog(str(input_dir / "product_data.xlsx"))
    matcher = ProductMatcher(llm, catalog)
    match_path = output_dir / "product_match.json"

    if match_path.exists():
        match = ProductMatch.model_validate_json(match_path.read_text())
    else:
        match = matcher.match(campaign.product_name)

        if match.match_status == "matched":
            match_path.write_text(match.model_dump_json(indent=2), encoding="utf-8")

    if match.match_status != "matched":
        print("Product matching requires manual review")
        return

    product = catalog.get_product_by_sku(match.sku)

    if product["product_name"] != match.product_name:
        raise ValueError("Matched product name and SKU are inconsistent")

    print("Step 2: Product matched")

    # Step 3: Campaign claim mapping
    mapping_path = output_dir / "claim_mapping.json"

    if mapping_path.exists():
        mapping = ClaimMappingResult.model_validate_json(mapping_path.read_text())
    else:
        claim_mapper = ClaimMapper(llm)
        mapping = claim_mapper.map_claims(campaign, product)
        mapping_path.write_text(mapping.model_dump_json(indent=2), encoding="utf-8")

    print("Step 3: Campaign claims mapped")

    # Step 4: Campaign accuracy validation
    validator = CampaignValidator()
    validation = validator.validate(mapping, product)

    output_path = output_dir / "validation_result.json"
    output_path.write_text(validation.model_dump_json(indent=2), encoding="utf-8")

    print("Step 4: Campaign accuracy validated")

    # Step 5: Build validated campaign
    result = validator.build_validated_campaign(campaign, product, validation)

    output_path = output_dir / "validated_campaign.json"
    output_path.write_text(result.model_dump_json(indent=2), encoding="utf-8")

    print("Step 5: Validated campaign created")

    # Step 6: Brand guidelines extraction
    brand_path = output_dir / "brand_guidelines.json"

    if brand_path.exists():
        brand_guidelines = BrandGuidelines.model_validate_json(brand_path.read_text())
    else:
        brand_service = BrandGuidelinesService(llm)
        brand_guidelines = brand_service.extract(str(input_dir / "brand_guidelines.docx"))
        brand_path.write_text(brand_guidelines.model_dump_json(indent=2), encoding="utf-8")

    print("Step 6: Brand guidelines extracted")

    # Step 7: Customer survey cleaning and PII redaction
    survey_path = output_dir / "cleaned_survey.json"
    insights_path = output_dir / "survey_insights.json"

    if not survey_path.exists():
        processor = SurveyProcessor(str(input_dir / "customer_survey.csv"))
        processor.clean()
        responses = processor.redact_pii()

        survey_path.write_text(json.dumps(responses, indent=2), encoding="utf-8")
        print("Review cleaned_survey.json for remaining PII before rerunning.")
        return

    responses = json.loads(survey_path.read_text())

    print("Step 7: Redacted survey loaded")

    # Step 8: Customer insight extraction
    if insights_path.exists():
        insights = SurveyInsights.model_validate_json(insights_path.read_text())
    else:
        confirmation = input("Has cleaned_survey.json been reviewed for PII? (y/n): ")

        if confirmation.strip().lower() != "y":
            return

        processor = SurveyProcessor(str(input_dir / "customer_survey.csv"))
        insights = processor.extract_insights(llm, responses)
        insights_path.write_text(insights.model_dump_json(indent=2), encoding="utf-8")

    print("Step 8: Customer insights extracted")

    # Step 9: Build enriched campaign context
    builder = ContextBuilder()
    context = builder.build(result.validated_campaign, brand_guidelines, insights)

    output_path = output_dir / "campaign_context.json"
    output_path.write_text(context.model_dump_json(indent=2), encoding="utf-8")

    print("Step 9: Enriched campaign context created")

    # Step 10: Parallel content generation
    generator = ContentGenerator(llm)
    results = await generator.generate_all(context, output_dir)

    failed_deliverables = []

    for name, result in results.items():
        if isinstance(result, Exception):
            print(f"{name}: FAILED - {result}")
            failed_deliverables.append(name)
        else:
            print(f"{name}: SUCCESS")

    if failed_deliverables:
        print(f"Content generation incomplete: {', '.join(failed_deliverables)}")
        return

    print("Step 10: All content drafts generated successfully")


if __name__ == "__main__":
    asyncio.run(main())