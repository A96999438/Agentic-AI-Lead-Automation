
from app.database import init_db, SessionLocal
from app.schemas import NormalizedLead
from services.lead_service import create_or_update_lead


def test_crm():

    init_db()

    db = SessionLocal()

    try:
        # TEST 1: Create a new website lead.
        sample_lead = NormalizedLead(
            source="website",
            source_event_id="CRM_TEST_003",
            name="Priya Patil",
            email="priya.patil@example.com",
            phone="9123456780",
            message="I need an AI chatbot for my company."
        )

        lead_id, created = create_or_update_lead(
            db=db,
            payload=None,
            normalized_lead=sample_lead
        )

        print("\n1. NEW LEAD TEST")
        print("Lead ID:", lead_id)
        print("New lead created:", created)

        # TEST 2: Send the exact same webhook again.
        duplicate_id, duplicate_created = create_or_update_lead(
            db=db,
            payload=None,
            normalized_lead=sample_lead
        )

        print("\n2. DUPLICATE WEBHOOK TEST")
        print("Lead ID:", duplicate_id)
        print("New lead created:", duplicate_created)

        # TEST 3: Same customer contacts through Instagram.
        instagram_lead = NormalizedLead(
            source="instagram",
            source_event_id="IG_CRM_003",
            name="Priya",
            email="priya.patil@example.com",
            message="I also contacted you on Instagram."
        )

        merged_id, merged_created = create_or_update_lead(
            db=db,
            payload=None,
            normalized_lead=instagram_lead
        )

        print("\n3. CROSS-CHANNEL DEDUPLICATION TEST")
        print("Original Lead ID:", lead_id)
        print("Instagram Lead ID:", merged_id)
        print("New lead created:", merged_created)

        # TEST 4: Verify the same Instagram webhook is not processed twice.
        instagram_duplicate_id, instagram_duplicate_created = (
            create_or_update_lead(
                db=db,
                payload=None,
                normalized_lead=instagram_lead
            )
        )

        print("\n4. INSTAGRAM DUPLICATE TEST")
        print("Lead ID:", instagram_duplicate_id)
        print("New lead created:", instagram_duplicate_created)

    finally:
        db.close()


if __name__ == "__main__":
    test_crm()
