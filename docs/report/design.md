# Design Choices and Reproducibility

## Key design decisions and trade-offs

| Decision | Chosen | Main alternative | Trade-off accepted |
|---|---|---|---|
| Who decides numbers | Deterministic Python (`Decimal`), LLM never produces a number | LLM reads the statement | Less flexible on unseen statement layouts; in return results are exact, reproducible and explainable |
| Understanding | Classifier first, LLM below 0.50 confidence | LLM for every turn | Classifier errors on unusual phrasing (mitigated by the threshold and cue-word guard); 74 % fewer LLM calls, works offline |
| Threshold selection | Split-half selection on hand-written data | Cross-validation on templated training data | Uses the eval set for selection (reported on held-out halves); CV picked an over-confident 0.20 |
| Dialogue control | Explicit state machine + confirmation queue + global intents | LLM keeps the conversation in its prompt | More code, but every state is visible, testable and safe from injected text |
| Corrections | Immutable candidates + snapshots | In-place edits with reverse operations | Small memory cost per change; undo is exact |
| LLM integration | One client (retries, validation, circuit breaker) + thin providers + mock | SDK calls scattered across modules, or a framework | Own code to maintain; tests run offline in ~3 s |
| Prompt-injection defence | No statement text in prompts; delimiters; strict schema; merchants from a list | Rely on the model to ignore injected text | The LLM cannot use descriptor text even when it would help |
| Persistence | SQLite (stdlib) | Redis / server database | Single-user; enough for resumable sessions with no extra service |

## How the pre-trained components work and why they fit

- **TF-IDF + Logistic Regression (scikit-learn 1.9.1).** TF-IDF turns a sentence into
  weighted word and character n-gram counts; logistic regression learns one weight per
  feature per intent and outputs a probability for each intent with a softmax. The highest
  probability is our confidence. It fits because intents in this task are signalled by a
  few phrases ("what if", "cancelled", "it's yearly"), it trains in under a second, runs in
  0.07 ms per turn on a CPU and gives a probability we can threshold.
- **Google Gemini `gemini-3.1-flash-lite` (google-genai 3.8.0).** A hosted large language
  model called only for unsure turns. We use JSON mode with a response schema (the model is
  constrained to emit JSON of the requested shape), temperature 0, a 15 s timeout and at most
  512 output tokens. It fits because it handles paraphrases and indirect wording the
  classifier has not seen, at low cost and latency.
- **RapidFuzz 3.14.7.** Fast edit-distance similarity (0–100) used to match misspelt merchant
  names ("NETFLX") to known aliases.

## Reproducibility

| Item | Value |
|---|---|
| Python / OS | Python 3.12.13; development on macOS (arm64); target BITS Prayogshala [TODO: record its OS/Python from `versions.txt` there] |
| Library versions | Pinned in `requirements.txt`; recorded in `docs/evidence/versions.txt` |
| LLM | Provider Google Gemini, model id `gemini-3.1-flash-lite` (pinned in `.env.example`), SDK `google-genai` 3.8.0, temperature 0, JSON mode with schema, max 512 output tokens, timeout 15 s, 2 retries |
| Quantisation | Not applicable: hosted API model; the classifier is a full-precision scikit-learn model on CPU |
| Inference framework | `google-genai` (LLM); scikit-learn (classifier); no GPU |
| Batch size | 1 (one user turn per request); evaluations run sequentially |
| Seeds | Statements 17; NLU training data 17; classifier `random_state` 0; detection stress tests 1–5; threshold split-half seeds 0–4 |
| Test workloads | 3 statements (80/116/133 rows, Jun–Nov 2026) + 4 edge files; 650 training and 128 held-out NLU utterances; 14 scripted conversations; 207 pytest tests |
| Measurement procedures | Detection: series-level matching (Jaccard ≥ 0.5 on transaction ids) vs ground truth; stress tests mean ± std over 5 seeds. NLU: accuracy and macro-F1 on the held-out set; LLM-only and hybrid repeated 3 times (mean ± std). Latency: `time.perf_counter` around `DialogueManager.handle_turn`, every scenario turn × 5 repetitions, p50/p95 |
| Commands | `python -m scripts.evaluate_detection`, `python -m scripts.evaluate_nlu`, `python -m scripts.evaluate_llm_nlu --llm gemini --runs 3`, `python -m scripts.build_evidence` |
