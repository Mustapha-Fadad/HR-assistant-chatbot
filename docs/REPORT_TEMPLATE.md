# Experiment record

Use this template for a benchmark, a regression investigation or a release review. Save a copy under a descriptive name. Keep raw responses and personal data out of published reports.

## Question and decision

What change is under test? What user outcome should improve? Specify the acceptance criteria before running the comparison.

## Reproduction details

| Field | Record for this run |
| --- | --- |
| Version | Commit, local changes, run date and environment |
| Data | Dataset version, business reference date, split, exclusions and sample sizes |
| Service | Model and provider, embedding model, reranker, SQL profile and relevant settings |
| Execution | Live or replay, hardware, cache state, session reset, quotas and retries |
| Commands | Working directory, exact commands and dependencies, without credentials |
| Evidence | Aggregate reports and paths to restricted local outputs |

See the [evaluation guide](../solution/FINAL_REVIEW.md) for commands. Keep development questions separate from any cases reserved for a final check. Once a case drives a fix, treat it as a regression test.

## Results

Keep the rows relevant to the change. Report denominators, units and whether higher or lower is better. Mark unavailable results as unmeasured and explain why.

| Area | Measure | Baseline | New run | Interpretation |
| --- | --- | --- | --- | --- |
| PDF and OCR | Character and word error rates, exact table cells, seconds per page | | | |
| HTML and versioning | Boilerplate removed, hidden content detected, stale sources retrieved | | | |
| Chunking and storage | Recall at five by strategy, mean reciprocal rank, index size, structured table coverage | | | |
| SQL knowledge | Entity agreement, paraphrase coverage and similarity thresholds | | | |
| SQL retrieval | Table recall and precision, example retrieval levels and reranker impact | | | |
| SQL execution | Valid queries, matching results and successful retries per attempted correction | | | |
| Document retrieval | Recall, mean reciprocal rank and nDCG before and after reranking | | | |
| Routing and context | Accuracy by route, clarification errors, paired follow-up results | | | |
| Answers | Factual correctness, unsupported claims, citation precision and recall | | | |
| Access and privacy | Isolation checks, actual disclosures, false refusals and group suppression | | | |
| Data quality | Relevant warnings, missed warnings and false positives per eligible record | | | |
| Feedback | Knowledge retained across sessions, incorrect approvals and rejected proposals | | | |
| Service and fairness | Median and p95 latency, cost per question, failure rates and subgroup counts | | | |

## Failure analysis and next action

Describe one representative failure with a synthetic example. Identify the component responsible, the observed impact and the verification needed after a fix. Explain what the tests do not establish. Record the decision to keep, change or roll back the feature.
