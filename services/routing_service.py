import re

from app.schemas import (
    QualificationData,
    LeadScoreResult,
    LeadRoutingResult
)


def is_opt_out_request(message: str) -> bool:
    """Check whether the customer has asked not to be contacted."""

    text = message.lower().strip()

    opt_out_phrases = [
        "stop",
        "do not contact me",
        "don't contact me",
        "do not message me",
        "don't message me",
        "unsubscribe",
        "remove me from your list",
        "no more messages",
        "stop contacting me"
    ]

    for phrase in opt_out_phrases:

        if phrase == "stop":
            if re.search(r"\bstop\b", text):
                return True

        elif phrase in text:
            return True

    return False


def route_lead(
    qualification: QualificationData,
    scoring: LeadScoreResult,
    message: str
) -> LeadRoutingResult:
    """
    Decide the next action for a lead.

    Priority:
    1. Human review
    2. Opt-out
    3. Hot / Warm / Cold routing
    """

    # 1. Human review has the highest priority.
    if scoring.requires_human_review:

        return LeadRoutingResult(
            route="human_review",
            status="Human Review",
            reason=(
                scoring.review_reason
                or "Lead requires manual review"
            ),
            next_action=(
                "Assign this lead to a human representative "
                "for review and response."
            ),
            suppress_automated_contact=True
        )

    # 2. Respect customer opt-out requests.
    if is_opt_out_request(message):

        return LeadRoutingResult(
            route="opt_out",
            status="Opted Out",
            reason="Customer requested no further contact.",
            next_action=(
                "Suppress automated follow-ups and record "
                "the customer's opt-out request."
            ),
            suppress_automated_contact=True
        )

    # 3. Hot lead: start a consultation booking conversation.
    if scoring.category == "Hot":

        customer_name = (
            qualification.customer_name or "there"
        )

        message_draft = (
            f"Hello {customer_name}, thank you for sharing "
            "your project requirements. We would be happy to "
            "discuss your needs in a consultation. "
            "What date and time would work best for you?"
        )

        return LeadRoutingResult(
            route="consultation_booking",
            status="Contacting",
            reason=(
                f"Lead scored {scoring.score}/100 and "
                "was classified as Hot."
            ),
            next_action=(
                "Start a consultation scheduling conversation "
                "and confirm availability with a human or "
                "connected calendar before booking."
            ),
            message_draft=message_draft
        )

    # 4. Warm lead: personalised follow-up.
    if scoring.category == "Warm":

        customer_name = (
            qualification.customer_name or "there"
        )

        business_need = (
            qualification.business_need
            or "your requirements"
        )

        message_draft = (
            f"Hello {customer_name}, thank you for your "
            f"interest in {business_need}. "
            "We would like to understand your requirements "
            "better. Could you share a little more detail "
            "so we can guide you appropriately?"
        )

        return LeadRoutingResult(
            route="personalized_follow_up",
            status="Follow-up",
            reason=(
                f"Lead scored {scoring.score}/100 and "
                "was classified as Warm."
            ),
            next_action=(
                "Send a personalised follow-up after "
                "checking contact preferences and follow-up limits."
            ),
            message_draft=message_draft
        )

    # 5. Cold lead: nurture or park.
    return LeadRoutingResult(
        route="nurture",
        status="Nurture",
        reason=(
            f"Lead scored {scoring.score}/100 and "
            "was classified as Cold."
        ),
        next_action=(
            "Park the lead for future nurturing. "
            "Do not send repeated unsolicited messages."
        ),
        suppress_automated_contact=False
    )
