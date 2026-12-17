
import json
import time
from pathlib import Path
from collections import Counter

from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    classification_report
)

from evaluation.dataset import TEST_LEADS
from agents.qualification_agent import qualify_lead
from app.schemas import NormalizedLead
from services.scoring_service import score_lead
from services.routing_service import route_lead


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = PROJECT_ROOT / "evaluation" / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

CATEGORIES = ["Hot", "Warm", "Cold"]


def evaluate_lead(test_case):
    """Run one synthetic lead through the actual AI workflow."""

    start_time = time.perf_counter()

    lead = NormalizedLead(
        source="website",
        source_event_id=f"evaluation-{test_case['id']}",
        message=test_case["message"]
    )

    try:
        qualification = qualify_lead(lead)

        scoring = score_lead(
            qualification=qualification,
            message=lead.message
        )

        routing = route_lead(
            qualification=qualification,
            scoring=scoring,
            message=lead.message
        )

        processing_time = time.perf_counter() - start_time

        return {
            "id": test_case["id"],
            "type": test_case["type"],
            "expected_category": test_case["expected_category"],
            "predicted_category": scoring.category,
            "expected_review": test_case["expected_review"],
            "predicted_review": scoring.requires_human_review,
            "score": scoring.score,
            "confidence": scoring.confidence,
            "route": routing.route,
            "qualification": qualification.model_dump(mode="json"),
            "scoring_reason": scoring.reason,
            "processing_time_seconds": round(processing_time, 3),
            "status": "success"
        }

    except Exception as error:
        processing_time = time.perf_counter() - start_time

        original_error = error.__cause__

        return {
            "id": test_case["id"],
            "type": test_case["type"],
            "expected_category": test_case["expected_category"],
            "predicted_category": None,
            "expected_review": test_case["expected_review"],
            "predicted_review": None,
            "processing_time_seconds": round(processing_time, 3),
            "status": "failed",
            "error": type(error).__name__,
            "underlying_error": (
                type(original_error).__name__
                if original_error else None
            )
        }


def generate_report(results):
    """Calculate evaluation metrics and generate reports."""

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

    expected = [
        item["expected_category"] for item in successful
    ]

    predicted = [
        item["predicted_category"] for item in successful
    ]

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

    review_correct = sum(
        item["expected_review"] == item["predicted_review"]
        for item in successful
    )

    review_accuracy = review_correct / len(successful)

    hot_total = sum(
        item["expected_category"] == "Hot"
        for item in successful
    )

    hot_correct = sum(
        item["expected_category"] == "Hot"
        and item["predicted_category"] == "Hot"
        for item in successful
    )

    hot_recall = hot_correct / hot_total if hot_total else 0

    average_latency = sum(
        item["processing_time_seconds"]
        for item in successful
    ) / len(successful)

    routing_results = Counter(
        item["route"] for item in successful
    )

    report = {
        "total_leads": len(results),
        "successful_leads": len(successful),
        "failed_leads": len(failed),
        "accuracy": round(accuracy, 4),
        "human_review_accuracy": round(review_accuracy, 4),
        "hot_lead_recall": round(hot_recall, 4),
        "average_latency_seconds": round(average_latency, 3),
        "routing_distribution": dict(routing_results),
        "confusion_matrix": matrix.tolist(),
        "confusion_matrix_labels": CATEGORIES,
        "classification_report": class_report,
        "failed_cases": failed,
        "results": results
    }

    json_path = RESULTS_DIR / "evaluation_results.json"

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    report_path = RESULTS_DIR / "evaluation_report.txt"

    with open(report_path, "w", encoding="utf-8") as file:
        file.write("LEAD AUTOMATION EVALUATION REPORT\n")
        file.write("=" * 45 + "\n\n")

        file.write(f"Total leads: {len(results)}\n")
        file.write(f"Successful: {len(successful)}\n")
        file.write(f"Failed: {len(failed)}\n")
        file.write(f"Accuracy: {accuracy:.2%}\n")
        file.write(f"Human review accuracy: {review_accuracy:.2%}\n")
        file.write(f"Hot lead recall: {hot_recall:.2%}\n")
        file.write(f"Average latency: {average_latency:.3f} seconds\n")

        file.write("\nROUTING DISTRIBUTION\n")
        for route, count in routing_results.items():
            file.write(f"{route}: {count}\n")

        file.write("\nCONFUSION MATRIX\n")
        file.write(f"Labels: {CATEGORIES}\n")
        file.write(str(matrix) + "\n\n")

        file.write("CLASSIFICATION REPORT\n")
        file.write(
            classification_report(
                expected,
                predicted,
                labels=CATEGORIES,
                zero_division=0
            )
        )

        file.write("\nFAILED CASES\n")
        if failed:
            for item in failed:
                file.write(
                    f"{item['id']} | "
                    f"Error: {item['error']} | "
                    f"Underlying: {item['underlying_error']}\n"
                )
        else:
            file.write("No failures.\n")

        file.write("\nINDIVIDUAL RESULTS\n")

        for item in results:
            file.write(
                f"\n{item['id']} | {item['type']} | "
                f"Expected: {item['expected_category']} | "
                f"Predicted: {item['predicted_category']} | "
                f"Status: {item['status']}\n"
            )

    print("\nEVALUATION COMPLETED")
    print("=" * 45)
    print("Total leads:", len(results))
    print("Successful:", len(successful))
    print("Failed:", len(failed))
    print(f"Accuracy: {accuracy:.2%}")
    print(f"Human review accuracy: {review_accuracy:.2%}")
    print(f"Hot lead recall: {hot_recall:.2%}")
    print(f"Average latency: {average_latency:.3f} seconds")

    print("\nClassification report:")
    print(
        classification_report(
            expected,
            predicted,
            labels=CATEGORIES,
            zero_division=0
        )
    )

    print("\nConfusion matrix:")
    print(matrix)

    if failed:
        print("\nFailed cases:")
        for item in failed:
            print(
                item["id"],
                "| Error:", item["error"],
                "| Underlying:", item["underlying_error"]
            )

    print("\nReports saved:")
    print(json_path)
    print(report_path)


def main():
    results = []

    print(f"Starting evaluation of {len(TEST_LEADS)} leads...")

    for index, test_case in enumerate(TEST_LEADS, start=1):
        print(
            f"\n[{index}/{len(TEST_LEADS)}] "
            f"Evaluating {test_case['id']} ({test_case['type']})"
        )

        result = evaluate_lead(test_case)
        results.append(result)

        print("Status:", result["status"])

        if result["status"] == "success":
            print(
                "Expected:",
                result["expected_category"],
                "| Predicted:",
                result["predicted_category"]
            )
        else:
            print(
                "Error:",
                result["error"],
                "| Underlying:",
                result["underlying_error"]
            )

    generate_report(results)


if __name__ == "__main__":
    main()
