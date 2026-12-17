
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
    qualification=None
):
    source = normalized_lead.source
    event_id = normalized_lead.source_event_id

    # 1. Check whether this webhook event was already processed.
    # If yes, do not create or update anything.
    existing_event = db.query(InboundEvent).filter_by(
        source=source,
        event_id=event_id
    ).first()

    if existing_event:
        return existing_event.lead_id, False

    try:
        # 2. Find an existing customer using email or phone.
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

        lead = None

        if conditions:
            lead = db.query(Lead).filter(
                or_(*conditions)
            ).first()

        # Track whether a genuinely new CRM lead is created.
        created_new_lead = False

        # 3. Create a new lead if no matching customer exists.
        if lead is None:
            lead = Lead(
                source=source,
                name=normalized_lead.name,
                email=normalized_lead.email.strip().lower()
                if normalized_lead.email else None,
                phone=normalized_lead.phone.strip()
                if normalized_lead.phone else None,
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
            # 4. Update an existing customer's information.
            lead.message = normalized_lead.message

            if normalized_lead.name and not lead.name:
                lead.name = normalized_lead.name

            if normalized_lead.email and not lead.email:
                lead.email = normalized_lead.email.strip().lower()

            if normalized_lead.phone and not lead.phone:
                lead.phone = normalized_lead.phone.strip()

            add_activity(
                db,
                lead,
                "lead_updated",
                f"Additional enquiry received through {source}"
            )

        # 5. Store AI qualification information if available.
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

        # 6. Record the webhook event for idempotency.
        event = InboundEvent(
            source=source,
            event_id=event_id,
            lead_id=lead.id
        )

        db.add(event)

        db.commit()

        # Return True only if a new CRM lead was created.
        return lead.id, created_new_lead

    except Exception:
        db.rollback()
        raise
