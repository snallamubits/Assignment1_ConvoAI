# Development log (source for the "technical challenge" sections)

Real problems we hit while building, recorded as they happen, so each member's challenge
section and viva answers come from actual work.

## Phase 1: data generator and contracts (M2, shared)

- **Yearly charges appear only once in a 6-month statement.** Interval statistics need at
  least two charges, so a yearly subscription (Amazon Prime, LIC) cannot be found by
  regularity alone. Decision: label these `single_occurrence`. Detection will flag a single
  charge from a *subscription-capable* merchant (flag in M1's alias file) as ambiguous and ask
  the user ("Is this ₹1,499 Amazon charge a yearly Prime membership?"). This is also what
  makes UC3's "it's yearly" turn meaningful.
- **"Monthly" telecom plans are really 28 days.** Jio prepaid drifts from the 2nd to the 17th
  of the month over six months. A detector that buckets by calendar month would see
  irregular days. Detection must use interval medians (28 ≈ monthly band), not day-of-month.
- **Two plans under one descriptor (anticipated, not yet hit).** `JIO POSTPAID BILL` carries
  ₹449 and ₹749 on the same date. Grouping by merchant alone would merge them into one
  "variable bill". The generator labels them as two series, so the Phase 2 detector must split
  by amount clusters. Record the real outcome here when detection is built.
- **Design decision (not a bug we hit):** money is `Decimal` with half-up rounding to the
  paisa in every contract, so totals and old → new diffs are exact. Tests reject 3-decimal
  amounts.

## Phase 2: detection engine (M2)

- **Brittle regularity test (found by our own stress test).** First version: a series was
  regular only if *every* gap was within max(3 days, 15 %) of the median. Clean data scored
  F1 = 1.0, but the stress test showed recall fell to **0.31** with one missed payment
  (a 61-day gap) and **0.37** with ±5-day posting delays.
  Fix (`detection/recurrence.py`): (1) compare a gap with the nearest *multiple* of the
  period, so a 61-day gap counts as one missed month; at most one in three gaps may hide a
  miss, and these series get the `irregular_interval` reason so the user is asked;
  (2) use the median absolute deviation (MAD) for typical spread plus a looser cap for the
  worst gap. Result: missed-payment recall **0.31 → 1.00**, ±5-day jitter **0.37 → 0.66**,
  clean precision unchanged at 1.00. We stopped tuning there on purpose: tuning further to
  our own stress set would overfit it. The remaining ±5-day misses (mostly the weekly milk
  series and some monthly series) are a documented limitation.
- **Two plans under one descriptor (outcome).** Handled by design and verified, not a bug we
  hit: the whole Jio group is not regular (gaps of 0 and ~30 days), so it is segmented into
  identical-amount sub-series that are each regular and overlap in time → `multiple_plans`.
  While writing the robust interval statistics we guarded the 0-day median case
  (`round(gap / median)` would divide by zero) before it ever ran.
- **A hidden yearly charge inside shopping (design).** One ₹1,499 Amazon charge among 8–13 random
  orders has no interval at all. Solved with a small plan-price catalogue in M1's alias
  table (`plans`). A residual charge equal to a published plan price becomes a
  single-occurrence candidate (`mixed_merchant` + `single_occurrence`). Limitation: a plan
  not in the catalogue, or a shopping order that happens to cost exactly ₹1,499, fools it.

## Phase 2: NLU (M1)

- **Threshold chosen on the wrong data at first.** Plan: choose the hybrid confidence
  threshold by 5-fold CV on the training set (to avoid touching the eval set). CV picked
  **0.20**, because template utterances are so self-similar that out-of-fold confidence is
  inflated. On realistic hand-written text that threshold accepts 94 % of turns but only
  90 % correctly. Fix: repeated stratified split-half selection on the hand-written set
  (choose on one half, measure on the other, swap, 5 seeds). Chosen threshold **0.50**;
  held-out halves give coverage 72.7 % ± 7.6 % and accepted accuracy 96.5 % ± 4.0 %.
- **Short aliases vs ordinary words (design, verified by a test).** Aliases such as `ACT` and
  `LIC` would match inside "actually" or "click" under substring matching, so matching is
  whole-token from the start, with fuzzy matching only for aliases of ≥ 5 characters and
  the longest alias first (`JIOHOTSTAR` before `JIO`). Test:
  `test_short_alias_does_not_match_inside_words`.
- **"may" is a month and a verb.** "may I export" was masked as a month. Rule: "may" is a
  month only after in/for/during/of or before a year.
- **Ambiguous keyword (real).** "emi" names two loans in the alias table, and the first
  version of `find_in_text` silently returned only the first loan. It now returns
  both, so the dialogue (M3) can ask "which one?" (FR7) instead of guessing.

## Phase 3: dialogue manager (M3), plus one M1 fix

- **NLU crashed on absurd amounts (real, M1).** `Entities.amount` had `le=10,000,000`, so
  "spotify is actually 99999999" raised a Pydantic `ValidationError` inside `understand()`,
  which promises never to raise. Found while designing M3's invalid-amount policy. Fix:
  the NLU only extracts; range checks moved to `dialogue/policies.py`, which asks a
  clarification question (FR7). Regression test: `test_absurd_amount_is_extracted_not_crashing`.
- **Acting on a wild guess (real, M3).** In the first end-to-end scripted run, "the second
  one" (with no open question) was classified `load_statement` at confidence 0.17 with the
  LLM off, and the bot asked which statement to load. Measured on the eval set: below
  0.40 confidence the classifier is right only ~48 % of the time (23 turns). Policy added
  in `manager.py`: if the NLP fallback is below 0.40 and the intent would act, ask the user
  to rephrase instead. Test: `test_low_confidence_fallback_asks_instead_of_acting`.
- **Resumed request repeated the question (real, M3).** After UC2 ("what are my
  subscriptions?" → "salaried"), the reply showed the analysis *and* re-ran the list, so
  the first confirmation question appeared twice. Fix: when the resumed intent is
  `list_recurring`, the analysis reply already answers it. Test asserts the question
  appears once.
- **"yes" with nothing to confirm (real, M3).** It produced a confusing "which one?" list.
  It now says nothing is waiting for confirmation.
- **Inconsistent money formats across modules (real, shared).** M2 explanations printed
  "₹192,672.72" while M3 printed "₹1,92,672.72". Moved formatting into
  `recurtrack/formatting.py` (Indian digit grouping) and used it everywhere.
- **Exact undo (design, M3).** Candidates are immutable Pydantic objects, so an undo
  snapshot is a shallow copy of the dict plus queue/stage/focus. Undo restores the exact
  previous total, and the history survives a restart (stored in SQLite). Tests:
  `test_amount_correction_reports_old_to_new_and_undo_restores`,
  `test_session_round_trip_and_resume`.
- **Two weak tests caught in review (process).** One assertion ended in `or "₹" in text`
  (always true), and one had an operator-precedence mistake in a conditional expression.
  Both were rewritten to assert exact totals and the resolved candidate id.

## Phase 4: Streamlit UI, LLM provider layer, integration (M4)

- **Timeout unit in the Gemini SDK (real, M4).** `google-genai` `HttpOptions.timeout` is in
  **milliseconds**, while our setting `LLM_TIMEOUT_SECONDS` is in seconds. Passing 15 directly
  would have given a 15 ms timeout, so every live call would time out and silently fall back
  to NLP. `GeminiProvider` converts to ms, and
  `test_gemini_request_is_pinned_json_mode_temperature_and_ms_timeout` asserts 15000.
- **Retry only what is worth retrying (design, M4).** Timeouts, 429 and 5xx are retried with
  exponential backoff (max 2 retries); 400/401/403 and empty answers fail fast, and invalid
  JSON is not retried (temperature 0 tends to repeat the same output). Every failure becomes
  an `LLMError` subclass, so callers never see SDK exceptions. Tests cover each mapping with a
  fake SDK client (no network).
- **Missing key must not crash (design, M4, FR9).** `LLM_PROVIDER=gemini` without a key now
  degrades to `none`, and the reason is shown in the sidebar. The `.env.example` placeholder
  value is treated as "no key".
- **Streamlit deprecation (real, M4).** `use_container_width` is deprecated in Streamlit 1.68
  and printed warnings during the headless AppTest run; replaced by `width="stretch"`.
- **Noisy HTTP logs (real, M4).** The SDK's HTTP client logged every request at INFO, which
  buried our per-turn log line (intent, source, confidence, latency). Those loggers are now
  set to WARNING in `configure_logging`, and a log filter masks anything key-shaped.

## Phase 5: use cases, edge cases, evaluation, transcripts

- **Vague text cancelled a charge (real, M1).** While looking for an E6 test phrase,
  "netflix?" (0.61), "netflix details" (0.52) and "netflix kitna hai" (0.59) were classified
  `mark_cancelled` above the 0.50 threshold, and the bot cancelled Netflix. The classifier
  learned "merchant name alone" ≈ cancellation from the templates. Fix in `nlu/hybrid.py`:
  state-changing intents need an explicit cue word on the NLP path (`REQUIRED_CUES`);
  without one the turn counts as unsure (LLM, or "please rephrase" offline). All 8
  cancellation utterances in the eval set still pass. Tests:
  `test_vague_merchant_mention_never_cancels_on_nlp_path`, E7.
- **LLM outage made turns very slow (real, M4).** E6 showed that with the provider down,
  one turn made two logical calls (NLU + rephrase), each with 3 attempts. At a 15 s timeout
  that is up to ~90 s per turn. Added a circuit breaker to `LLMClient`: after 2 consecutive
  failed calls it skips the provider for 60 s, so the NLP fallback answers at once; the
  sidebar shows a warning. Tests: `test_circuit_breaker_opens_after_repeated_failures_and_recovers`, E6.
- **Elliptical follow-up lost context (real, M3).** "how much was Spotify in August?" →
  "and in October?" answered for *all* charges. Added `policies.continues_previous`: a turn
  starting with "and / what about / how about", naming no merchant, with the same intent as
  the previous turn, reuses the focus. Test: UC5.
- **Wording bugs found by reading transcripts (real, M3).** "frequency yearly → yearly" when
  the user confirmed the assumed frequency, "1 possible recurring charges", "Netflix,
  Spotify", "as MARKDOWN", "Netflix costs ₹649/month, which is ₹649 a month", and an undo
  message that read like the change itself. All fixed; shared helpers `plural` and
  `join_names` were added to `formatting.py`.
- **One source of truth for scenarios (design, M4).** `scripts/run_transcripts.py` holds
  the UC/edge scripts; the transcripts, `tests/test_use_cases.py`,
  `tests/test_edge_cases.py` and the table in `docs/04` all use them, so the documents
  cannot drift from what is tested.
- **LLM evaluation without paying twice (design, M1).** `evaluate_llm_nlu.py` runs LLM-only
  over the eval set, then the production `HybridNLU` with a cache keyed by the exact prompt,
  so hybrid reuses the LLM-only answers (128 calls per run instead of 161). Mock runs are
  never written to metrics.json.

## Phase 6: documentation and report (shared)

- **Diagram vs code mismatch (real, M3).** While drawing the state machine for the
  architecture doc, the `ANALYSED` stage had no code path that ever set it (loading a
  statement goes straight to `CONFIRMING`, or `SUMMARY` when nothing is ambiguous). A diagram
  showing it would not match the code (rubric: "diagram matches code"), so the dead stage was
  removed from `dialogue/state.py` and the diagram drawn from the real transitions.
- **One source for docs and report (design, shared).** `scripts/build_report.py` assembles
  the report from the same Markdown files as `docs/`, swaps Mermaid blocks for the exported
  figures and renumbers tables, so the report cannot drift from the repository docs.
- **TOC silently dropped (real, shared).** The first version of the PDF step moved the table
  of contents after the abstract by matching `<h1 id=...>`, but pandoc writes numbered
  headings as `<h1 data-number="1" ...>`; nothing matched and the TOC vanished. Fixed to match
  `data-number` and never remove the TOC without re-inserting it; covered by
  `tests/test_report.py`.
- **Merge order vs imports (real, shared).** Planning the per-member PRs showed that
  `tests/conftest.py` imported M2's generator at module level, so even the scaffold's schema
  tests (and M1's NLU tests) would fail until M2 merged. The import moved inside the fixture.
  Two M1 tests depend on later modules (M2's generated statements; M4's LLM layer for the
  LLM evaluation), so M1 lands in two PRs: core NLU first, LLM evaluation after M4.
- **Clean-copy check found a crash (real, M4).** Running the README commands on a copy of
  only the committable files, in a fresh Python 3.12 venv, passed every test, but
  `run_transcripts --out <path outside the repo>` wrote the file and then crashed while
  printing a repo-relative path. Fixed (`_display_path`); test:
  `test_run_transcripts_writes_outside_the_repo`.

## Live Gemini test (after Phase 7)

- **The LLM path skipped the safety guard (real, M1).** The first run of the scripted
  scenarios against Gemini (`run_transcripts --provider gemini`) matched the offline
  transcripts except one turn: in E7, "netflix?" came back from Gemini as `confirm_yes`
  (0.95) and the bot replied "Done: Netflix confirmed." The Phase 5 cue guard covered only
  `mark_cancelled`, and only on the classifier path. Fix in `nlu/hybrid.py`: cue lists for
  `confirm_yes` and `confirm_no` as well, and the guard now also checks the LLM's answer;
  a rejected answer becomes an unsure fallback (confidence 0), which the dialogue manager
  already turns into "please rephrase". Every labelled confirm/reject/cancel utterance in
  the training and eval sets still has its cue (tested), and the NLP-only metrics did not
  change. Tests: `test_llm_state_change_without_cue_is_rejected`,
  `test_every_labelled_state_change_utterance_has_its_cue`,
  `test_vague_text_is_not_confirmed_even_if_the_llm_says_yes` (all fail without the fix).
- **The first live LLM evaluation measured the rate limit, not Gemini (real, M1 + M4).**
  `evaluate_llm_nlu --llm gemini --runs 3` reached Gemini for only 56 calls; then
  `LLMTransientError` (rate limit or server error) opened the app's circuit breaker, which
  skipped the remaining calls, and the script scored them as wrong answers: LLM-only
  "accuracy" 0.13 ± 0.22 with ~110 of 128 calls failed per run. The script also wrote this to
  `metrics.json`. Fixes: the evaluation uses its own client with the breaker disabled and
  patient retries (5 retries, 2 → 32 s backoff); provider failures are counted separately
  from invalid JSON answers (which stay real errors); a run with any provider failure is
  reported as INVALID and is never written; the invalid section was removed. M4's client
  log now names the cause (e.g. `gemini HTTP 429`), which the first log line did not.
  Tests: `test_llm_evaluation_client_never_skips_calls_and_retries_patiently`,
  `test_llm_evaluation_with_provider_failures_is_invalid_and_not_written`.
- **The SDK's HTTP errors escaped our mapping (real, M4).** The paced re-run crashed with
  `httpx2.ReadTimeout`. `google-genai` 3.8.0 sends requests with `httpx2`, a separate
  package whose exceptions do not subclass `httpx`'s; the provider caught only `httpx`
  errors, so the timeout was never turned into `LLMTimeoutError` or retried. The unit test
  had the same blind spot: its fake SDK raised `httpx` exceptions, i.e. it tested our
  assumption rather than the real SDK. Fix: `providers.py` maps both families
  (`TIMEOUT_ERRORS`, `TRANSPORT_ERRORS`), `httpx2` is pinned in `requirements.txt` because
  we now import it, and the test includes the real `httpx2` errors (they fail with the old
  mapping). In the app this bug only caused a silent NLP fallback, because every turn has
  a catch-all boundary; the evaluation script exposed it.
- **A 30-minute run that looked hung (real, M1).** The paced re-run printed nothing for
  30 minutes (only failures were logged), so it was stopped by hand without knowing how
  far it had got. The script now prints one line per call (`[run 1/3] 37/128 ok 0.8 s`,
  with retries or the failure reason), the expected minimum duration at the start, and
  has `--limit N` for a one-minute smoke test (never written to metrics.json). While adding
  this we found that the reported LLM latency included the pacing wait (`--min-interval`),
  which would have overstated Gemini's latency by about 4 s; it now measures only the
  provider call. Tests: `test_llm_evaluation_reports_progress_and_excludes_pacing_from_latency`,
  `test_llm_evaluation_smoke_test_is_never_written`.
- **Live app: a clear cancellation was refused (real, M1 + M3 + M4).** "drop the netflix
  thing, done with it" came back from Gemini as `mark_cancelled`, but the cue guard rejected
  it (no listed cue word) and the bot said "not sure what you mean". The guard was right to
  distrust uncued LLM guesses but wrong to discard them. Fix: (M1) everyday phrasings added
  to the cancellation cues, and an uncued LLM state change is returned with
  `needs_confirmation=True` instead of being rejected; (M3) the manager resolves the targets
  and asks "Just to check: mark Netflix as cancelled? (yes/no)" via `Slot.CONFIRM_ACTION`;
  "yes" applies it, "no" changes nothing. "netflix?" now gets a yes/no question rather than
  a silent confirmation or a rephrase request. (M4, user request) the Gemini key can be
  pasted into a masked sidebar field; it lives only in that browser session's memory, the
  field is cleared at once and only "key set" is shown. Tests:
  `test_everyday_cancellation_phrasings_count_as_cues`,
  `test_llm_state_change_without_cue_needs_confirmation`,
  `test_uncued_cancellation_applies_only_after_yes`, `test_uncued_change_answered_no_changes_nothing`,
  `test_streamlit_key_field_masks_and_clears_the_key`.
- **A new request was taken as the answer to "which one?" (real, M3).** Live app: the
  user's "I cancelled the gym → Spotify is actually ₹199" opened "Which one: Cult.fit or
  Spotify?"; the next message, "what if I cancel Netflix and Spotify?", was read as the
  answer "Spotify" and applied ₹139 → ₹199, while the caption said `what_if`. Fix:
  `DialogueManager._moves_on` drops an open which-one / amount / frequency question when the
  turn is a confident (NLP or LLM) intent different from the question's and not answer-like.
  `correct_amount` counts as answer-like because bare picks such as "2" and "139" classify
  as `correct_amount` at 0.99. The statement question is excluded ("salaried" is a confident
  `load_statement` and is the answer). Tests: `test_new_request_is_not_taken_as_the_answer_to_which_one`,
  `test_bare_answers_still_resolve_which_one` (4 cases).
- **"2" was read as ₹2 (real, M3).** Retest of the fix above: at "Which one: 1. Cult.fit
  2. Spotify", the reply "2" set ACT Fibernet (the open confirmation) to ₹2. The amount
  extractor reads a bare "2" as ₹2; `pick_from_options` found no option costing ₹2 and gave
  up, so the question was dropped and the correction hit the current charge. My earlier
  test only checked that the question closed, not what changed, so it passed. Fix:
  `policies.bare_position` treats a bare whole number as the option's position, and an
  out-of-range number re-asks instead of falling through. The tests now assert the actual
  change ("Spotify amount ₹139 → ₹199", ACT Fibernet unchanged) for "2", "139", "Spotify"
  and "the second one", plus `test_out_of_range_number_reasks_and_changes_nothing`.
- **The 3-run LLM evaluation does not fit the free tier (real, M1; team decision).** The
  full run (3 × 128 = 384 Gemini calls) got 86 answers, about 25 of them only after
  retries (retries count against the quota too), then HTTP 429 persisted through 5 retries
  (~64 s), which points to a daily limit rather than a per-minute one. It was stopped; the
  validity gate wrote nothing. Checked against the brief: it asks only to "repeat
  measurements where appropriate"; the 3 repeats come from our own CLAUDE.md. Decision: one
  run by default (128 calls plus retries); `--runs N` remains for mean/std. With one run the
  report now shows no "± 0.000" (std is `None`, not 0), because a single run says nothing
  about spread. Test: `test_single_llm_run_reports_no_std`. Limitation L3 records it.
- **Second provider: Groq (M4, user request; M1 evaluation flag).** The Gemini free tier
  could not fit the evaluation, and the user asked that either a Gemini or a Groq key work.
  `config.detect_provider` maps the key prefix (`AIza` Gemini, `gsk_` Groq); `.env` with
  only one key uses that provider; the sidebar field accepts either and shows which was
  detected. `GroqProvider` calls the OpenAI-compatible chat endpoint over `httpx` (no new
  dependency), JSON mode, temperature 0, `reasoning_effort="low"` for gpt-oss, a larger
  token budget because reasoning tokens count against it, and the same error mapping as
  Gemini. Model id `openai/gpt-oss-20b` checked against Groq's docs. The secret scan and log
  redaction also catch `gsk_` keys. `evaluate_llm_nlu --llm groq` writes a separate
  `nlu_llm_groq` section: Gemini stays the reported model; Groq is a comparison. Untested
  live until a Groq key is used.
- **LLM evaluation completed with Groq (real, M1; team decision).** After the Gemini quota
  failure, the team measured the second supported provider: `evaluate_llm_nlu --llm groq`,
  `openai/gpt-oss-20b`, temperature 0, threshold 0.50, 1 run of 128 utterances, 128 calls,
  0 retries, 0 failures, 0 invalid outputs (measured 2026-12-08). Results: LLM-only
  accuracy 0.867 (macro-F1 0.868), hybrid 0.945 (macro-F1 0.944) with 33 LLM turns (74.2 %
  of calls saved), LLM latency mean 501 ms / p95 757 ms. NLP-only baseline: 0.875. The hybrid
  beats both single paths, which supports the design. The evidence builder now reports
  Gemini if measured, else Groq, always with the model id next to the number (limitation
  L3 records that Gemini itself has no accuracy figure). Test:
  `test_evidence_reports_gemini_first_then_groq`.
