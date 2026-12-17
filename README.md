# Agentic AI Lead Automation

An AI-powered lead capture, qualification, scoring, and routing system built using **Python, FastAPI, Google Gemini, Pydantic, and SQLite**.

This project was developed as part of the AI Engineer Evaluation Assignment for **Prewise Digital**.

## 1. Project Overview

Agentic AI Lead Automation processes incoming leads from website forms and Instagram-style messages. It uses an LLM to extract important business information, applies a rule-based scoring system, and determines the appropriate next action.

The system categorizes leads into:

- **Hot:** Prepare a consultation-booking conversation.
- **Warm:** Prepare a personalized follow-up.
- **Cold:** Place the lead into nurture or park it.
- **Human Review:** Escalate sensitive or low-confidence cases.
- **Opted Out:** Suppress further automated contact.

The application uses a simulated lead-capture approach, so real Instagram or website integrations are not required to test the workflow.

## 2. Key Features

- **Multi-source lead capture:** Accepts website and Instagram-style lead payloads.
- **AI-powered qualification:** Uses Google Gemini to extract business need, budget, timeline, decision-maker status, and contact information.
- **Structured output:** Uses Pydantic models to validate qualification results.
- **Prompt versioning:** Supports two qualification prompt variants.
- **Lead scoring:** Applies a deterministic scoring rubric to classify leads.
- **Automated routing:** Selects the appropriate next action based on score and safety conditions.
- **CRM storage:** Stores lead records using SQLite and SQLAlchemy.
- **Duplicate detection:** Supports cross-channel deduplication and repeated-event idempotency.
- **Follow-up controls:** Limits automated contact preparation and respects opt-out requests.
- **Human escalation:** Routes complaints, sensitive messages, and low-confidence cases for review.
- **Audit logging:** Records relevant input, model output, decisions, model information, and actions.
- **Prompt injection protection:** Treats customer messages as untrusted input.
- **Evaluation framework:** Measures qualification, classification, routing, and CRM duplicate handling.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| FastAPI | Backend API |
| Google Gemini | LLM-based lead qualification |
| Pydantic | Data validation and structured output |
| SQLite | Database |
| SQLAlchemy | Database ORM |
| Pytest | Automated testing |
| Scikit-learn | Evaluation metrics |
| Pandas | Evaluation data handling |

## 4. System Architecture

The application follows a modular architecture.

1. Lead sources send website or Instagram-style payloads to FastAPI.
2. Schemas validate and normalize incoming information.
3. The lead qualification agent sends the customer message to Gemini.
4. Gemini returns structured qualification data.
5. The scoring service calculates the lead score using fixed business rules.
6. The routing service determines the next action.
7. The status and follow-up services enforce application rules.
8. The lead service stores and updates CRM records in SQLite.
9. Activity history and audit logs preserve important events.

See the diagrams:

- [Workflow Diagram](docs/workflow_diagram.md)
- [System Architecture Diagram](docs/system_architecture.md)

## 5. Project Structure

```text
Agentic-AI-Lead-Automation/
│
├── agents/
│   └── qualification_agent.py
│
├── app/
│   ├── config.py
│   ├── database.py
│   ├── main.py
│   ├── models.py
│   └── schemas.py
│
├── docs/
│   ├── system_architecture.png
│   ├── workflow_diagram.png
│   ├── system_architecture.md
│   ├── workflow_diagram.md
│   ├── SCORING_RUBRIC.md
│   ├── MINI_PRD.md
│   └── REFLECTION.md
│
├── evaluation/
│   ├── crm_evaluation.py
│   ├── dataset.py
│   ├── expected_routes.py
│   ├── FINAL_EVALUATION_REPORT.md
│   ├── run_evaluation.py
│   └── results/
│
├── prompts/
│   ├── qualification_v1.txt
│   └── qualification_v2_addendum.txt
│
├── services/
│   ├── follow_up_service.py
│   ├── lead_service.py
│   ├── routing_service.py
│   ├── scoring_service.py
│   └── status_service.py
├── tests/
│   ├── __init__.py
│   ├── manual_prompt_injection_check.py
│   ├── test_audit.py
│   ├── test_crm.py
│   ├── test_evaluation.py
│   ├── test_follow_up.py
│   ├── test_gemini.py
│   ├── test_qualification.py
│   ├── test_routing.py
│   ├── test_scoring.py
│   ├── test_sensitive_leads.py
│   └── test_status.py
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 6. Installation and Setup

### Prerequisites

- Python 3.10 or later
- Git
- Google Gemini API key

### Step 1: Clone the repository

```bash
git clone https://github.com/A96999438/Agentic-AI-Lead-Automation.git
cd Agentic-AI-Lead-Automation
```

### Step 2: Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create a `.env` file in the project root using `.env.example` as a reference.

Add your Gemini API key:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Keep your actual `.env` file private. Never commit API keys to GitHub.

### Step 5: Start the application

```bash
uvicorn app.main:app --reload
```

The API will be available at:

```text
http://127.0.0.1:8000
```

Open the interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

Use the available Swagger endpoints to submit sample website and Instagram-style leads and inspect their responses.

## 7. Lead Scoring

The scoring service uses a deterministic 100-point rubric.

| Scoring Factor | Maximum Points |
|---|---:|
| Business Need | 25 |
| Budget | 20 |
| Timeline | 20 |
| Decision-Maker Status | 15 |
| Contact Completeness | 20 |
| **Total** | **100** |

Classification thresholds:

| Score | Category |
|---|---|
| 70–100 | Hot |
| 30–69 | Warm |
| 0–29 | Cold |

Sensitive messages and low-confidence cases can be escalated for human review independently of their score.

## 8. Evaluation Results

The final evaluation used 30 synthetic lead cases and included a separate CRM duplicate-handling evaluation.

| Metric | Final Result |
|---|---:|
| Successfully processed leads | 30/30 |
| Classification Accuracy | 70.00% |
| Hot Lead Recall | 100% |
| Human Review Accuracy | 96.67% |
| Routing Accuracy | 83.33% |
| Field Extraction Accuracy | 90.91% |
| CRM Duplicate Evaluation | 100% |
| Average Processing Latency | 4.888 seconds |
| Failed Evaluation Cases | 0 |

### Classification Results

| Category | Precision | Recall | F1 Score |
|---|---:|---:|---:|
| Hot | 1.00 | 1.00 | 1.00 |
| Warm | 0.57 | 0.73 | 0.64 |
| Cold | 0.73 | 0.57 | 0.64 |

The evaluation identified confusion between Warm and Cold leads, particularly where business intent, budget, or timeline information was incomplete.

### Prompt Comparison

Two qualification prompt variants were compared on a selected set of six cases. Both achieved 50% classification accuracy and 100% routing accuracy on that small comparison sample. This result should not be interpreted as proof that the prompts perform equally on all leads.

### Evaluation Files

- `evaluation/FINAL_EVALUATION_REPORT.md`
- `evaluation/results/consolidated_evaluation_report.txt`
- `evaluation/results/consolidated_evaluation_results.json`

## 9. Running Tests

Run the deterministic test suite:

```bash
pytest -v --ignore=tests/test_gemini.py
```

The Gemini integration test can be run separately when API access is available:

```bash
pytest -v tests/test_gemini.py
```

The manual prompt-injection check is also available:

```bash
python tests/manual_prompt_injection_check.py
```

Note that the Gemini integration and manual prompt-injection checks make actual API requests.

## 10. Security and Reliability

The implementation includes:

- Environment-based API key configuration.
- Pydantic validation of structured data.
- Prompt instructions against customer-message prompt injection.
- Deterministic scoring and routing rules.
- Duplicate-event protection.
- Cross-channel lead deduplication.
- Validated lead status transitions.
- Automated contact limits and opt-out handling.
- Human review for sensitive or low-confidence cases.
- Audit logs and activity history.

## 11. Current Scope and Limitations

- Website and Instagram lead sources are simulated through API payloads; live platform integrations are not configured.
- SQLite is used as the local CRM database.
- Follow-up and consultation messages are prepared as drafts; external delivery and calendar booking are not implemented.
- Evaluation uses synthetic test data and does not guarantee performance on real-world leads.
- Prompt comparison uses a limited sample.
- Evaluation token usage is recorded, but monetary API cost is not calculated.

## 12. Future Improvements

Potential extensions include live social-media integrations, external CRM connectivity, calendar integration, message delivery, and evaluation using a larger real-world dataset.

## 13. Acknowledgements

Developed as an individual AI engineering evaluation project for Prewise Digital.

AI coding assistance was used during development for guidance, debugging, documentation, and implementation support. The project design and implementation decisions are documented in the repository and can be explained during the project walkthrough.
