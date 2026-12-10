# RecurTrack: A Conversational Recurring-Payment Tracker {.unnumbered}

**Conversational AI (S1-26_AIMLCZG521), Assignment 1, Phase I: Core Implementation**

**Group 17** · **Appendix A project #17: Recurring payment tracker** · BITS Pilani WILP, M.Tech AI/ML · December 2026

| Member | Name | Registration No. | Owned module |
|---|---|---|---|
| M1 | Bharath M | 2025aa05641 | Hybrid NLP + LLM understanding (NLU) |
| M2 | Rakeshkumar Pudi | 2025aa05763 | Statement ingestion and recurring-charge detection |
| M3 | Saravanan Nallamuthu | 2025ab05285 | Dialogue manager (state, clarification, corrections, persistence) |
| M4 | Shweta Gaur | 2025aa05644 | Streamlit UI, LLM provider layer, integration and end-to-end tests |

- **GitHub repository (tag `assignment-1`):** https://github.com/2025aa05641/recurtrack_prep
- **Microsoft Stream video:** [TODO: Stream URL]

# Abstract {.unnumbered}

People lose track of subscriptions and other repeating charges because bank descriptors are
cryptic, some charges are yearly or quarterly, prices change quietly, and the same merchant
mixes subscriptions with one-off spending. RecurTrack is a task-oriented conversational
assistant that loads a (synthetic) bank statement, detects possible recurring charges with
evidence, asks the user to confirm only the ambiguous ones, accepts corrections at any time,
and produces an actionable monthly and yearly total with export. Understanding is hybrid: a
TF-IDF + logistic-regression intent classifier with rule-based entity extraction handles
74 % of turns offline at 0.99 accuracy, and only low-confidence turns (threshold 0.50, chosen
by split-half selection on a held-out set) go to Google Gemini `gemini-3.1-flash-lite` with
schema-validated JSON output. Detection, totals and every number shown are deterministic;
the LLM can never introduce a number. An explicit dialogue state machine carries context
("it", "the second one", "and in October?"), fills missing slots, reports every correction as
old → new and supports exact undo and what-if analysis. The system runs fully offline without
an API key. 207 automated tests pass (one per use case, plus negative and edge cases), with
detection precision and recall of 1.00 on clean synthetic data, recall of 1.00 with missed
payments and 0.66 under ±5-day date jitter, and a p95 offline turn latency of 3.2 ms.
