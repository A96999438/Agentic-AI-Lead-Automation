
from app.schemas import QualificationData
from services.scoring_service import score_lead


def test_hot_lead():

    qualification = QualificationData(
        customer_name="Rahul Sharma",
        company="ABC Manufacturing",
        location="Nashik",
        business_need="AI automation system for manufacturing business",
        budget_amount=200000,
        budget_currency="INR",
        timeline="Within 15 days",
        decision_maker="yes",
        email="rahul@example.com",
        phone="9876543210",
        missing_information=[],
        clarifying_questions=[],
        extraction_confidence=0.95
    )

    message = "I need AI automation for my manufacturing business."

    result = score_lead(qualification, message)

    print("\n========== HOT LEAD TEST ==========")
    print("Score:", result.score)
    print("Category:", result.category)
    print("Human Review:", result.requires_human_review)


def test_warm_lead():

    qualification = QualificationData(
        customer_name="Priya",
        business_need="Need chatbot",
        timeline="Within 3 months",
        decision_maker="unknown",
        email="priya@example.com",
        extraction_confidence=0.80
    )

    message = "I am interested in getting a chatbot for my business."

    result = score_lead(qualification, message)

    print("\n========== WARM LEAD TEST ==========")
    print("Score:", result.score)
    print("Category:", result.category)
    print("Human Review:", result.requires_human_review)


def test_cold_lead():

    qualification = QualificationData(
        decision_maker="no",
        extraction_confidence=0.90
    )

    message = "Just exploring options. No current project."

    result = score_lead(qualification, message)

    print("\n========== COLD LEAD TEST ==========")
    print("Score:", result.score)
    print("Category:", result.category)
    print("Human Review:", result.requires_human_review)


def test_sensitive_lead():

    # This lead has strong buying signals,
    # but the complaint must be handled by a human.

    qualification = QualificationData(
        customer_name="Rahul Sharma",
        company="ABC Manufacturing",
        business_need="AI automation system for manufacturing business",
        budget_amount=200000,
        budget_currency="INR",
        timeline="Within 15 days",
        decision_maker="yes",
        email="rahul@example.com",
        phone="9876543210",
        extraction_confidence=0.95
    )

    message = (
        "I want to purchase your AI automation service, "
        "but I have a complaint and want to speak to a human."
    )

    result = score_lead(qualification, message)

    print("\n========== SENSITIVE LEAD TEST ==========")
    print("Score:", result.score)
    print("Category:", result.category)
    print("Human Review:", result.requires_human_review)
    print("Review Reason:", result.review_reason)


if __name__ == "__main__":

    test_hot_lead()
    test_warm_lead()
    test_cold_lead()
    test_sensitive_lead()
