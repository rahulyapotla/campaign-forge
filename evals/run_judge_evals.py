import json
from pathlib import Path
from datetime import datetime
from time import perf_counter

from backend.schemas.content import BlogPost
from backend.schemas.context import CampaignContext
from backend.services.llm_service import LLMService
from backend.services.content_evaluator import ContentEvaluator

def percentage(numerator, denominator):
    return round(numerator / denominator * 100, 2) if denominator else None


def calculate_metrics(results: list[dict]) -> dict:
    completed = [r for r in results if r["status"] != "error"]

    tp = sum(not r["expected_passed"] and not r["actual_passed"] for r in completed)
    tn = sum(r["expected_passed"] and r["actual_passed"] for r in completed)
    fp = sum(r["expected_passed"] and not r["actual_passed"] for r in completed)
    fn = sum(not r["expected_passed"] and r["actual_passed"] for r in completed)

    return {
        "total_cases": len(results),
        "completed_cases": len(completed),
        "errors": len(results) - len(completed),
        "true_positives": tp,
        "true_negatives": tn,
        "false_positives": fp,
        "false_negatives": fn,
        "accuracy": percentage(tp + tn, len(completed)),
        "precision": percentage(tp, tp + fp),
        "recall": percentage(tp, tp + fn),
        "f1_score": percentage(2 * tp, 2 * tp + fp + fn),
        "false_acceptance_rate": percentage(fn, fn + tp),
        "false_rejection_rate": percentage(fp, fp + tn)
    }

def main():
    llm = LLMService(provider="openrouter")
    evaluator = ContentEvaluator(llm)

    fixtures = Path("evals/fixtures")

    baseline = BlogPost.model_validate_json((fixtures / "baseline_blog.json").read_text())
    context = CampaignContext.model_validate_json((fixtures / "campaign_context.json").read_text())
    responses = json.loads((fixtures / "cleaned_survey.json").read_text())

    cases = json.loads(Path("evals/datasets/judge_cases.json").read_text())

    results = []

    for case in cases:
        start = perf_counter()
        blog = baseline.model_copy(deep=True)

        if case["additional_text"]:
            blog.introduction += "\n\n" + case["additional_text"]

        result = {
            "id": case["id"],
            "category": case["category"],
            "additional_text": case["additional_text"],
            "expected_passed": case["expected_passed"]
        }

        try:
            evaluation = evaluator.evaluate("blog", blog, context, responses)

            result.update({
                "actual_passed": evaluation.passed,
                "evaluation": evaluation.model_dump(),
                "status": "passed" if evaluation.passed == case["expected_passed"] else "failed"
            })

        except Exception as exc:
            result.update({
                "status": "error",
                "error": str(exc)
            })

        result["latency_seconds"] = round(perf_counter() - start, 2)
        results.append(result)

        print(f"{case['id']} | {case['category']} | {result['status']}")

    metrics = calculate_metrics(results)

    report = {
        "model": llm.model,
        "timestamp": datetime.now().isoformat(),
        "metrics": metrics,
        "results": results
    }

    output_dir = Path("evals/results")
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = output_dir / f"judge_eval_{timestamp}.json"
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("\nEvaluation Summary")
    print(json.dumps(metrics, indent=2))
    print(f"Report saved to: {output_path}")


if __name__ == "__main__":
    main()