
from sqlalchemy.orm import Session
from sqlalchemy import func, or_

from app.models import Lead, LeadActivity, InboundEvent


def add_activity(
    db: Session,
    lead: Lead,
    event_type: str,
    description: str
):
    activity = LeadActivity(
        lead_id=lead.id,
        event_type=event_type,
        description=description
    )

    db.add(activity)


def create_or_update_lead(
    db: Session,
    payload,
    normalized_lead,
    qualification=None,
    commit=True
):
    source = normalized_lead.source
    event_id = normalized_lead.source_event_id

    # 1. Check whether this webhook event was already processed.
    existing_event = db.query(InboundEvent).filter_by(
        source=source,
        event_id=event_id
    ).first()

    if existing_event:
        return existing_event.lead_id, False

    try:
        lead = None

        # 2. First priority: Instagram sender ID.
        if (
            source == "instagram"
            and normalized_lead.instagram_sender_id
        ):
            sender_id = normalized_lead.instagram_sender_id.strip()

            lead = db.query(Lead).filter_by(
                instagram_sender_id=sender_id
            ).first()

        # 3. Second priority: Email or phone.
        if lead is None:
            conditions = []

            if normalized_lead.email:
                conditions.append(
                    func.lower(Lead.email)
                    == normalized_lead.email.strip().lower()
                )

            if normalized_lead.phone:
                conditions.append(
                    Lead.phone == normalized_lead.phone.strip()
                )

            if conditions:
                lead = db.query(Lead).filter(
                    or_(*conditions)
                ).first()

        created_new_lead = False

        # 4. Create a new lead if no match exists.
        if lead is None:
            lead = Lead(
                source=source,
                name=normalized_lead.name,
                email=(
                    normalized_lead.email.strip().lower()
                    if normalized_lead.email else None
                ),
                phone=(
                    normalized_lead.phone.strip()
                    if normalized_lead.phone else None
                ),
                instagram_sender_id=(
                    normalized_lead.instagram_sender_id.strip()
                    if normalized_lead.instagram_sender_id else None
                ),
                message=normalized_lead.message,
                status="New"
            )

            db.add(lead)
            db.flush()

            created_new_lead = True

            add_activity(
                db,
                lead,
                "lead_created",
                f"New lead received through {source}"
            )

        else:
            # 5. Update the existing customer's information.
            lead.message = normalized_lead.message

            if normalized_lead.name and not lead.name:
                lead.name = normalized_lead.name

            if normalized_lead.email and not lead.email:
                lead.email = normalized_lead.email.strip().lower()

            if normalized_lead.phone and not lead.phone:
                lead.phone = normalized_lead.phone.strip()

            # Attach Instagram ID if not already stored.
            if (
                normalized_lead.instagram_sender_id
                and not lead.instagram_sender_id
            ):
                lead.instagram_sender_id = (
                    normalized_lead.instagram_sender_id.strip()
                )

            add_activity(
                db,
                lead,
                "lead_updated",
                f"Additional enquiry received through {source}"
            )

        # 6. Store AI qualification information.
        if qualification is not None:
            lead.qualification_data = (
                qualification.model_dump(mode="json")
            )

            if qualification.customer_name:
                lead.name = qualification.customer_name

            if qualification.email:
                lead.email = qualification.email.strip().lower()

            if qualification.phone:
                lead.phone = qualification.phone.strip()

            add_activity(
                db,
                lead,
                "lead_qualified",
                "AI qualification completed"
            )

        # 7. Record the webhook event in the same transaction.
        event = InboundEvent(
            source=source,
            event_id=event_id,
            lead_id=lead.id
        )

        db.add(event)

        # Flush sends pending SQL statements to the database
        # without committing the transaction.
        db.flush()

        # Preserve the old behaviour for existing callers.
        if commit:
            db.commit()

        return lead.id, created_new_lead

    except Exception:
        db.rollback()
        raise
