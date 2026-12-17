
from evaluation.dataset import TEST_LEADS, EXPECTED_FIELDS
from evaluation.expected_routes import EXPECTED_ROUTES
from evaluation.crm_evaluation import run_crm_duplicate_evaluation


def test_every_dataset_case_has_expected_route():
    case_ids = {case["id"] for case in TEST_LEADS}

    assert case_ids == set(EXPECTED_ROUTES)


def test_human_review_routes_match_expected_review_labels():
    for case in TEST_LEADS:
        if case["expected_review"]:
            assert EXPECTED_ROUTES[case["id"]] == "human_review"


def test_expected_fields_only_reference_existing_cases():
    case_ids = {case["id"] for case in TEST_LEADS}

    assert set(EXPECTED_FIELDS).issubset(case_ids)


def test_crm_duplicate_evaluation_passes():
    result = run_crm_duplicate_evaluation()

    assert result["passed"] == result["total"]
    assert result["accuracy"] == 1.0
    assert result["crm_lead_count"] == 1
    assert result["inbound_event_count"] == 3


def test_duplicate_evaluation_checks_all_expected_behaviours():
    result = run_crm_duplicate_evaluation()

    assert all(result["checks"].values())
