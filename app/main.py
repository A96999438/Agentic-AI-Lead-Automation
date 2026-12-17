
import re
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from app.schemas import (
    WebsiteLeadPayload,
    InstagramLeadPayload,
    NormalizedLead,
    LeadRoutingResult
)

from app.database import init_db, get_db
from app.models import Lead, InboundEvent, LeadActivity, AuditLog
from app.config import GEMINI_MODEL

from agents.qualification_agent import qualify_lead
from services.lead_service import create_or_update_lead
from services.scoring_service import score_lead
from services.routing_service import route_lead, is_opt_out_request
from services.status_service import validate_status_transition
from services.follow_up_service import (
    can_prepare_automated_contact,
    record_automated_contact
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Agentic AI Lead Automation",
    description="AI-powered lead capture, qualification, scoring and routing system",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/")
def home():
    return {
        "message": "Agentic AI Lead Automation API is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }



PROMPT_VERSION = "qualification_v1"


def mask_sensitive_data(value):
    """Mask email addresses and phone numbers in audit data."""

    if not value:
        return value

    value = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "[EMAIL_MASKED]",
        str(value)
    )

    value = re.sub(
        r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)",
        "[PHONE_MASKED]",
        value
    )

    return value

def mask_audit_data(data):
    """Recursively mask contact details in audit output."""

    if isinstance(data, dict):
        return {
            key: (
                "[EMAIL_MASKED]" if key.lower() == "email" and value
                else "[PHONE_MASKED]" if key.lower() == "phone" and value
                else mask_audit_data(value)
            )
            for key, value in data.items()
        }

    if isinstance(data, list):
        return [mask_audit_data(item) for item in data]

    if isinstance(data, str):
        return mask_sensitive_data(data)

    return data

def process_lead(
    normalized_lead: NormalizedLead,
    db: Session
):

    # 1. Check whether this webhook event was already processed.
    existing_event = db.query(InboundEvent).filter_by(
        source=normalized_lead.source,
        event_id=normalized_lead.source_event_id
    ).first()

    if existing_event:

        existing_lead = db.query(Lead).filter_by(
            id=existing_event.lead_id
        ).first()

        return {
            "message": "This webhook event was already processed",
            "duplicate": True,
            "lead_id": existing_event.lead_id,
            "score": existing_lead.score if existing_lead else None,
            "status": existing_lead.status if existing_lead else None
        }

    # 2. Gemini qualification.
    try:
        qualification = qualify_lead(normalized_lead)

    except Exception as error:
        print(
            "Lead qualification failed:",
            type(error).__name__
        )

        raise HTTPException(
            status_code=503,
            detail="Lead qualification service is temporarily unavailable"
        )

    # 3. Python lead scoring.
    try:
        scoring_result = score_lead(
            qualification=qualification,
            message=normalized_lead.message
        )

    except Exception as error:
        print(
            "Lead scoring failed:",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Lead scoring failed"
        )

    # 4. Decide the next action for the lead.
    try:
        routing_result = route_lead(
            qualification=qualification,
            scoring=scoring_result,
            message=normalized_lead.message
        )

    except Exception as error:
        print(
            "Lead routing failed:",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Lead routing failed"
        )

    # 5. Save lead, qualification, scoring and routing in CRM.
    
    # 5. Save lead, qualification, scoring and routing in CRM.
    try:
        lead_id, created_new_lead = create_or_update_lead(
            db=db,
            payload=None,
            normalized_lead=normalized_lead,
            qualification=qualification,
            commit=False
        )

        lead_record = db.query(Lead).filter_by(
            id=lead_id
        ).first()

        if lead_record is None:
            raise RuntimeError("Saved lead could not be found")

        # Check whether this customer has opted out previously.
        previously_opted_out = (
            str(lead_record.opted_out).lower() == "true"
        )

        current_opt_out_request = is_opt_out_request(
            normalized_lead.message
        )

        # Opt-out protection: never generate another contact draft.
        if previously_opted_out or current_opt_out_request:
            routing_result = LeadRoutingResult(
                route="opt_out",
                status="Opted Out",
                reason="Customer has requested no further automated contact.",
                next_action="Suppress automated contact and retain the opt-out record.",
                message_draft=None,
                suppress_automated_contact=True
            )

            lead_record.opted_out = "true"

        # Human review must not be bypassed automatically.
        elif lead_record.status == "Human Review":
            routing_result = LeadRoutingResult(
                route="human_review",
                status="Human Review",
                reason="This lead is already awaiting human review.",
                next_action="Keep the lead assigned for human review.",
                message_draft=None,
                suppress_automated_contact=True
            )

        
        # Check the automated contact limit before preparing another draft.
        if routing_result.message_draft:

            if can_prepare_automated_contact(db, lead_id):

                # Record the prepared draft in CRM activity history.
                record_automated_contact(db, lead_id)

            else:

                routing_result = LeadRoutingResult(
                    route=routing_result.route,
                    status=routing_result.status,
                    reason=(
                        routing_result.reason
                        + " Automated contact limit reached or contact is restricted."
                    ),
                    next_action=(
                        "Do not prepare another automated contact. "
                        "Wait for an authorised human review."
                    ),
                    message_draft=None,
                    suppress_automated_contact=True
                )


        # Validate every CRM status change.
        validate_status_transition(
            current_status=lead_record.status or "New",
            new_status=routing_result.status
        )

        # Save scoring details.
        lead_record.score = scoring_result.category
        lead_record.score_reason = scoring_result.reason
        lead_record.confidence = scoring_result.confidence

        # Save qualification, scoring and routing together.
        qualification_data = qualification.model_dump(mode="json")

        qualification_data["scoring"] = (
            scoring_result.model_dump(mode="json")
        )

        qualification_data["routing"] = (
            routing_result.model_dump(mode="json")
        )

        lead_record.qualification_data = qualification_data

        # Update CRM status after validation.
        lead_record.status = routing_result.status

        # Record routing decision in activity history.
        activity = LeadActivity(
            lead_id=lead_id,
            event_type="lead_routed",
            description=(
                f"Lead routed to {routing_result.route}. "
                f"Reason: {routing_result.reason}"
            )
        )

        
        db.add(activity)

        # Prepare privacy-masked audit input.
        audit_input = {
            "source": normalized_lead.source,
            "source_event_id": normalized_lead.source_event_id,
            "name": normalized_lead.name,
            "email": "[EMAIL_MASKED]" if normalized_lead.email else None,
            "phone": "[PHONE_MASKED]" if normalized_lead.phone else None,
            "message": mask_sensitive_data(normalized_lead.message)
        }

        # Record qualification, scoring and routing decisions.
        audit_output = {
            "qualification": qualification.model_dump(mode="json"),
            "scoring": scoring_result.model_dump(mode="json"),
            "routing": routing_result.model_dump(mode="json")
        }

        # Describe the action actually taken.
        if routing_result.suppress_automated_contact:
            action_taken = "Automated contact suppressed"
        elif routing_result.message_draft:
            action_taken = "Automated contact draft prepared"
        else:
            action_taken = "No automated contact draft prepared"

        audit_record = AuditLog(
            lead_id=lead_id,
            event_type="lead_processed",
            input_data=audit_input,
            output_data=mask_audit_data(audit_output),
            model_name=GEMINI_MODEL,
            prompt_version=PROMPT_VERSION,
            action_taken=action_taken
        )

        db.add(audit_record)

        # Save CRM and audit records together.
        db.commit()


    except Exception as error:
        db.rollback()

        print(
            "CRM processing failed:",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to save lead in the CRM"
        )


    # 6. Return the complete processing result.
    return {
        "message": "Lead processed successfully",
        "duplicate": False,
        "lead_id": lead_id,
        "new_lead_created": created_new_lead,
        "source": normalized_lead.source,
        "qualification": qualification.model_dump(mode="json"),
        "scoring": scoring_result.model_dump(mode="json"),
        "routing": routing_result.model_dump(mode="json")
    }


# WEBSITE LEAD WEBHOOK
@app.post("/webhooks/website")
def capture_website_lead(
    payload: WebsiteLeadPayload,
    db: Session = Depends(get_db)
):

    normalized_lead = NormalizedLead(
        source="website",
        source_event_id=payload.form_submission_id,
        name=payload.full_name,
        email=payload.email,
        phone=payload.phone,
        message=payload.message
    )

    return process_lead(
        normalized_lead=normalized_lead,
        db=db
    )


# INSTAGRAM LEAD WEBHOOK
@app.post("/webhooks/instagram")
def capture_instagram_lead(
    payload: InstagramLeadPayload,
    db: Session = Depends(get_db)
):

    normalized_lead = NormalizedLead(
        source="instagram",
        source_event_id=payload.message_id,
        name=payload.username,
        instagram_sender_id=payload.sender_id,
        message=payload.text
    )

    return process_lead(
        normalized_lead=normalized_lead,
        db=db
    )
