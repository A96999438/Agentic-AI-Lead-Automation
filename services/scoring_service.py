
from app.schemas import QualificationData, LeadScoreResult


def score_business_need(qualification: QualificationData):
    """Score how clearly the customer's business need is understood."""

    need = qualification.business_need

    if not need:
        return 0, "Business need not provided"

    if len(need.strip()) >= 25:
        return 25, "Clear business need provided"

    return 15, "Business need provided but lacks detail"


def score_budget(qualification: QualificationData):
    """Score budget information without assuming Prewise pricing."""

    if (
        qualification.budget_amount is not None
        and qualification.budget_amount > 0
    ):
        return 20, "Specific budget amount provided"

    return 0, "Budget information missing or unclear"


def score_timeline(qualification: QualificationData):
    """Score the urgency of the customer's project."""

    timeline = (qualification.timeline or "").lower()

    if not timeline:
        return 0, "Project timeline not provided"

    urgent_signals = [
        "immediately",
        "urgent",
        "as soon as possible",
        "within 7 days",
        "within a week",
        "within 15 days",
        "15 days",
        "within 30 days",
        "within a month",
        "this month"
    ]

    medium_signals = [
        "within 2 months",
        "within 3 months",
        "next month",
        "next 30 days",
        "60 days",
        "90 days",
        "quarter"
    ]

    long_term_signals = [
        "6 months",
        "six months",
        "next year",
        "later",
        "not urgent"
    ]

    if any(signal in timeline for signal in urgent_signals):
        return 20, "Customer has an urgent or near-term timeline"

    if any(signal in timeline for signal in medium_signals):
        return 15, "Customer has a medium-term timeline"

    if any(signal in timeline for signal in long_term_signals):
        return 10, "Customer has a long-term timeline"

    return 5, "Timeline mentioned but urgency is unclear"


def score_decision_maker(qualification: QualificationData):
    """Score the customer's decision-making authority."""

    if qualification.decision_maker == "yes":
        return 15, "Customer is a decision-maker"

    if qualification.decision_maker == "no":
        return 3, "Customer is not the decision-maker"

    return 7, "Decision-making authority is unknown"


def score_contact_completeness(qualification: QualificationData):
    """Score the availability of basic contact information."""

    points = 0
    signals = []

    if qualification.customer_name:
        points += 5
        signals.append("Customer name available")

    if qualification.email:
        points += 8
        signals.append("Email address available")

    if qualification.phone:
        points += 7
        signals.append("Phone number available")

    if not signals:
        signals.append("Contact information is incomplete")

    return points, signals


def check_human_review(qualification: QualificationData, message: str):
    """Identify messages that should be handled by a human."""

    text = message.lower()

    sensitive_signals = [
        "complaint",
        "legal action",
        "lawyer",
        "lawsuit",
        "sue your company",
        "fraud",
        "abusive",
        "harassment",
        "report your company",
        "speak to a human",
        "talk to a human",
        "human agent",
        "human representative"
    ]

    matched_signals = [
        signal for signal in sensitive_signals
        if signal in text
    ]

    if matched_signals:
        return True, (
            "Sensitive message or explicit human assistance request: "
            + ", ".join(matched_signals)
        )

    if qualification.extraction_confidence < 0.6:
        return True, "AI qualification confidence is below 0.60"

    return False, None


def score_lead(
    qualification: QualificationData,
    message: str
) -> LeadScoreResult:

    # 1. Calculate individual scoring categories.
    need_points, need_signal = score_business_need(qualification)

    budget_points, budget_signal = score_budget(qualification)

    timeline_points, timeline_signal = score_timeline(qualification)

    decision_points, decision_signal = score_decision_maker(
        qualification
    )

    contact_points, contact_signals = score_contact_completeness(
        qualification
    )

    # 2. Calculate total score.
    total_score = (
        need_points
        + budget_points
        + timeline_points
        + decision_points
        + contact_points
    )

    # 3. Classify the lead.
    if total_score >= 70:
        category = "Hot"
    elif total_score >= 40:
        category = "Warm"
    else:
        category = "Cold"

    # 4. Check whether human review is required.
    requires_review, review_reason = check_human_review(
        qualification,
        message
    )

    # 5. Collect decision signals.
    signals = [
        need_signal,
        budget_signal,
        timeline_signal,
        decision_signal
    ] + contact_signals

    # 6. Explain the scoring decision.
    reason = (
        f"Lead scored {total_score}/100. "
        f"Business need: {need_points}/25; "
        f"Budget: {budget_points}/20; "
        f"Timeline: {timeline_points}/20; "
        f"Decision-maker: {decision_points}/15; "
        f"Contact completeness: {contact_points}/20."
    )

    return LeadScoreResult(
        score=total_score,
        category=category,
        reason=reason,
        confidence=qualification.extraction_confidence,
        signals=signals,
        requires_human_review=requires_review,
        review_reason=review_reason
    )
