# Project Reflection

Building the Agentic AI Lead Automation prototype helped me understand
how an LLM can be used as one component in a larger business workflow
rather than treating the model as the entire application. I implemented
a flow that accepts website-style and Instagram-style lead data,
normalizes it, extracts structured information with Gemini and Pydantic
validation, stores it in a CRM-style database, calculates a
deterministic score, and routes the lead to the appropriate next step. I
also worked on duplicate handling, status-transition rules, follow-up
restrictions, audit logging and automated tests.

The evaluation showed strong results in some important areas: hot-lead
recall was 100%, field-extraction accuracy was 90.91%, human-review
accuracy was 96.67%, and all six isolated CRM duplicate checks passed.
However, overall classification accuracy was 70%, and warm-lead recall
was only 73%. The results show that incomplete or ambiguous enquiries
remain difficult to classify consistently. The prompt comparison covered
only six representative cases and both variants achieved the same
classification accuracy, so it is not enough to claim that one prompt is
better.

The prototype also has practical limitations. Follow-up and consultation
actions are represented by the application's routing/simulation rather
than a live messaging or calendar integration. The evaluation reports
token usage, but monetary cost per lead was not calculated. Provider
rate limits and outages can still interrupt qualification after retries,
and a production deployment would need stronger queueing, monitoring and
operational recovery.

If I continued this project, I would first improve the labelled dataset
and scoring calibration, especially for warm and ambiguous leads, while
protecting hot-lead recall. I would then add a durable failure queue,
integrate an approved messaging provider and calendar service, and
measure real speed-to-lead and handover acceptance. This project
strengthened my understanding of API integration, structured LLM output,
deterministic business rules, database reliability, testing and honest
evaluation of AI systems.
