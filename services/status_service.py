
# Valid CRM lead statuses and their permitted transitions.

ALLOWED_TRANSITIONS = {
    "New": {
        "New",
        "Contacting",
        "Follow-up",
        "Nurture",
        "Human Review",
        "Opted Out"
    },
    "Contacting": {
        "Contacting",
        "Follow-up",
        "Nurture",
        "Human Review",
        "Opted Out"
    },
    "Follow-up": {
        "Follow-up",
        "Contacting",
        "Nurture",
        "Human Review",
        "Opted Out"
    },
    "Nurture": {
        "Nurture",
        "Contacting",
        "Follow-up",
        "Human Review",
        "Opted Out"
    },
    "Human Review": {
        "Human Review",
        "Opted Out"
    },
    "Opted Out": {
        "Opted Out"
    }
}


def validate_status_transition(
    current_status: str,
    new_status: str
) -> bool:
    """
    Check whether a lead can move from its current status
    to the requested new status.

    Raises ValueError if the transition is not permitted.
    """

    if current_status not in ALLOWED_TRANSITIONS:
        raise ValueError(
            f"Unknown current lead status: {current_status}"
        )

    if new_status not in ALLOWED_TRANSITIONS:
        raise ValueError(
            f"Unknown new lead status: {new_status}"
        )

    if new_status not in ALLOWED_TRANSITIONS[current_status]:
        raise ValueError(
            f"Invalid lead status transition: "
            f"{current_status} -> {new_status}"
        )

    return True
