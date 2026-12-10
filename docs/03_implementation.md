# 3. Implementation (D3)

RecurTrack is about 4,500 lines of application code in `src/recurtrack/`, 2,700 lines of
scripts (data generation, evaluation, evidence) and 1,600 lines of tests. Everything is
original code written for this project; the only libraries used are listed in
`requirements.txt` (pinned).

## 3.1 How to run

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && pip install -e .
cp .env.example .env            # optional: add GOOGLE_API_KEY; without it the app runs offline
streamlit run src/recurtrack/ui/streamlit_app.py      # or ./run_app.sh
uvicorn recurtrack.api:app --port 8000                # optional callable API
pytest -v                                             # 250 tests, offline
```

## 3.2 Code layout and ownership

*Table 3. Source files by module.*

| Module | Files (lines) | Purpose |
|---|---|---|
| Shared | `schemas.py` (150), `formatting.py` (42) | Pydantic contracts used by all modules; Indian-format money, `plural`, `join_names` |
| **M1 NLU** | `nlu/intents.py` (75), `entities.py` (221), `classifier.py` (112), `merchant_normaliser.py` (258), `hybrid.py` (226) | Intents and entities, regex extraction, TF-IDF + LR classifier, alias + fuzzy merchant matching, hybrid NLP/LLM policy |
| M1 scripts | `build_nlu_data.py` (344), `evaluate_nlu.py` (219), `evaluate_llm_nlu.py` (177) | Training data, NLP-only evaluation and threshold choice, LLM-only vs hybrid evaluation |
| **M2 Detection** | `detection/validate.py` (132), `ingest.py` (104), `grouping.py` (177), `recurrence.py` (152), `monthly.py` (108), `explain.py` (71), `engine.py` (161) | CSV validation, grouping and segmentation, interval and amount analysis, confidence and ambiguity reasons, monthly normalisation, evidence |
| M2 scripts | `generate_statements.py` (905), `evaluate_detection.py` (264) | Seeded synthetic statements with ground truth; precision/recall and stress tests |
| **M3 Dialogue** | `dialogue/state.py` (228), `policies.py` (225), `corrections.py` (176), `responses.py` (345), `store.py` (89), `manager.py` (499) | State, reference resolution and slot policies, corrections/undo/what-if, templates and number-checked rephrasing, SQLite persistence, the turn handler |
| **M4 UI + LLM + integration** | `config.py` (138), `llm/client.py` (203), `providers.py` (85), `mock.py` (76), `service.py` (73), `ui/components.py` (88), `ui/streamlit_app.py` (161), `api.py` (119) | Settings and logging, LLM client with retries/validation/circuit breaker, Gemini and mock providers, wiring, Streamlit UI, FastAPI |
| M4 scripts | `run_transcripts.py` (341), `build_evidence.py` (332), `check_secrets.py` (73), `run_app.sh` | Scenario runner and transcripts, evidence and test report, key scanner, one-click start |

## 3.3 M1: hybrid understanding

1. **Normalise** the text (lower-case, Unicode clean-up, 500-character cap).
2. **Extract entities with rules**: amounts (`₹199`, `Rs. 1,499`, `199 rupees`), months and
   years, frequencies, ordinals ("the second one", "last one"), export format, statement
   name, and merchants. Merchants are matched first by alias token sequences (longest
   first, so "JioHotstar" is not read as "Jio"), then by RapidFuzz (score ≥ 85, only for
   aliases of 5+ characters to avoid false hits).
3. **Classify the intent** with TF-IDF (word 1–2 grams + character 2–5 grams) and Logistic
   Regression (C = 10), trained on 650 templated utterances. Entities are masked before
   classification (`zmerchant`, `zamount`, `zmonth`), so the model learns "I pay zamount for
   zmerchant" rather than specific names.
4. **Decide**: if confidence ≥ 0.50 use the classifier; otherwise ask the LLM (JSON output
   validated by Pydantic; the LLM may set intent, merchants from the known list and
   frequency, never amounts). If the LLM is off or fails, keep the classifier's answer and
   mark it `nlp_fallback`.
5. **Safety guard**: state-changing intents need a cue word: cancel ("cancel", "stopped",
   "anymore", …), confirm ("yes", "ok", "correct", "haan", …) and reject ("no", "not",
   "one time", …). Everyday phrasings count as cues too ("drop", "done with", "get rid of",
   "don't need", "ditch", "nahi chahiye"). Without a cue, a classifier guess counts as unsure
   (the LLM is asked), and an LLM answer is kept but flagged `needs_confirmation`: the
   dialogue manager asks "Just to check: mark Netflix as cancelled? (yes/no)" and changes
   nothing until the user says yes (`Slot.CONFIRM_ACTION`).

**Threshold choice.** On the hand-written eval set (128 utterances, never used for
training), repeated stratified split-half selection (5 seeds × 2 halves) picks the lowest
threshold whose accepted turns reach 98 % accuracy on one half and measures it on the other.
The median choice is 0.50; on held-out halves it covers 72.7 % ± 7.6 % of turns at
96.5 % ± 4.0 % accuracy. Cross-validation on the templated training set was tried first
and picked 0.20, which is over-confident on realistic text.

## 3.4 M2: deterministic detection

Figure 4 shows the pipeline. Key rules:

- **Validation** reports each bad row with its line number and a code (`invalid_date`,
  `invalid_amount`, `missing_description`, `non_positive_amount`, `invalid_type`,
  `duplicate_txn_id`). Valid rows are still analysed. Uploads over 2 MB are refused.
- **Grouping** uses only debits (salary credits never count) and the canonical merchant from
  M1's normaliser.
- **Segmentation**: if the whole group is regular it is one series; otherwise exact-amount
  clusters that are regular become series (two regular clusters → `multiple_plans`, e.g. Jio
  ₹449 + ₹749); the rest is one-off spending (`mixed_merchant`, e.g. Swiggy orders around a
  ₹149 membership). A single charge that matches a known plan price (Amazon Prime ₹1,499) becomes
  a `single_occurrence` yearly candidate.
- **Regularity** is robust to missed payments: gaps are compared as multiples of the median
  gap; the median absolute deviation must be ≤ max(2 days, 10 %) and the worst gap ≤ max(4
  days, 35 %).
- **Confidence** = 0.4 × regularity + 0.3 × amount stability + 0.3 × occurrences (capped at
  4). A clean price step (Spotify ₹119 → ₹139) counts as fairly stable.
- **Explanations**: every candidate carries `Evidence` (transaction ids, dates, amounts,
  interval median/std, coefficient of variation), shown when the user asks "why?".

## 3.5 M3: dialogue management

- `handle_turn` runs: NLU → pending clarification? → low-confidence guard → statement check
  → reference resolution → intent handler → optional rephrase → record and save. It catches
  every exception at one boundary, so the conversation never crashes.
- **Reference resolution** (`policies.resolve_targets`): a named merchant wins (narrowed by
  amount if the user said "the ₹149 one"); then an ordinal over the last numbered list;
  then the open question; then the focus ("it", "that"); otherwise the bot asks which one,
  with numbered options. "and in October?" reuses the previous question about the focus.
- **Slot filling**: a missing statement, amount or target becomes a `Pending` question. The
  next turn is first tried as the answer ("salaried", "₹199", "the second one"), and the
  original request then continues.
- **Corrections** create a snapshot first, apply the change to immutable candidates,
  recompute the total and return a `Change` with old → new values. Undo restores the
  snapshot exactly. What-if computes savings on a copy and never changes the state.
- **Responses** are templates that carry every number. If rephrasing is on, the LLM's text
  is accepted only if it contains exactly the same set of numbers.
- **Persistence**: the full state (including undo history) is saved to SQLite after every
  turn; a corrupt record loads as "no session" instead of crashing.

## 3.6 M4: UI, LLM layer and integration

- **Config** (`config.py`): `.env` + environment (environment wins), validated by Pydantic.
  The key is a `SecretStr`; a log filter masks anything key-shaped. `gemini` without a key
  becomes `none`, with the reason shown in the sidebar. A key can also be pasted into the
  sidebar's masked field: it overrides `.env` for that browser session only (`config.with_api_key`),
  is held in memory as a `SecretStr`, the field is cleared at once and only "key set: ••••••••"
  is shown; it is never written to disk, `.env` or the session database, and never logged.
- **LLM client**: retries only temporary errors (timeout, 429, 5xx) with exponential backoff
  (max 2 retries); validates JSON against the caller's schema; counts calls, retries,
  failures and latency; and has a circuit breaker (2 failed calls → skip the LLM for 60 s).
- **Gemini provider**: `google-genai` 3.8.0, model `gemini-3.1-flash-lite`, temperature 0,
  `response_mime_type="application/json"` with the Pydantic JSON schema, 15 s timeout (the
  SDK expects milliseconds), 512 output tokens.
- **Mock provider**: deterministic keyword rules or a scripted queue of answers/errors; used
  by every test, so the suite runs offline with no key.
- **Streamlit UI**: chat with `st.chat_message`/`st.chat_input`; per-reply caption (intent ·
  source · confidence · ms); sidebar with sample picker, CSV upload, LLM toggle, provider and
  model, LLM statistics, live dialogue-state panel, new/resume session; candidates table, bar
  chart of monthly costs and CSV/Markdown download.
- **FastAPI**: `/health`, `/chat`, `/sessions/{id}/statement`, `/sessions/{id}`, sharing the
  same session store as the UI.

## 3.7 Screenshots

*Figure 5. Application start-up on BITS Prayogshala.* [TODO: insert `docs/evidence/screenshots/04_app_startup.png`]

*Figure 6. UC1, statement loaded with candidates, confidence and chart.* [TODO: insert `05_uc1_load.png`]

*Figure 7. UC4, correction with old → new total and undo.* [TODO: insert `08_uc4_correction_undo.png`]

*Figure 8. Tests passing on BITS Prayogshala.* [TODO: insert `02_tests_passing.png`]
