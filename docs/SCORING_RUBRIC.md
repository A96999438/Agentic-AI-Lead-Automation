# Lead Scoring Rubric

**Project:** Agentic AI Lead Automation\
**Purpose:** Prioritise enquiries for a technology-services business
using explicit, explainable signals.

## Score composition (100 points)

  ------------------------------------------------------------------------
  Signal                                     Maximum Rule
  --------------------- ---------------------------- ---------------------
  Business need                                   25 25 when a need is
                                                     clearly described
                                                     (25+ characters); 15
                                                     when a need is
                                                     present but brief; 0
                                                     when absent.

  Budget                                          20 20 when a positive
                                                     numeric budget is
                                                     extracted; otherwise
                                                     0. Currency is stored
                                                     separately when
                                                     available.

  Timeline                                        20 20 for
                                                     urgent/near-term
                                                     signals; 15 for a
                                                     medium-term timeline;
                                                     10 for a long-term
                                                     timeline; 5 when a
                                                     timeline is mentioned
                                                     but unclear; 0 when
                                                     missing or explicitly
                                                     undecided.

  Decision-making                                 15 15 when the lead
  authority                                          confirms they are the
                                                     decision-maker; 3
                                                     when they are not; 7
                                                     when unknown.

  Contact completeness                            20 Name: 5; email: 8;
                                                     phone: 7. Points are
                                                     additive.

  **Total**                                  **100** Sum of the five
                                                     signal scores.
  ------------------------------------------------------------------------

## Classification thresholds

-   **Hot:** 70--100
-   **Warm:** 40--69
-   **Cold:** 0--39

The thresholds are deterministic application logic, not an LLM decision.
The model extracts structured information; Python scoring rules
calculate the score and category.

## Human-review override

A lead is flagged for human review when the message contains a
configured complaint, legal-threat, fraud, harassment/abuse, or explicit
human-assistance signal, or when extraction confidence is below 0.60.
Human-review routing takes priority over ordinary score-based routing.

## Routing policy

  Condition              Route
  ---------------------- --------------------------
  Human-review flag      `human_review`
  Hot and not flagged    `consultation_booking`
  Warm and not flagged   `personalized_follow_up`
  Cold and not flagged   `nurture`

The current project records/routes the intended action in its workflow.
It does not establish a live Teams/Google Meet booking integration or a
production outbound messaging integration; these are deployment
extensions.

## Why this rubric fits a services business

Services enquiries need a real business problem, a plausible ability to
fund the work, a timeframe, access to a decision-maker, and enough
contact information for a sales conversation. The rubric gives the
strongest combined weight to business need, budget, and timeline (65
points), while still recognising authority and practical follow-up
readiness. Missing information receives conservative points rather than
being guessed.

## Assumptions and limitations

-   A positive numeric budget is treated as a budget signal; the system
    does not judge whether it is sufficient for a particular service or
    invent pricing.
-   Text-length and keyword rules are simple heuristics. They are
    explainable but may not capture nuance.
-   The rubric is a prototype policy and should be calibrated using
    real, consented business outcomes before production use.
-   The category is separate from the human-review flag: a complaint may
    have a numerical score but must still be sent to a person.
