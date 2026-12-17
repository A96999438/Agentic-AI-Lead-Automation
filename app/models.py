
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Float,
    ForeignKey,
    JSON,
    UniqueConstraint
)

from sqlalchemy.orm import relationship

from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)

    source = Column(String(30), nullable=False)
    name = Column(String(150), nullable=True)
    email = Column(String(255), nullable=True, index=True)
    phone = Column(String(30), nullable=True, index=True)

    # Instagram-specific customer identifier
    instagram_sender_id = Column(
        String(150),
        nullable=True,
        index=True
    )

    message = Column(Text, nullable=False)

    qualification_data = Column(JSON, nullable=True)

    score = Column(String(20), nullable=True)
    score_reason = Column(Text, nullable=True)
    confidence = Column(Float, nullable=True)

    status = Column(
        String(30),
        default="New",
        nullable=False
    )

    owner = Column(String(100), nullable=True)

    opted_out = Column(
        String(5),
        default="false",
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False
    )

    activities = relationship(
        "LeadActivity",
        back_populates="lead",
        cascade="all, delete-orphan"
    )


class LeadActivity(Base):
    __tablename__ = "lead_activities"

    id = Column(Integer, primary_key=True, index=True)

    lead_id = Column(
        Integer,
        ForeignKey("leads.id"),
        nullable=False
    )

    event_type = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    lead = relationship(
        "Lead",
        back_populates="activities"
    )


class InboundEvent(Base):
    __tablename__ = "inbound_events"

    id = Column(Integer, primary_key=True, index=True)

    source = Column(String(30), nullable=False)
    event_id = Column(String(150), nullable=False)

    lead_id = Column(
        Integer,
        ForeignKey("leads.id"),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "source",
            "event_id",
            name="uq_source_event"
        ),
    )



class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)

    lead_id = Column(
        Integer,
        ForeignKey("leads.id"),
        nullable=False,
        index=True
    )

    event_type = Column(String(100), nullable=False)

    input_data = Column(JSON, nullable=True)
    output_data = Column(JSON, nullable=True)

    model_name = Column(String(100), nullable=True)
    prompt_version = Column(String(50), nullable=True)

    action_taken = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    lead = relationship("Lead")
