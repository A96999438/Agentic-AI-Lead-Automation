
from app.schemas import NormalizedLead
from agents.qualification_agent import qualify_lead


# Sample customer enquiry
sample_lead = NormalizedLead(
    source="website",
    source_event_id="WEB_TEST_001",
    name="Rahul Sharma",
    email="rahul@example.com",
    phone="9876543210",
    message=(
        "Hi, I am Rahul. I own a manufacturing "
        "company in Nashik. We need an AI automation "
        "system for our business. Our budget is "
        "around 2 lakh and we want to start "
        "within 15 days."
    )
)


if __name__ == "__main__":

    print("\nSending lead to Qualification Agent...\n")

    result = qualify_lead(sample_lead)

    print("QUALIFICATION RESULT")
    print("--------------------")

    print(result.model_dump_json(indent=4))
