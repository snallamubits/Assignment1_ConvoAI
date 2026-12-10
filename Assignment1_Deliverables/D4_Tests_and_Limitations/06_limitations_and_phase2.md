# 6. Limitations and Phase II Extension

## 6.1 Current limitations

These come from testing (`04_testing_and_results.md` §4.5) and from design choices made to
keep Phase I small and verifiable.

*Table 6. Known limitations.*

| # | Limitation | Evidence | Impact | Planned mitigation |
|---|---|---|---|---|
| L1 | Detection recall drops to 0.66 when charge dates drift by up to ±5 days | `metrics.json` → `detection.stress.date_jitter_5d` | Irregular billers may be missed | Phase II: tolerance learned from user confirmations; calendar-aware billing rules |
| L2 | Only synthetic statements; clean scores (1.00) share the generator's assumptions | `evaluate_detection.py` note | Real-world accuracy unknown | Phase II: anonymised real-format samples (bank CSV/PDF layouts) |
| L3 | The LLM path was measured with Groq `openai/gpt-oss-20b`, once | The Gemini free tier hit its daily quota at call 87 of a 384-call run; the team then measured the second supported provider, Groq, in one 128-call run | Gemini `gemini-3.1-flash-lite` (also supported, live-tested by hand) has no accuracy figure; one run gives no mean ± std | Phase II: Gemini run on a paid tier and `--runs 3` for both providers |
| L4 | "what about Netflix?" (same question, new merchant) is not understood offline | E-tests / transcripts | Bot asks to rephrase | Carry the previous turn's entities in `TurnRecord`; let the LLM resolve |
| L5 | Unknown merchant names (not in `merchant_aliases.json`) are not recognised as names | E7 ("Hulu") | Bot offers a list instead of "not found" | Capitalised-token heuristic + LLM extraction; grow aliases from user corrections |
| L6 | Short questions can look like commands ("netflix monthly?" → set frequency) | `04` limitation 5 | Harmless (confirms), but surprising | Cancel/confirm/reject already need a cue word (or an explicit yes/no question when the LLM proposes them); extend the same yes/no check to frequency and amount changes |
| L7 | English only | eval set | Code-mixed users (Hinglish/Thanglish) get more LLM calls | Phase II: code-mixed training data |
| L8 | Single user, local SQLite sessions, no authentication | `store.py` | Not multi-tenant | Phase II: per-user sessions, auth, encrypted storage |
| L9 | The classifier is trained on templates (650 utterances) | `evaluate_nlu.py` | NLP-only accuracy 0.875 on realistic text | Add logged, anonymised real utterances; retrain |
| L10 | Latency measured on the development Mac | `metrics.json` → `latency.machine` | Numbers may differ on Prayogshala | Re-run `build_evidence.py` on Prayogshala [TODO] |

## 6.2 Phase II extension (same repository)

The architecture was built so that each of these is an addition, not a rewrite.

| Extension | Course topics | Where it plugs in |
|---|---|---|
| **Renewal reminders and planning agent**: "remind me 3 days before the Prime renewal", with a mock calendar tool and a plan → act → confirm loop | Tools, planning, agents (L9–L12) | New intent + tool layer next to `corrections.py`; uses `Evidence.dates` to predict the next charge |
| **RAG over cancellation guides**: "how do I cancel JioHotstar?" answered from a small mock help-centre corpus, with citations | Retrieval and RAG (L5–L8) | New `retrieval/` module; responses keep the number check and add source links |
| **Learning from corrections**: confirmed/rejected charges and amount corrections update merchant aliases and detection tolerances per user | Memory, evaluation | `merchant_aliases.json` overlay per user; re-run detection with learned tolerances |
| **Real statement formats**: PDF/Excel statements converted to rows, more bank layouts | Input preprocessing | New ingest adapters before `validate.py`; same `Transaction` contract |
| **Code-mixed language** (Hinglish/Thanglish) | NLU | More training data; LLM path already handles it |
| **Evaluation and AgentOps**: larger LLM eval with repeated runs, cost tracking per turn, a dashboard of fallbacks and circuit-breaker events | Evaluation, AgentOps (L13–L16) | `LLMStats` already counts calls, retries, failures and latency; export to a metrics store |
| **Security and governance**: per-user auth, PII redaction for uploaded statements, an audit log of every change | Security, governance | `undo_stack` already records every change with a description; persist as an audit trail |
