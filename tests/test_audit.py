
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Lead, AuditLog
from app.main import mask_sensitive_data


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    Base.metadata.create_all(bind=engine)

    TestingSession = sessionmaker(bind=engine)
    session = TestingSession()

    yield session

    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_audit_record_is_saved(db):
    lead = Lead(
        source="website",
        name="Test Customer",
        email="test@example.com",
        message="AI chatbot requirement"
    )

    db.add(lead)
    db.commit()
    db.refresh(lead)

    audit = AuditLog(
        lead_id=lead.id,
        event_type="lead_processed",
        input_data={"source": "website"},
        output_data={"score": "Hot"},
        model_name="gemini-2.5-flash",
        prompt_version="qualification_v1",
        action_taken="Automated contact draft prepared"
    )

    db.add(audit)
    db.commit()

    saved = db.query(AuditLog).filter_by(
        lead_id=lead.id
    ).first()

    assert saved is not None
    assert saved.event_type == "lead_processed"
    assert saved.model_name == "gemini-2.5-flash"
    assert saved.prompt_version == "qualification_v1"


def test_audit_input_and_output_are_stored(db):
    lead = Lead(
        source="website",
        message="Need an AI chatbot"
    )

    db.add(lead)
    db.commit()
    db.refresh(lead)

    audit = AuditLog(
        lead_id=lead.id,
        event_type="lead_processed",
        input_data={"source": "website"},
        output_data={
            "qualification": {"business_need": "AI chatbot"},
            "scoring": {"category": "Hot"},
            "routing": {"route": "consultation_booking"}
        },
        action_taken="Automated contact draft prepared"
    )

    db.add(audit)
    db.commit()

    saved = db.query(AuditLog).filter_by(
        lead_id=lead.id
    ).first()

    assert saved.input_data["source"] == "website"
    assert saved.output_data["scoring"]["category"] == "Hot"
    assert saved.output_data["routing"]["route"] == "consultation_booking"


def test_email_and_phone_are_masked():
    text = "Contact test@example.com or call 9876543210"

    masked = mask_sensitive_data(text)

    assert "test@example.com" not in masked
    assert "9876543210" not in masked
    assert "[EMAIL_MASKED]" in masked
    assert "[PHONE_MASKED]" in masked
