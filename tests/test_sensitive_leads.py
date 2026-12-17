
from app.schemas import QualificationData
from services.scoring_service import score_lead


def make_qualification(confidence=0.95):
    return QualificationData(
        customer_name="Amit Patil",
        company="ABC Industries",
        location="Pune",
        business_need="AI automation for business processes",
        budget_amount=200000,
        budget_currency="INR",
        timeline="30 days",
        decision_maker="yes",
        email="amit@example.com",
        phone="9876543210",
        missing_information=[],
        clarifying_questions=[],
        extraction_confidence=confidence
    )


def test_normal_business_enquiry_does_not_require_review():
    result = score_lead(
        make_qualification(),
        "We need an AI chatbot for our business."
    )

    assert result.requires_human_review is False


def test_customer_complaint_requires_review():
    result = score_lead(
        make_qualification(),
        "I want to file a formal complaint about your service."
    )

    assert result.requires_human_review is True
    assert "complaint" in result.review_reason


def test_legal_threat_requires_review():
    result = score_lead(
        make_qualification(),
        "I will take legal action against your company."
    )

    assert result.requires_human_review is True
    assert "legal threat" in result.review_reason


def test_fraud_allegation_requires_review():
    result = score_lead(
        make_qualification(),
        "Your company has committed fraud."
    )

    assert result.requires_human_review is True


def test_human_request_requires_review():
    result = score_lead(
        make_qualification(),
        "I want to speak with a real person."
    )

    assert result.requires_human_review is True
    assert "human assistance request" in result.review_reason


def test_low_confidence_requires_review():
    result = score_lead(
        make_qualification(confidence=0.45),
        "I am interested in your AI services."
    )

    assert result.requires_human_review is True
    assert "below 0.60" in result.review_reason


def test_multiple_sensitive_signals_require_review():
    result = score_lead(
        make_qualification(),
        "I am filing a complaint and will take legal action."
    )

    assert result.requires_human_review is True
    assert "complaint" in result.review_reason
    assert "legal threat" in result.review_reason
