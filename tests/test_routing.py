
from app.schemas import QualificationData, LeadScoreResult
from services.routing_service import route_lead


def make_qualification():
    return QualificationData(
        customer_name="Rahul Sharma",
        business_need="AI automation for manufacturing",
        extraction_confidence=0.95
    )


def make_scoring(category, score, requires_review=False):
    return LeadScoreResult(
        score=score,
        category=category,
        reason="Test scoring result",
        confidence=0.95,
        signals=["Test signal"],
        requires_human_review=requires_review,
        review_reason=(
            "Sensitive message requires human review"
            if requires_review else None
        )
    )


def test_hot_lead_routing():

    result = route_lead(
        make_qualification(),
        make_scoring("Hot", 90),
        "I need AI automation."
    )

    assert result.route == "consultation_booking"
    assert result.status == "Contacting"
    assert result.message_draft is not None
    assert result.suppress_automated_contact is False


def test_warm_lead_routing():

    result = route_lead(
        make_qualification(),
        make_scoring("Warm", 55),
        "I am interested in AI automation."
    )

    assert result.route == "personalized_follow_up"
    assert result.status == "Follow-up"
    assert result.message_draft is not None


def test_cold_lead_routing():

    result = route_lead(
        make_qualification(),
        make_scoring("Cold", 20),
        "Just exploring options."
    )

    assert result.route == "nurture"
    assert result.status == "Nurture"


def test_human_review_priority():

    result = route_lead(
        make_qualification(),
        make_scoring("Hot", 95, True),
        "I have a complaint and need a human."
    )

    assert result.route == "human_review"
    assert result.status == "Human Review"
    assert result.suppress_automated_contact is True


def test_opt_out_routing():

    result = route_lead(
        make_qualification(),
        make_scoring("Warm", 55),
        "Please stop contacting me."
    )

    assert result.route == "opt_out"
    assert result.status == "Opted Out"
    assert result.suppress_automated_contact is True
