# 7. Individual Contribution Matrix (D5)

One row per student, as required by the brief. Commit/PR links and video timestamps are
filled in after the pushes and the recording.

*Table 7. Contribution matrix.*

| Member | Reg. No. | Technical contribution (owned module) | Key files / functions | Video timestamp | Demonstrated in video | Repository evidence |
|---|---|---|---|---|---|---|
| M1 Bharath M | 2025aa05641 | Hybrid NLU: classifier, entities, merchant normaliser, hybrid NLP/LLM policy with safety guard; NLU data and evaluation (threshold choice) | `nlu/hybrid.py` `HybridNLU.understand`, `missing_required_cue`; `nlu/classifier.py` `IntentClassifier`; `nlu/entities.py` `extract_entities`; `nlu/merchant_normaliser.py` `MerchantNormaliser.normalise`; `scripts/evaluate_nlu.py`, `evaluate_llm_nlu.py` | [TODO: mm:ss–mm:ss] (planned 01:00–04:30) | UC5 follow-ups, low-confidence turn going to the LLM, `evaluate_nlu` run, `pytest tests/test_m1_nlu.py` | [TODO: PR link] [TODO: commit links] |
| M2 Rakeshkumar Pudi | 2025aa05763 | Statement ingestion and validation, recurring-charge detection, monthly normalisation, evidence; synthetic data generator; detection evaluation | `detection/engine.py` `detect_recurring`; `grouping.py` `segment_group`; `recurrence.py` `is_regular`, `confidence_score`; `validate.py` `validate_row`; `explain.py`; `scripts/generate_statements.py`, `evaluate_detection.py` | [TODO] (planned 04:30–08:00) | UC1 load, E1 invalid CSV, E4 injection, `evaluate_detection` run, `pytest tests/test_m2_detection.py` | [TODO: PR link] [TODO: commit links] |
| M3 Saravanan Nallamuthu | 2025ab05285 | Dialogue manager: state machine, slot filling, reference resolution, corrections with undo, what-if, responses with number check, SQLite persistence | `dialogue/manager.py` `DialogueManager.handle_turn`; `policies.py` `resolve_targets`, `continues_previous`; `corrections.py` `set_amount`, `undo`, `what_if`; `responses.py` `safe_rephrase`; `store.py` `SessionStore` | [TODO] (planned 08:00–11:30) | UC2, UC3, UC4, UC6, session resume, `pytest tests/test_m3_dialogue.py` | [TODO: PR link] [TODO: commit links] |
| M4 Shweta Gaur | 2025aa05644 | Streamlit UI, Gemini/Groq/mock LLM provider layer with retries and circuit breaker, config and secrets handling, FastAPI, scenario runner, evidence builder, end-to-end tests | `ui/streamlit_app.py`; `llm/client.py` `LLMClient._call`; `llm/providers.py` `GeminiProvider.complete`; `config.py` `load_settings`; `api.py`; `scripts/run_transcripts.py`, `build_evidence.py` | [TODO] (planned 11:30–15:00) | App start-up, UC7 export, E6 LLM fallback, API `/docs`, `pytest tests/test_m4_integration.py tests/test_use_cases.py` | [TODO: PR link] [TODO: commit links] |

**Shared work** (all four): problem definition and use cases, architecture review, final
report, rubric check. Each member also makes one small improvement of their own in their
branch, linked in section 9 ("My commits") of their member document [TODO: add the commit link for each].

**Module balance at tag `assignment-1`** (lines of code incl. module scripts / functions /
own unit tests): M1 1,653 / 53 / 59 · M2 2,075 / 77 / 50 · M3 1,602 / 86 / 44 ·
M4 1,691 / 64 / 57 (+ 30 end-to-end tests). [TODO: re-measure at tag]
