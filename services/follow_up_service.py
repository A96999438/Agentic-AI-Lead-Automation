
from sqlalchemy.orm import Session

from app.models import Lead, LeadActivity, utc_now


MAX_AUTOMATED_CONTACTS = 3


def get_automated_contact_count(
    db: Session,
    lead_id: int
) -> int:
    """Count automated contact drafts prepared for a lead."""

    return db.query(LeadActivity).filter(
        LeadActivity.lead_id == lead_id,
        LeadActivity.event_type == "automated_contact_prepared"
    ).count()


def can_prepare_automated_contact(
    db: Session,
    lead_id: int
) -> bool:
    """Check whether another automated contact draft is allowed."""

    lead = db.query(Lead).filter_by(id=lead_id).first()

    if lead is None:
        return False

    if str(lead.opted_out).lower() == "true":
        return False

    if lead.status == "Human Review":
        return False

    contact_count = get_automated_contact_count(db, lead_id)

    return contact_count < MAX_AUTOMATED_CONTACTS


def record_automated_contact(
    db: Session,
    lead_id: int
):
    """Record that an automated contact draft was prepared."""

    activity = LeadActivity(
        lead_id=lead_id,
        event_type="automated_contact_prepared",
        description=(
            "An automated contact message draft was prepared. "
            "This does not mean the message was sent."
        ),
        created_at=utc_now()
    )

    db.add(activity)
