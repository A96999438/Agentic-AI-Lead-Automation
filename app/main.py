
from fastapi import FastAPI

from app.schemas import (
    WebsiteLeadPayload,
    InstagramLeadPayload,
    NormalizedLead
)

app = FastAPI(
    title="Agentic AI Lead Automation",
    description="AI-powered lead capture and qualification system",
    version="1.0.0"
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


# Website lead capture
@app.post("/webhooks/website", response_model=NormalizedLead)
def capture_website_lead(payload: WebsiteLeadPayload):

    lead = NormalizedLead(
        source="website",
        source_event_id=payload.form_submission_id,
        name=payload.full_name,
        email=payload.email,
        phone=payload.phone,
        message=payload.message
    )

    return lead


# Instagram lead capture
@app.post("/webhooks/instagram", response_model=NormalizedLead)
def capture_instagram_lead(payload: InstagramLeadPayload):

    lead = NormalizedLead(
        source="instagram",
        source_event_id=payload.message_id,
        name=payload.username,
        message=payload.text
    )

    return lead
