import json
from pathlib import Path
from datetime import datetime
from time import perf_counter

from backend.schemas.campaign import CampaignBrief
from backend.services.llm_service import LLMService
from backend.services.product_catalog import ProductCatalog
from backend.services.claim_mapper import ClaimMapper
from backend.services.campaign_validator import CampaignValidator
from evals.graders.claim_grader import ClaimGrader


def main():
    llm = LLMService()
    catalog = ProductCatalog("evals/fixtures/product_data.xlsx")    
    mapper = ClaimMapper(llm)
    validator = CampaignValidator()
    grader = ClaimGrader()

    cases = json.loads(Path("evals/datasets/claim_validation.json").read_text())

    results = []

    for case in cases:
        start = perf_counter()

        result = {
            "id": case["id"],
            "category": case["category"],
            "input": case["claim"],
            "expected": case["expected"]
        }

        try:
            product = catalog.get_product_by_sku(case["sku"])

            campaign = CampaignBrief(
                campaign_name=f"Evaluation {case['id']}",
                product_name=product["product_name"],
                product_claims=[case["claim"]]
            )

            mapping = mapper.map_claims(campaign, product)
            validation = validator.validate(mapping, product)
            grade = grader.grade(case["expected"], validation)

            result.update({
                "actual": validation.model_dump(),
                "grade": grade,
                "status": "passed" if grade["passed"] else "failed"
            })

        except Exception as exc:
            result.update({
                "status": "error",
                "error": str(exc)
            })

        result["latency_seconds"] = round(perf_counter() - start, 2)
        results.append(result)

        print(f"{case['id']} | {case['category']} | {result['status']}")

    total = len(results)
    passed = sum(r["status"] == "passed" for r in results)
    failed = sum(r["status"] == "failed" for r in results)
    errors = sum(r["status"] == "error" for r in results)

    report = {
        "model": llm.model,
        "timestamp": datetime.now().isoformat(),
        "total_cases": total,
        "passed": passed,
        "failed": failed,
        "errors": errors,
        "accuracy": round(passed / total * 100, 2) if total else 0,
        "average_latency_seconds": round(
            sum(r["latency_seconds"] for r in results) / total, 2
        ) if total else 0,
        "results": results
    }

    output_dir = Path("evals/results")
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = output_dir / f"claim_eval_{timestamp}.json"
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("\nEvaluation Summary")
    print(f"Model: {llm.model}")
    print(f"Passed: {passed}/{total}")
    print(f"Failed: {failed}")
    print(f"Errors: {errors}")
    print(f"Accuracy: {report['accuracy']}%")
    print(f"Report saved to: {output_path}")


    if total == 0 or errors > 0 or passed != total:
        raise SystemExit(1)
if __name__ == "__main__":
    main()

