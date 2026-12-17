
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from app.schemas import (
    WebsiteLeadPayload,
    InstagramLeadPayload,
    NormalizedLead
)

from app.database import init_db, get_db
from app.models import Lead, InboundEvent

from agents.qualification_agent import qualify_lead
from services.lead_service import create_or_update_lead
from services.scoring_service import score_lead


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Agentic AI Lead Automation",
    description="AI-powered lead capture, qualification and scoring system",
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

    # 4. Save lead and qualification in CRM.
    try:

        lead_id, created_new_lead = create_or_update_lead(
            db=db,
            payload=None,
            normalized_lead=normalized_lead,
            qualification=qualification
        )

        # 5. Save scoring result.
        lead_record = db.query(Lead).filter_by(
            id=lead_id
        ).first()

        if lead_record is None:
            raise RuntimeError("Saved lead could not be found")

        lead_record.score = scoring_result.category
        lead_record.score_reason = scoring_result.reason
        lead_record.confidence = scoring_result.confidence

        qualification_data = (
            qualification.model_dump(mode="json")
        )

        qualification_data["scoring"] = (
            scoring_result.model_dump(mode="json")
        )

        lead_record.qualification_data = qualification_data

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

    # 6. Return the processing result.
    return {
        "message": "Lead processed successfully",
        "duplicate": False,
        "lead_id": lead_id,
        "new_lead_created": created_new_lead,
        "source": normalized_lead.source,
        "qualification": qualification.model_dump(mode="json"),
        "scoring": scoring_result.model_dump(mode="json")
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
