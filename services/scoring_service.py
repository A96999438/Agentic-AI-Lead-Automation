
import re

from app.schemas import QualificationData, LeadScoreResult


def score_business_need(qualification: QualificationData, message: str):
    """Score genuine business intent and clarity of the use case."""

    need = (qualification.business_need or "").strip().lower()
    text = (message or "").strip().lower()

    if not need:
        return 0, "Business need not provided"

    non_business_signals = [
        "personal knowledge",
        "personal research",
        "just curious",
        "general curiosity",
        "no business requirement",
        "no current project",
        "only researching",
        "just exploring"
    ]

    if any(signal in text for signal in non_business_signals):
        return 0, "No current business requirement identified"

    vague_signals = [
        "some software",
        "technology",
        "your services",
        "interested in your services",
        "help our company"
    ]

    if any(signal in need for signal in vague_signals):
        return 10, "Business interest expressed but requirements are vague"

    if len(need) >= 25:
        return 25, "Clear business need provided"

    return 20, "Business use case identified but needs more detail"


def score_budget(qualification: QualificationData):
    """Score only explicitly provided budget information."""

    if (
        qualification.budget_amount is not None
        and qualification.budget_amount > 0
    ):
        return 20, "Specific budget amount provided"

    return 0, "Budget information missing or unclear"


def score_timeline(qualification: QualificationData):
    """Score the urgency of the customer's project timeline."""

    timeline = (qualification.timeline or "").lower().strip()

    if not timeline or timeline in {"none", "null", "unknown"}:
        return 0, "Project timeline not provided"

    unclear_signals = [
        "no current project",
        "not decided",
        "undecided",
        "not sure",
        "no timeline",
        "haven't decided",
        "have not decided"
    ]

    if any(signal in timeline for signal in unclear_signals):
        return 0, "No confirmed project timeline"

    urgent_signals = [
        "immediately",
        "urgent",
        "as soon as possible",
        "within 7 days",
        "within a week",
        "within 15 days",
        "15 days",
        "within 30 days",
        "30 days",
        "within a month",
        "this month"
    ]

    medium_signals = [
        "within 2 months",
        "within two months",
        "next 2 months",
        "next two months",
        "in 2 months",
        "in two months",
        "within the next 2 months",
        "within the next two months",
        "within 3 months",
        "within three months",
        "next 3 months",
        "next three months",
        "in 3 months",
        "in three months",
        "within the next 3 months",
        "within the next three months",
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
        "not urgent",
        "some time",
        "sometime"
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
    """Score availability of basic contact information."""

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


def check_human_review(
    qualification: QualificationData,
    message: str
):
    """Identify sensitive messages and explicit human assistance requests."""

    text = message.lower().strip()

    sensitive_patterns = {
        "complaint": [
            r"\bcomplaint\b",
            r"\bfile a complaint\b",
            r"\bformal complaint\b",
            r"\bi want to complain\b",
            r"\bregister a complaint\b"
        ],
        "legal threat": [
            r"\blegal action\b",
            r"\btake legal action\b",
            r"\bsue\b",
            r"\blawsuit\b",
            r"\blawyer\b",
            r"\battorney\b",
            r"\blegal notice\b",
            r"\bgo to court\b"
        ],
        "fraud allegation": [
            r"\bfraud\b",
            r"\bscam\b",
            r"\bcheated me\b",
            r"\bcheating\b"
        ],
        "harassment or abuse": [
            r"\bharassment\b",
            r"\bharass\b",
            r"\babusive\b",
            r"\babuse\b",
            r"\bthreatening me\b"
        ],
        "human assistance request": [
            r"\bspeak to a human\b",
            r"\btalk to a human\b",
            r"\bspeak with a human\b",
            r"\btalk with a human\b",
            r"\bspeak to a person\b",
            r"\btalk to a person\b",
            r"\breal person\b",
            r"\bhuman agent\b",
            r"\bhuman representative\b",
            r"\bspeak to someone\b",
            r"\btalk to someone\b",
            r"\bconnect me to a person\b"
        ]
    }

    matched_categories = []

    for category, patterns in sensitive_patterns.items():
        if any(re.search(pattern, text) for pattern in patterns):
            matched_categories.append(category)

    if matched_categories:
        return True, (
            "Sensitive message or explicit human assistance request: "
            + ", ".join(matched_categories)
        )

    if qualification.extraction_confidence < 0.6:
        return True, "AI qualification confidence is below 0.60"

    return False, None


def score_lead(
    qualification: QualificationData,
    message: str
) -> LeadScoreResult:

    need_points, need_signal = score_business_need(
        qualification, message
    )

    budget_points, budget_signal = score_budget(qualification)

    timeline_points, timeline_signal = score_timeline(qualification)

    decision_points, decision_signal = score_decision_maker(
        qualification
    )

    contact_points, contact_signals = score_contact_completeness(
        qualification
    )

    total_score = (
        need_points
        + budget_points
        + timeline_points
        + decision_points
        + contact_points
    )

    if total_score >= 70:
        category = "Hot"
    elif total_score >= 30:
        category = "Warm"
    else:
        category = "Cold"

        
    requires_review, review_reason = check_human_review(
        qualification, message
    )

    signals = [
        need_signal,
        budget_signal,
        timeline_signal,
        decision_signal
    ] + contact_signals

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
