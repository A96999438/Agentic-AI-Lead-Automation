
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field


class WebsiteLeadPayload(BaseModel):
    form_submission_id: str
    full_name: str
    email: str | None = None
    phone: str | None = None
    message: str = Field(min_length=1)


class InstagramLeadPayload(BaseModel):
    message_id: str
    sender_id: str
    username: str | None = None
    text: str = Field(min_length=1)


class NormalizedLead(BaseModel):
    source: Literal["website", "instagram"]
    source_event_id: str

    name: str | None = None
    email: str | None = None
    phone: str | None = None

    instagram_sender_id: str | None = None

    message: str

    received_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class QualificationData(BaseModel):
    customer_name: str | None = None

    company: str | None = None
    location: str | None = None

    business_need: str | None = None

    budget_amount: float | None = None
    budget_currency: str | None = None

    timeline: str | None = None

    decision_maker: Literal[
        "yes", "no", "unknown"
    ] = "unknown"

    email: str | None = None
    phone: str | None = None

    missing_information: list[str] = Field(
        default_factory=list
    )

    clarifying_questions: list[str] = Field(
        default_factory=list
    )

    extraction_confidence: float = Field(
        ge=0,
        le=1
    )


class LeadScoreResult(BaseModel):
    score: int = Field(ge=0, le=100)

    category: Literal["Hot", "Warm", "Cold"]

    reason: str

    confidence: float = Field(ge=0, le=1)

    signals: list[str] = Field(
        default_factory=list
    )

    requires_human_review: bool = False

    review_reason: str | None = None


class LeadRoutingResult(BaseModel):
    route: Literal[
        "human_review",
        "consultation_booking",
        "personalized_follow_up",
        "nurture",
        "opt_out"
    ]

    status: Literal[
        "Human Review",
        "Contacting",
        "Follow-up",
        "Nurture",
        "Opted Out"
    ]

    reason: str
    next_action: str

    message_draft: str | None = None

    suppress_automated_contact: bool = False
