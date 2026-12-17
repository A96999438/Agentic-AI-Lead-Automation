# Mini Product Requirements Document

## Agentic AI Lead Automation

**Organisation context:** Prewise technology-services enquiry workflow\
**Status:** Prototype / evaluation assignment\
**Primary users:** Sales or business-development team; prospective
customers submitting enquiries.

## 1. Problem and objective

A services business receives enquiries through website forms and
Instagram-style messages. Manually reading each message, copying details
into a tracker, judging its commercial potential, and deciding what to
do next is slow and inconsistent. High-intent enquiries can be missed or
handled too late.

The product goal is to convert incoming enquiries into structured,
traceable CRM records, prioritise them consistently, and recommend the
next action while ensuring sensitive or uncertain cases are visible to a
human.

## 2. Users and needs

-   **Sales / business-development user:** needs a consolidated lead
    record, qualification details, score, reason, confidence, status,
    and activity history.
-   **Human reviewer:** needs complaints, legal or safety concerns,
    explicit requests for a person, and low-confidence cases clearly
    flagged.
-   **Prospective customer:** needs their enquiry captured accurately,
    missing critical details identified, and no fabricated prices,
    promises, or meeting availability.

## 3. Scope

### In scope

1.  Accept website-style and Instagram-style lead payloads.
2.  Normalize both channels into a common lead schema.
3.  Use Gemini to extract structured qualification data validated
    against the Pydantic schema, with retry handling for invalid or
    failed responses.
4.  Store leads, qualification data, status and activity records in the
    configured database.
5.  Detect repeated webhook events and deduplicate matching people
    across channels using available identifiers.
6.  Calculate an explainable Hot / Warm / Cold score using the
    documented 100-point rubric.
7.  Route Hot, Warm and Cold leads to consultation-booking,
    personalized-follow-up and nurture paths respectively.
8.  Flag sensitive or low-confidence leads for human review.
9.  Enforce status transitions, follow-up limits and opt-out
    restrictions in application code.
10. Record audit information and provide a repeatable evaluation
    harness.

### Out of scope for this prototype

-   Production-approved Meta / Instagram API integration.
-   Live email, WhatsApp or Instagram outbound delivery.
-   Automatic creation or confirmation of a Teams / Google Meet calendar
    booking.
-   A production-grade queueing platform, CRM user interface,
    authentication/authorization system, or deployment monitoring stack.

Follow-up and consultation actions are represented through the project's
implemented workflow/routing and simulated or recorded actions. They
must not be described as live delivery or confirmed bookings.

## 4. User workflow

1.  A website or Instagram-style event reaches the FastAPI application.
2.  The payload is normalized into a shared lead representation.
3.  The qualification agent extracts customer, company, need, budget,
    currency, timeline, decision-maker and contact fields.
4.  The application validates the structured output and retries invalid
    or failed qualification attempts according to the configured retry
    policy.
5.  The CRM service creates or updates the lead, records the inbound
    event and adds activity history. Duplicate events are idempotent;
    matching contacts can be consolidated across channels.
6.  The scoring service calculates the score, category, reason and
    confidence.
7.  The routing service selects human review, consultation booking,
    personalized follow-up or nurture. Sensitive and low-confidence
    review takes priority.
8.  Status and activity records provide a trace of the lead's progress.

## 5. Business rules

-   Score weights and Hot / Warm / Cold thresholds are defined in
    `SCORING_RUBRIC.md`.
-   The model extracts information; deterministic application code
    performs scoring, sensitive-message checks, routing and
    status-transition validation.
-   Missing information is represented as missing. The system must not
    invent customer facts, budgets, prices, commitments or meeting
    availability.
-   Opted-out leads must not receive automated follow-ups.
-   Follow-up limits and human-review restrictions are enforced by the
    service layer.
-   Synthetic data is used for evaluation.

## 6. Success measures

The prototype is evaluated using a labelled dataset of 30 synthetic
leads and a repeatable evaluation script. Measures include:

-   Classification accuracy and per-class precision / recall.
-   Hot-lead recall, to monitor whether high-intent leads are missed.
-   Field-extraction accuracy.
-   Human-review and routing correctness.
-   Duplicate-handling correctness.
-   Average processing latency and token usage where returned by the
    SDK.

Latest recorded run (Gemini 3.5 Flash Lite, 30/30 qualification runs
successful):

  Measure                              Result
  --------------------------- ---------------
  Classification accuracy              70.00%
  Human-review accuracy                96.67%
  Hot-lead recall                     100.00%
  Routing accuracy                     83.33%
  Field-extraction accuracy            90.91%
  CRM duplicate checks                    6/6
  Average latency               4.888 seconds
  Total reported tokens                30,504

Prompt comparison used six representative cases. Both prompt variants
achieved 50.00% classification accuracy and 100.00% routing accuracy on
that small subset. This is a limited comparison, not evidence of broad
prompt superiority. Token-based monetary cost was not calculated because
the report did not apply a verified model price.

## 7. Risks and mitigations

  -----------------------------------------------------------------------
  Risk                                Mitigation / current limitation
  ----------------------------------- -----------------------------------
  Incorrect extraction or             Schema validation, retry handling,
  classification                      deterministic scoring, labelled
                                      evaluation and human review for low
                                      confidence.

  Prompt injection in customer text   Treat lead content as untrusted
                                      input; scoring and routing are
                                      controlled by application logic;
                                      run the manual injection check.

  Duplicate submissions               Event idempotency and cross-channel
                                      matching using available
                                      identifiers.

  Sensitive or unhappy customers      Keyword-based sensitive checks and
  routed automatically                human-review priority.

  API rate limits or model outages    Qualification retry handling
                                      exists; repeated provider failure
                                      can still stop processing and
                                      requires operational handling.

  Privacy exposure                    Synthetic evaluation data,
                                      environment-based secrets and
                                      masking of email/phone in audit
                                      logs.

  False expectation of a live         Prototype routes/logs intended
  follow-up or booking                actions; external delivery and
                                      calendar booking are not
                                      integrated.
  -----------------------------------------------------------------------

## 8. Future improvements

1.  Integrate approved messaging and calendar providers with delivery
    receipts and retry-safe idempotency.
2.  Add a durable error/dead-letter queue and operational alerting.
3.  Expand and freeze a larger labelled validation set; improve
    warm-lead recall without reducing hot-lead recall.
4.  Evaluate prompt variants across the full dataset or repeated
    controlled runs.
5.  Calculate cost per lead using verified model pricing and actual
    token usage.
6.  Add a small sales dashboard and measure speed-to-lead and human
    handover acceptance.

## 9. AI assistance disclosure

AI coding assistance was used for development guidance, debugging
support, test interpretation and documentation drafting. The
implementation, configuration, test execution and final design decisions
were reviewed by the candidate, who should be prepared to explain the
code and trade-offs during the walkthrough.
