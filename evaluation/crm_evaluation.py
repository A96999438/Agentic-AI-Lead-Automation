
from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Lead, InboundEvent
from app.schemas import NormalizedLead
from services.lead_service import create_or_update_lead


def run_crm_duplicate_evaluation():
    """
    Run CRM deduplication checks against an isolated temporary database.
    The production leads.db is never used.
    """

    with TemporaryDirectory() as temp_dir:
        database_path = Path(temp_dir) / "evaluation_crm.db"

        engine = create_engine(
            f"sqlite:///{database_path}",
            connect_args={"check_same_thread": False}
        )

        Base.metadata.create_all(bind=engine)

        Session = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=engine
        )

        db = Session()

        try:
            # First webhook: create the customer.
            first = NormalizedLead(
                source="website",
                source_event_id="DUPLICATE_TEST_001",
                name="Evaluation Customer",
                email="duplicate@example.com",
                phone="9000000001",
                message="We need an AI chatbot."
            )

            first_id, first_created = create_or_update_lead(
                db=db,
                payload=None,
                normalized_lead=first
            )

            # Same webhook event: must not create another lead.
            repeated = NormalizedLead(
                source="website",
                source_event_id="DUPLICATE_TEST_001",
                name="Evaluation Customer",
                email="duplicate@example.com",
                phone="9000000001",
                message="We need an AI chatbot."
            )

            repeated_id, repeated_created = create_or_update_lead(
                db=db,
                payload=None,
                normalized_lead=repeated
            )

            # Same customer through Instagram: must link to same lead.
            cross_channel = NormalizedLead(
                source="instagram",
                source_event_id="DUPLICATE_TEST_002",
                name="Evaluation Customer",
                email="duplicate@example.com",
                message="Following up about our chatbot enquiry."
            )

            cross_id, cross_created = create_or_update_lead(
                db=db,
                payload=None,
                normalized_lead=cross_channel
            )

            # Another distinct enquiry from the same customer.
            another_message = NormalizedLead(
                source="website",
                source_event_id="DUPLICATE_TEST_003",
                name="Evaluation Customer",
                email="duplicate@example.com",
                message="I would also like more information."
            )

            another_id, another_created = create_or_update_lead(
                db=db,
                payload=None,
                normalized_lead=another_message
            )

            total_leads = db.query(Lead).count()
            total_events = db.query(InboundEvent).count()

            checks = {
                "first_event_created_lead": (
                    first_created and first_id is not None
                ),
                "repeated_event_idempotent": (
                    not repeated_created and repeated_id == first_id
                ),
                "cross_channel_deduplicated": (
                    not cross_created and cross_id == first_id
                ),
                "same_customer_reused": (
                    not another_created and another_id == first_id
                ),
                "one_crm_record": total_leads == 1,
                "three_unique_events": total_events == 3
            }

            passed = sum(checks.values())
            total = len(checks)

            return {
                "passed": passed,
                "total": total,
                "accuracy": round(passed / total, 4),
                "checks": checks,
                "crm_lead_count": total_leads,
                "inbound_event_count": total_events
            }

        finally:
            db.close()
            engine.dispose()
