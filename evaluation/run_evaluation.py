
import json
import re
import time
from pathlib import Path
from collections import Counter

from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    classification_report
)

from evaluation.dataset import TEST_LEADS, EXPECTED_FIELDS
from evaluation.expected_routes import EXPECTED_ROUTES
from evaluation.crm_evaluation import run_crm_duplicate_evaluation

from agents.qualification_agent import qualify_lead_with_metadata
from app.schemas import NormalizedLead
from services.scoring_service import score_lead
from services.routing_service import route_lead


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = PROJECT_ROOT / "evaluation" / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

CATEGORIES = ["Hot", "Warm", "Cold"]

# Six representative cases, chosen to cover different lead conditions.
PROMPT_COMPARISON_IDS = [
    "H01", "W02", "C02", "A04", "S02", "S01"
]


def normalize_value(field, value):
    if value is None:
        return None

    if field == "budget_amount":
        try:
            return float(value)
        except (ValueError, TypeError):
            return str(value).strip().lower()

    value = str(value).strip().lower()
    value = re.sub(r"[^\w\s]", "", value)
    value = re.sub(r"\s+", " ", value)

    if field == "budget_currency":
        return value.upper()

    if field == "timeline":
        value = re.sub(r"^(within|in|the)\s+", "", value)
        value = value.replace("urgently", "urgent")
        return value

    if field == "decision_maker":
        if value in ["yes", "true"]:
            return "yes"
        if value in ["no", "false"]:
            return "no"

    return value


def evaluate_extraction(expected_fields, qualification):
    extracted = qualification.model_dump()
    results = {}

    for field, expected_value in expected_fields.items():
        actual_value = extracted.get(field)

        results[field] = {
            "expected": expected_value,
            "extracted": actual_value,
            "correct": (
                normalize_value(field, expected_value)
                == normalize_value(field, actual_value)
            )
        }

    return results


def evaluate_lead(test_case, prompt_variant="v1"):
    start_time = time.perf_counter()

    lead = NormalizedLead(
        source="website",
        source_event_id=(
            f"evaluation-{prompt_variant}-{test_case['id']}"
        ),
        message=test_case["message"]
    )

    try:
        qualification, usage = qualify_lead_with_metadata(
            lead,
            prompt_variant=prompt_variant
        )

        scoring = score_lead(
            qualification=qualification,
            message=lead.message
        )

        routing = route_lead(
            qualification=qualification,
            scoring=scoring,
            message=lead.message
        )

        extraction = evaluate_extraction(
            EXPECTED_FIELDS.get(test_case["id"], {}),
            qualification
        )

        elapsed = time.perf_counter() - start_time

        expected_route = EXPECTED_ROUTES.get(test_case["id"])

        return {
            "id": test_case["id"],
            "type": test_case["type"],
            "prompt_variant": prompt_variant,
            "expected_category": test_case["expected_category"],
            "predicted_category": scoring.category,
            "classification_correct": (
                scoring.category == test_case["expected_category"]
            ),
            "expected_review": test_case["expected_review"],
            "predicted_review": scoring.requires_human_review,
            "review_correct": (
                scoring.requires_human_review
                == test_case["expected_review"]
            ),
            "expected_route": expected_route,
            "predicted_route": routing.route,
            "route_correct": (
                routing.route == expected_route
                if expected_route else None
            ),
            "score": scoring.score,
            "confidence": scoring.confidence,
            "qualification": qualification.model_dump(mode="json"),
            "field_extraction": extraction,
            "scoring_reason": scoring.reason,
            "usage": usage,
            "processing_time_seconds": round(elapsed, 3),
            "status": "success"
        }

    except Exception as error:
        elapsed = time.perf_counter() - start_time

        return {
            "id": test_case["id"],
            "type": test_case["type"],
            "prompt_variant": prompt_variant,
            "expected_category": test_case["expected_category"],
            "predicted_category": None,
            "expected_review": test_case["expected_review"],
            "predicted_review": None,
            "expected_route": EXPECTED_ROUTES.get(test_case["id"]),
            "predicted_route": None,
            "route_correct": False,
            "field_extraction": {},
            "processing_time_seconds": round(elapsed, 3),
            "status": "failed",
            "error": type(error).__name__,
            "underlying_error": (
                type(error.__cause__).__name__
                if error.__cause__ else None
            )
        }


def calculate_extraction_metrics(results):
    totals = Counter()
    correct = Counter()

    for item in results:
        if item["status"] != "success":
            continue

        for field, result in item.get("field_extraction", {}).items():
            totals[field] += 1

            if result["correct"]:
                correct[field] += 1

    total_checks = sum(totals.values())
    correct_checks = sum(correct.values())

    field_wise = {}

    for field, total in totals.items():
        field_wise[field] = {
            "total_checks": total,
            "correct": correct[field],
            "accuracy": round(correct[field] / total, 4)
        }

    return {
        "total_field_checks": total_checks,
        "correct_field_extractions": correct_checks,
        "overall_extraction_accuracy": (
            round(correct_checks / total_checks, 4)
            if total_checks else 0
        ),
        "field_wise_accuracy": field_wise
    }


def calculate_main_metrics(results):
    successful = [
        item for item in results
        if item["status"] == "success"
    ]

    failed = [
        item for item in results
        if item["status"] == "failed"
    ]

    if not successful:
        raise RuntimeError("No leads were evaluated successfully.")

    expected = [item["expected_category"] for item in successful]
    predicted = [item["predicted_category"] for item in successful]

    accuracy = accuracy_score(expected, predicted)

    matrix = confusion_matrix(
        expected,
        predicted,
        labels=CATEGORIES
    )

    class_report = classification_report(
        expected,
        predicted,
        labels=CATEGORIES,
        output_dict=True,
        zero_division=0
    )

    review_accuracy = sum(
        item["review_correct"] for item in successful
    ) / len(successful)

    route_evaluable = [
        item for item in successful
        if item["expected_route"] is not None
    ]

    route_accuracy = (
        sum(item["route_correct"] for item in route_evaluable)
        / len(route_evaluable)
        if route_evaluable else 0
    )

    hot_cases = [
        item for item in successful
        if item["expected_category"] == "Hot"
    ]

    hot_recall = (
        sum(
            item["predicted_category"] == "Hot"
            for item in hot_cases
        ) / len(hot_cases)
        if hot_cases else 0
    )

    average_latency = sum(
        item["processing_time_seconds"] for item in successful
    ) / len(successful)

    token_values = [
        item["usage"].get("total_tokens")
        for item in successful
        if item.get("usage")
        and item["usage"].get("total_tokens") is not None
    ]

    prompt_tokens = [
        item["usage"].get("prompt_tokens")
        for item in successful
        if item.get("usage")
        and item["usage"].get("prompt_tokens") is not None
    ]

    response_tokens = [
        item["usage"].get("response_tokens")
        for item in successful
        if item.get("usage")
        and item["usage"].get("response_tokens") is not None
    ]

    return {
        "total_leads": len(results),
        "successful_leads": len(successful),
        "failed_leads": len(failed),
        "classification_accuracy": round(accuracy, 4),
        "human_review_accuracy": round(review_accuracy, 4),
        "hot_lead_recall": round(hot_recall, 4),
        "routing_accuracy": round(route_accuracy, 4),
        "routing_distribution": dict(
            Counter(item["predicted_route"] for item in successful)
        ),
        "confusion_matrix": matrix.tolist(),
        "confusion_matrix_labels": CATEGORIES,
        "classification_report": class_report,
        "average_latency_seconds": round(average_latency, 3),
        "token_usage": {
            "leads_with_usage_metadata": len(token_values),
            "total_tokens": sum(token_values) if token_values else None,
            "prompt_tokens": sum(prompt_tokens) if prompt_tokens else None,
            "response_tokens": (
                sum(response_tokens) if response_tokens else None
            ),
            "cost": None,
            "cost_note": (
                "Not calculated. Token usage is reported when returned "
                "by the SDK; pricing depends on the applicable model rates."
            )
        },
        "extraction_metrics": calculate_extraction_metrics(results),
        "failed_cases": failed
    }


def compare_prompts(v1_results, v2_results):
    def summary(results):
        successful = [
            item for item in results
            if item["status"] == "success"
        ]

        if not successful:
            return {
                "successful": 0,
                "classification_accuracy": 0,
                "routing_accuracy": 0
            }

        return {
            "successful": len(successful),
            "classification_accuracy": round(
                sum(item["classification_correct"] for item in successful)
                / len(successful),
                4
            ),
            "routing_accuracy": round(
                sum(
                    bool(item["route_correct"])
                    for item in successful
                ) / len(successful),
                4
            )
        }

    return {
        "comparison_cases": PROMPT_COMPARISON_IDS,
        "prompt_v1": summary(v1_results),
        "prompt_v2": summary(v2_results),
        "v1_results": v1_results,
        "v2_results": v2_results
    }


def write_text_report(report, prompt_comparison, crm_result):
    path = RESULTS_DIR / "consolidated_evaluation_report.txt"

    metrics = report

    with open(path, "w", encoding="utf-8") as file:
        file.write("AGENTIC AI LEAD AUTOMATION - EVALUATION\n")
        file.write("=" * 55 + "\n\n")

        file.write("MAIN EVALUATION - PROMPT V1\n")
        file.write(f"Total leads: {metrics['total_leads']}\n")
        file.write(f"Successful: {metrics['successful_leads']}\n")
        file.write(f"Failed: {metrics['failed_leads']}\n")
        file.write(
            f"Classification accuracy: "
            f"{metrics['classification_accuracy']:.2%}\n"
        )
        file.write(
            f"Human review accuracy: "
            f"{metrics['human_review_accuracy']:.2%}\n"
        )
        file.write(
            f"Hot recall: {metrics['hot_lead_recall']:.2%}\n"
        )
        file.write(
            f"Routing accuracy: {metrics['routing_accuracy']:.2%}\n"
        )
        file.write(
            f"Average latency: "
            f"{metrics['average_latency_seconds']:.3f} seconds\n"
        )

        file.write("\nTOKEN USAGE\n")
        file.write(
            json.dumps(metrics["token_usage"], indent=2) + "\n"
        )

        file.write("\nFIELD EXTRACTION\n")
        extraction = metrics["extraction_metrics"]
        file.write(
            f"Overall accuracy: "
            f"{extraction['overall_extraction_accuracy']:.2%}\n"
        )

        for field, data in extraction["field_wise_accuracy"].items():
            file.write(
                f"{field}: {data['accuracy']:.2%} "
                f"({data['correct']}/{data['total_checks']})\n"
            )

        file.write("\nROUTING DISTRIBUTION\n")
        for route, count in metrics["routing_distribution"].items():
            file.write(f"{route}: {count}\n")

        file.write("\nCLASSIFICATION REPORT\n")
        file.write(
            classification_report_from_dict(
                metrics["classification_report"]
            )
        )

        file.write("\nPROMPT COMPARISON\n")
        file.write(json.dumps(prompt_comparison, indent=2) + "\n")

        file.write("\nCRM DUPLICATE EVALUATION\n")
        file.write(json.dumps(crm_result, indent=2) + "\n")

        file.write("\nFAILED CASES\n")
        if metrics["failed_cases"]:
            for item in metrics["failed_cases"]:
                file.write(
                    f"{item['id']}: {item.get('error')}\n"
                )
        else:
            file.write("No failures.\n")

    return path


def classification_report_from_dict(data):
    lines = []

    for label in CATEGORIES:
        row = data.get(label, {})
        lines.append(
            f"{label}: precision={row.get('precision', 0):.2f}, "
            f"recall={row.get('recall', 0):.2f}, "
            f"f1={row.get('f1-score', 0):.2f}, "
            f"support={row.get('support', 0)}"
        )

    return "\n".join(lines) + "\n"


def main():
    print("Starting consolidated lead evaluation.")
    print(f"Main evaluation: {len(TEST_LEADS)} leads")
    print(f"Prompt comparison: {len(PROMPT_COMPARISON_IDS)} leads")
    print("CRM duplicate checks: no Gemini calls")

    # Main 30-case evaluation using prompt v1.
    v1_results = []

    for index, test_case in enumerate(TEST_LEADS, start=1):
        print(
            f"\n[V1 {index}/{len(TEST_LEADS)}] "
            f"{test_case['id']}"
        )

        result = evaluate_lead(test_case, "v1")
        v1_results.append(result)
        print("Status:", result["status"])
        time.sleep(5)

    # Six-case comparison using prompt v2.
    cases_by_id = {
        item["id"]: item for item in TEST_LEADS
    }

    v2_results = []

    for index, case_id in enumerate(PROMPT_COMPARISON_IDS, start=1):
        print(
            f"\n[V2 {index}/{len(PROMPT_COMPARISON_IDS)}] "
            f"{case_id}"
        )

        result = evaluate_lead(cases_by_id[case_id], "v2")
        v2_results.append(result)
        print("Status:", result["status"])

        time.sleep(5)

    # Deterministic CRM checks.
    print("\nRunning isolated CRM duplicate checks...")
    crm_result = run_crm_duplicate_evaluation()

    # Metrics and prompt comparison.
    report = calculate_main_metrics(v1_results)
    prompt_comparison = compare_prompts(
        [
            item for item in v1_results
            if item["id"] in PROMPT_COMPARISON_IDS
        ],
        v2_results
    )

    final_report = {
        **report,
        "prompt_comparison": prompt_comparison,
        "crm_duplicate_evaluation": crm_result,
        "evaluation_notes": {
            "main_prompt": "v1",
            "comparison_prompt": "v2",
            "prompt_comparison_cases": PROMPT_COMPARISON_IDS,
            "gemini_evaluations_expected": (
                len(TEST_LEADS) + len(PROMPT_COMPARISON_IDS)
            ),
            "duplicate_tests_use_gemini": False
        },
        "results": v1_results
    }

    json_path = RESULTS_DIR / "consolidated_evaluation_results.json"

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(final_report, file, indent=4)

    text_path = write_text_report(
        report,
        prompt_comparison,
        crm_result
    )

    print("\nEVALUATION COMPLETED")
    print("=" * 45)
    print("Classification accuracy:", f"{report['classification_accuracy']:.2%}")
    print("Human review accuracy:", f"{report['human_review_accuracy']:.2%}")
    print("Hot recall:", f"{report['hot_lead_recall']:.2%}")
    print("Routing accuracy:", f"{report['routing_accuracy']:.2%}")
    print(
        "Extraction accuracy:",
        f"{report['extraction_metrics']['overall_extraction_accuracy']:.2%}"
    )
    print(
        "CRM duplicate checks:",
        f"{crm_result['passed']}/{crm_result['total']}"
    )
    print("Average latency:", report["average_latency_seconds"])
    print("\nReports saved:")
    print(json_path)
    print(text_path)


if __name__ == "__main__":
    main()
