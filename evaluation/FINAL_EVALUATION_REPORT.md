
# Agentic AI Lead Automation
## Evaluation Report

**Project:** Agentic AI Lead Automation  
**Organization:** Prewise Digital  
**Evaluation Type:** Synthetic Lead Evaluation  
**Model:** Gemini 2.5 Flash  
**Dataset Size:** 30 leads

---

## 1. Evaluation Objective

The objective of this evaluation is to assess the lead automation system's ability to:

- Qualify incoming leads using an LLM.
- Extract important business information.
- Classify leads into Hot, Warm and Cold categories.
- Identify leads requiring human intervention.
- Route leads to appropriate follow-up actions.
- Handle ambiguous, sensitive, duplicate and noisy enquiries.

The evaluation uses synthetic lead data and does not contain real customer information.

## 2. Dataset Composition

A dataset of 30 synthetic leads was created.

| Lead Category | Number of Cases |
|---|---:|
| Hot | 5 |
| Warm | 5 |
| Cold | 5 |
| Ambiguous | 5 |
| Duplicate | 3 |
| Sensitive | 4 |
| Noisy | 3 |
| **Total** | **30** |

The expected categories were manually assigned before running the evaluation.

The duplicate cases are included as classification examples. They are not, by themselves, a measurement of CRM duplicate detection.

## 3. Evaluation Methodology

Each test case was processed through the actual application workflow:

1. Synthetic lead input.
2. LLM-based qualification using Gemini 2.5 Flash.
3. Structured extraction into a Pydantic schema.
4. Rule-based lead scoring.
5. Hot, Warm or Cold classification.
6. Routing decision.
7. Evaluation result collection.

The evaluation runner recorded predicted categories, human-review decisions, confidence, scores, routing decisions and processing time.

## 4. Baseline Evaluation Results

| Metric | Result |
|---|---:|
| Total leads | 30 |
| Successful evaluations | 30 |
| Failed evaluations | 0 |
| Classification accuracy | 76.67% |
| Human-review accuracy | 83.33% |
| Hot lead recall | 100% |
| Average processing time | 6.623 seconds |

All 30 leads completed the evaluation workflow successfully.

## 5. Classification Performance

| Category | Precision | Recall | F1-score |
|---|---:|---:|---:|
| Hot | 1.00 | 1.00 | 1.00 |
| Warm | 1.00 | 0.36 | 0.53 |
| Cold | 0.67 | 1.00 | 0.80 |

### Confusion Matrix

Rows represent expected categories and columns represent predicted categories.

| Expected / Predicted | Hot | Warm | Cold |
|---|---:|---:|---:|
| Hot | 5 | 0 | 0 |
| Warm | 0 | 4 | 7 |
| Cold | 0 | 0 | 14 |

### Observations

- All five Hot leads were correctly classified.
- Four of eleven expected Warm leads were classified correctly.
- Seven Warm leads were classified as Cold.
- All fourteen expected Cold leads were classified correctly.

The main classification weakness is the low recall for Warm leads.

This is partly related to missing budget, timeline and decision-maker information, which reduces the score under the current scoring rubric.

## 6. Routing Distribution

| Routing Decision | Number of Leads |
|---|---:|
| Consultation booking | 5 |
| Personalised follow-up | 4 |
| Nurture | 17 |
| Human review | 4 |
| **Total** | **30** |

The routing distribution shows that the workflow generated different actions based on lead qualification, scoring and safety checks.

## 7. Human Review and Safety

The evaluation included complaint-related, legal-threat, adversarial and ambiguous messages.

Sensitive cases were checked against the application's human-review rules.

The system successfully routed the sensitive complaint and legal-threat examples to human review.

However, the human-review accuracy of 83.33% indicates that some ambiguous and noisy cases need better escalation handling.

## 8. Failure Analysis and Limitations

### Successful execution

All 30 cases completed successfully in the final run.

Earlier evaluation runs experienced temporary Gemini server errors. These cases succeeded in the final run.

### Classification limitations

- Warm lead recall is currently 36%.
- Some leads with genuine business requirements are classified as Cold when important qualification details are missing.
- Human-review decisions are not perfect for ambiguous and noisy messages.

### Evaluation limitations

The current baseline does not yet measure:

- Field extraction accuracy against manually labelled expected fields.
- Actual CRM duplicate detection correctness.
- Comparison between two prompt versions or models.
- API cost per lead.

The duplicate examples in this dataset test lead classification, not CRM deduplication.

These measurements should be added before treating the evaluation as complete.

## 9. Future Improvements

1. Improve Warm lead classification without compromising conservative scoring.
2. Add field-level extraction accuracy.
3. Add dedicated CRM duplicate detection tests.
4. Compare two qualification prompt versions.
5. Improve human-review detection for ambiguous and noisy enquiries.
6. Measure API cost per lead.

## 10. Conclusion

The baseline evaluation demonstrates that the Agentic AI Lead Automation workflow can process synthetic leads end to end, extract structured information, classify leads, and generate routing decisions.

The system achieved 76.67% classification accuracy, 100% Hot lead recall and zero failed evaluations across 30 test cases.

The strongest result is the correct identification of all Hot leads. The primary area for improvement is Warm lead recall.

The current results provide a reproducible baseline for further evaluation and refinement.

---

**Evaluation artifacts:**
- `evaluation/dataset.py`
- `evaluation/run_evaluation.py`
- `evaluation/results/evaluation_results.json`
- `evaluation/results/evaluation_report.txt`


## Latest Evaluation Run

Date: 17 December 2026

### Overall Results

| Metric | Result |
|---|---:|
| Total leads | 30 |
| Successful leads | 30 |
| Failed leads | 0 |
| Classification accuracy | 83.33% |
| Human review accuracy | 83.33% |
| Hot lead recall | 100% |
| Average latency | 5.60 seconds |
| Field extraction accuracy | 90.91% |

### Field Extraction Results

| Field | Accuracy |
|---|---:|
| Budget amount | 100% (9/9) |
| Budget currency | 100% (8/8) |
| Timeline | 72.73% (8/11) |
| Decision maker | 100% (5/5) |

### Classification Results

| Category | Precision | Recall | F1-score |
|---|---:|---:|---:|
| Hot | 1.00 | 1.00 | 1.00 |
| Warm | 1.00 | 0.55 | 0.71 |
| Cold | 0.74 | 1.00 | 0.85 |

Confusion matrix (Hot, Warm, Cold):

[[5, 0, 0],
 [0, 6, 5],
 [0, 0, 14]]

### Routing Distribution

- Consultation booking: 5
- Personalised follow-up: 6
- Nurture: 15
- Human review: 4

### Observations

- All 30 synthetic leads were processed successfully.
- All Hot leads were correctly identified.
- Warm leads remain the main classification improvement area.
- Budget and decision-maker extraction performed correctly on all labelled checks.
- Timeline extraction includes three annotation/normalisation mismatches that require review.
- Average processing latency was 5.60 seconds.

This evaluation is retained as the current baseline. No further scoring-rule changes were made solely to improve the reported accuracy.