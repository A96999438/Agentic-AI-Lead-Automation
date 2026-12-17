
from types import SimpleNamespace

import pytest

from agents import qualification_agent
from app.schemas import NormalizedLead, QualificationData


@pytest.fixture
def sample_lead():
    return NormalizedLead(
        source="website",
        source_event_id="QUAL_TEST_001",
        name="Amit Patil",
        email="amit@example.com",
        phone="9876543210",
        message="I need an AI chatbot for my company."
    )


@pytest.fixture
def valid_qualification():
    return QualificationData(
        customer_name="Amit Patil",
        company="ABC Industries",
        location="Pune",
        business_need="AI chatbot for customer support",
        budget_amount=200000,
        budget_currency="INR",
        timeline="30 days",
        decision_maker="yes",
        email="amit@example.com",
        phone="9876543210",
        missing_information=[],
        clarifying_questions=[],
        extraction_confidence=0.95
    )


def make_response(qualification):
    return SimpleNamespace(
        parsed=qualification,
        text=qualification.model_dump_json()
    )


def test_qualification_success_on_first_attempt(
    monkeypatch,
    sample_lead,
    valid_qualification
):
    calls = []

    def fake_generate_content(**kwargs):
        calls.append(kwargs)
        return make_response(valid_qualification)

    monkeypatch.setattr(
        qualification_agent.client.models,
        "generate_content",
        fake_generate_content
    )

    result = qualification_agent.qualify_lead(sample_lead)

    assert result.customer_name == "Amit Patil"
    assert len(calls) == 1


def test_qualification_retries_after_api_failure(
    monkeypatch,
    sample_lead,
    valid_qualification
):
    calls = []

    def fake_generate_content(**kwargs):
        calls.append(kwargs)

        if len(calls) == 1:
            raise TimeoutError("Simulated Gemini timeout")

        return make_response(valid_qualification)

    monkeypatch.setattr(
        qualification_agent.client.models,
        "generate_content",
        fake_generate_content
    )

    result = qualification_agent.qualify_lead(sample_lead)

    assert result.customer_name == "Amit Patil"
    assert len(calls) == 2


def test_qualification_retries_invalid_json(
    monkeypatch,
    sample_lead,
    valid_qualification
):
    calls = []

    def fake_generate_content(**kwargs):
        calls.append(kwargs)

        if len(calls) == 1:
            return SimpleNamespace(
                parsed=None,
                text="This is not valid JSON"
            )

        return make_response(valid_qualification)

    monkeypatch.setattr(
        qualification_agent.client.models,
        "generate_content",
        fake_generate_content
    )

    result = qualification_agent.qualify_lead(sample_lead)

    assert result.customer_name == "Amit Patil"
    assert len(calls) == 2


def test_qualification_fails_after_three_attempts(
    monkeypatch,
    sample_lead
):
    calls = []

    def fake_generate_content(**kwargs):
        calls.append(kwargs)
        raise TimeoutError("Simulated Gemini timeout")

    monkeypatch.setattr(
        qualification_agent.client.models,
        "generate_content",
        fake_generate_content
    )

    with pytest.raises(
        RuntimeError,
        match="Lead qualification failed after 3 attempts"
    ):
        qualification_agent.qualify_lead(sample_lead)

    assert len(calls) == 3
