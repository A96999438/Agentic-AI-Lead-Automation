
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Lead, LeadActivity, InboundEvent
from app.schemas import NormalizedLead
from services.lead_service import create_or_update_lead


@pytest.fixture
def db_session(tmp_path):
    """Create a separate temporary database for each test."""

    database_path = tmp_path / "test_leads.db"

    engine = create_engine(
        f"sqlite:///{database_path}",
        connect_args={"check_same_thread": False}
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        engine.dispose()


def make_website_lead(event_id):
    return NormalizedLead(
        source="website",
        source_event_id=event_id,
        name="Priya Patil",
        email="priya.patil@example.com",
        phone="9123456780",
        message="I need an AI chatbot for my company."
    )


def test_create_new_lead(db_session):
    lead = make_website_lead("CRM_TEST_001")

    lead_id, created = create_or_update_lead(
        db=db_session,
        payload=None,
        normalized_lead=lead
    )

    assert created is True
    assert db_session.query(Lead).count() == 1
    assert db_session.query(InboundEvent).count() == 1


def test_duplicate_webhook(db_session):
    lead = make_website_lead("CRM_TEST_002")

    first_id, first_created = create_or_update_lead(
        db=db_session,
        payload=None,
        normalized_lead=lead
    )

    second_id, second_created = create_or_update_lead(
        db=db_session,
        payload=None,
        normalized_lead=lead
    )

    assert first_created is True
    assert second_created is False
    assert first_id == second_id
    assert db_session.query(Lead).count() == 1
    assert db_session.query(InboundEvent).count() == 1


def test_cross_channel_deduplication(db_session):
    website_lead = make_website_lead("CRM_TEST_003")

    original_id, _ = create_or_update_lead(
        db=db_session,
        payload=None,
        normalized_lead=website_lead
    )

    instagram_lead = NormalizedLead(
        source="instagram",
        source_event_id="IG_CRM_TEST_003",
        name="Priya",
        email="priya.patil@example.com",
        message="I also contacted you on Instagram."
    )

    instagram_id, created = create_or_update_lead(
        db=db_session,
        payload=None,
        normalized_lead=instagram_lead
    )

    assert created is False
    assert original_id == instagram_id
    assert db_session.query(Lead).count() == 1
    assert db_session.query(InboundEvent).count() == 2


def test_instagram_duplicate_webhook(db_session):
    instagram_lead = NormalizedLead(
        source="instagram",
        source_event_id="IG_CRM_TEST_004",
        name="Priya",
        instagram_sender_id="INSTAGRAM_USER_123",
        message="I need an AI chatbot."
    )

    first_id, first_created = create_or_update_lead(
        db=db_session,
        payload=None,
        normalized_lead=instagram_lead
    )

    second_id, second_created = create_or_update_lead(
        db=db_session,
        payload=None,
        normalized_lead=instagram_lead
    )

    assert first_created is True
    assert second_created is False
    assert first_id == second_id
    assert db_session.query(Lead).count() == 1
    assert db_session.query(InboundEvent).count() == 1


def test_transaction_rolls_back_on_failure(
    db_session,
    monkeypatch
):
    import services.lead_service as lead_service

    lead = make_website_lead("CRM_ROLLBACK_TEST")

    def simulate_activity_failure(*args, **kwargs):
        raise RuntimeError("Simulated database operation failure")

    # Simulate a failure after the lead has been flushed.
    monkeypatch.setattr(
        lead_service,
        "add_activity",
        simulate_activity_failure
    )

    with pytest.raises(RuntimeError):
        create_or_update_lead(
            db=db_session,
            payload=None,
            normalized_lead=lead,
            commit=False
        )

    # The lead and webhook event must both be rolled back.
    assert db_session.query(Lead).count() == 0
    assert db_session.query(InboundEvent).count() == 0
    assert db_session.query(LeadActivity).count() == 0
