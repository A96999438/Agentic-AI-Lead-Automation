
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Lead
from services.follow_up_service import (
    MAX_AUTOMATED_CONTACTS,
    get_automated_contact_count,
    can_prepare_automated_contact,
    record_automated_contact
)


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    Base.metadata.create_all(bind=engine)

    TestingSession = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )

    session = TestingSession()

    yield session

    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def lead(db):
    new_lead = Lead(
        source="website",
        name="Test Customer",
        email="test@example.com",
        message="I need an AI solution.",
        status="Follow-up",
        opted_out="false"
    )

    db.add(new_lead)
    db.commit()
    db.refresh(new_lead)

    return new_lead


def test_new_lead_can_receive_contact_draft(db, lead):
    assert can_prepare_automated_contact(db, lead.id) is True


def test_contact_count_increases(db, lead):
    record_automated_contact(db, lead.id)
    db.commit()

    assert get_automated_contact_count(db, lead.id) == 1


def test_contact_limit_is_enforced(db, lead):
    for _ in range(MAX_AUTOMATED_CONTACTS):
        record_automated_contact(db, lead.id)

    db.commit()

    assert can_prepare_automated_contact(db, lead.id) is False


def test_opted_out_lead_cannot_receive_contact(db, lead):
    lead.opted_out = "true"
    db.commit()

    assert can_prepare_automated_contact(db, lead.id) is False


def test_human_review_lead_cannot_receive_contact(db, lead):
    lead.status = "Human Review"
    db.commit()

    assert can_prepare_automated_contact(db, lead.id) is False


def test_missing_lead_cannot_receive_contact(db):
    assert can_prepare_automated_contact(db, 9999) is False
