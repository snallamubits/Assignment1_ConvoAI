### M1: Hybrid NLP + LLM understanding (Bharath M, 2025aa05641)

#### Responsibilities

- Turn each user message into a typed `NLUResult`: one of 16 intents, the entities (merchants, amount, frequency, month and year, ordinal, export format, statement name), a confidence, and the path that decided (`nlp`, `llm`, `nlp_fallback`, `rule`).
- Map noisy bank descriptors (`NETFLIX DI SI 845912 MUMBAI`) and user mentions ("netflx") to canonical merchants. M2 uses this for grouping.
- Decide when the LLM is needed (confidence below 0.50) and enforce the trust boundary: the LLM never supplies amounts or dates, and only names merchants from a known list.
- Stop vague text from cancelling, confirming or rejecting a charge (the cue-word guard), whichever path decided.
- Produce the training and evaluation data and the evaluation scripts that chose the threshold.

#### Files and key functions

| File | Lines | Class / function | What it does |
|---|---|---|---|
| `src/recurtrack/nlu/intents.py` | 78 | `Intent`, `NLUSource`, `Entities`, `NLUResult` | The 16 intents and the immutable result every turn produces |
| `src/recurtrack/nlu/entities.py` | 221 | `normalise_text`, `extract_amount`, `extract_frequency`, `extract_month`, `extract_ordinal`, `extract_export_format`, `extract_entities`, `mask_entities` | Regex slot extraction; masking of slot values before classification |
| `src/recurtrack/nlu/merchant_normaliser.py` | 258 | `MerchantNormaliser.normalise`, `find_in_text`, `_best_fuzzy`, `from_json`, `info`; `clean_descriptor`, `default_normaliser` | Alias-table matching (token sequence, then RapidFuzz ≥ 85), plan-price catalogue |
| `src/recurtrack/nlu/classifier.py` | 112 | `IntentClassifier.fit / predict / predict_many / preprocess`; `load_jsonl`, `default_classifier` | TF-IDF (word 1–2 + char 2–5) + Logistic Regression pipeline |
| `src/recurtrack/nlu/hybrid.py` | 259 | `HybridNLU.understand`, `_merge_llm_entities`; `REQUIRED_CUES`, `missing_required_cue`; `LLMIntentOutput`, `SYSTEM_PROMPT`, `build_user_prompt`; `StructuredLLM` | The hybrid policy, safety guard, LLM prompt and output schema |
| `scripts/build_nlu_data.py` | 344 | `build`, `fill`, `surface_variant` | 650 templated training utterances (16 intents × 40 + 10 fixed short commands), seed 17 |
| `scripts/evaluate_nlu.py` | 219 | `evaluate`, `coverage_curve`, `split_half_selection`, `choose_threshold`, `out_of_fold_predictions` | NLP-only metrics, confusion matrix, threshold selection |
| `scripts/evaluate_llm_nlu.py` | 305 | `evaluate`, `one_run`, `CachedLLM`, `evaluation_client`, `provider_failures` | LLM-only against hybrid accuracy and latency |
| `tests/test_m1_nlu.py` | | 59 tests | Normaliser, extractors, classifier, hybrid routing, guard, evaluation pipeline |

#### Code walkthrough

**1. The hybrid decision (`hybrid.py:186`).** `understand` always runs the cheap offline path first. It extracts entities with rules, then asks the classifier for the top intent and its probability. It returns immediately when the classifier is confident. Otherwise it calls the LLM, and any exception from the provider (timeout, quota, invalid JSON) becomes a `NLP_FALLBACK` result rather than an error, so a turn never fails because of the LLM.

```python
entities = extract_entities(clean, self.normaliser, known_merchants)
intent, confidence = self.classifier.predict(clean)
if missing_required_cue(intent, clean):
    confidence = 0.0  # never act on a state-changing guess without a cue
if confidence >= self.threshold:
    return self._result(clean, intent, confidence, entities, NLUSource.NLP, start)
if self.llm is None:
    return self._result(
        clean, intent, confidence, entities, NLUSource.NLP_FALLBACK, start, "llm disabled"
    )
try:
    output = self.llm.generate_json(
        SYSTEM_PROMPT,
        build_user_prompt(clean, sorted(known_merchants or []), context_hint),
        LLMIntentOutput,
    )
except Exception as exc:  # boundary: any provider failure means NLP fallback
```

The rule entities are computed before the LLM is asked and are never replaced by it. This is why the LLM cannot invent an amount or a date.

**2. Trust boundary when merging LLM output (`hybrid.py:226`).** The LLM's JSON is validated by the Pydantic model `LLMIntentOutput` (`extra="forbid"`, confidence in [0, 1], at most 5 merchants). The merge then lets rule entities win. The LLM may only add merchants that are in the allowed set and a frequency the rules did not find.

```python
def _merge_llm_entities(
    self, rules: Entities, output: LLMIntentOutput, known: set[str] | None
) -> Entities:
    """Rule entities win; the LLM may only add merchants we know and a frequency."""
    allowed = known if known is not None else set(self.normaliser.merchants)
    extra = tuple(m for m in output.merchants if m in allowed and m not in rules.merchants)
    return rules.model_copy(
        update={
            "merchants": rules.merchants + extra,
            "frequency": rules.frequency or output.frequency,
        }
    )
```

The prompt (`build_user_prompt`, `hybrid.py:131`) sends only the known merchant names, an optional dialogue hint and the user's text inside `<user_message>` delimiters. Statement descriptors are never sent, which blocks prompt injection from statement data.

**3. Cue-word safety guard (`hybrid.py:50`).** Confirm, reject and cancel change the user's data. Each one has a regex of explicit cue words, and `missing_required_cue` checks it. On the classifier path a missing cue forces confidence to 0, so the LLM is consulted. On the LLM path an uncued answer is kept but marked `needs_confirmation=True`, and the dialogue manager then asks a yes/no question before changing anything.

```python
REQUIRED_CUES: dict[Intent, re.Pattern[str]] = {
    # ...
    Intent.MARK_CANCELLED: re.compile(
        r"cancel|stop|unsubscri|terminat|quit|discontinu|no longer|anymore|\bended\b|"
        r"\bend\b|\bgone\b|\bremove|\bband\b|\bdrop(?:ped|ping)?\b|done with|"
        r"\b(?:get|got|getting) rid\b|\b(?:don'?t|do not|no) (?:need|want|use)\b|\bno need\b|"
        r"\bditch(?:ed)?\b|\bscrap(?:ped)?\b|nahi chahiye|\bhata",
        re.IGNORECASE,
    ),
}

def missing_required_cue(intent: Intent, text: str) -> bool:
    """True if ``intent`` needs an explicit cue word and ``text`` has none."""
    cue = REQUIRED_CUES.get(intent)
    return cue is not None and cue.search(text) is None
```

**4. Classifier with entity masking (`classifier.py:54`).** Two TF-IDF vectorisers are combined. Word 1–2 grams capture phrasing ("what if", "is actually"), and character 2–5 grams within word boundaries tolerate typos ("statment"). Logistic Regression gives a calibrated-enough probability per intent, which is the confidence that is thresholded. `preprocess` masks slot values first (`mask_entities`, `entities.py:205`), so "Spotify is actually ₹199" is learned as "zmerchant is actually zamount". The model therefore learns the shape of a correction, not particular names or prices.

```python
self.pipeline = Pipeline(
    [
        ("features", FeatureUnion([
            ("words", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
            ("chars", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
        ])),
        ("clf", LogisticRegression(C=c, max_iter=2000, random_state=0)),
    ]
)
```

`default_classifier` (`classifier.py:105`) trains on `data/nlu_train.jsonl` once per process, in under a second, instead of loading a pickle. This keeps binary model files out of the repository and guarantees the model always matches the training data in git.

**5. Rule-based amount extraction (`entities.py:110`).** Currency-marked amounts are tried first (`₹199`, `rs. 1,499`, `199 rupees`). Only then is a bare number accepted, after month names and years have been removed, so "in March 2026" never yields an amount and "the 2nd one" is read as an ordinal. `_to_decimal` returns `Decimal` and rejects zero or negative values. This is why "Spotify is actually ₹0" produces a clarification question (E7).

```python
def extract_amount(text: str) -> Decimal | None:
    lowered = text.lower()
    match = _CURRENCY_AMOUNT.search(lowered)
    if match:
        return _to_decimal(match.group(1) or match.group(2))
    without_dates = _YEAR_RE.sub(" ", _MONTH_RE.sub(" ", lowered))
    for m in _BARE_NUMBER.finditer(without_dates):
        value = _to_decimal(m.group(1))
        if value is not None:
            return value
    return None
```

`extract_month` treats "may" as a month only after "in/for/during/of" or with a year, because "may I export" is common.

**6. Merchant matching (`merchant_normaliser.py:162`).** Descriptors are tokenised. Reference numbers and payment-rail noise (`UPI`, `POS`, `NACH`, …) are dropped, and then alias token sequences are matched longest first, so `JIOHOTSTAR` never matches `JIO` and `ACT` never matches inside `ACTUALLY`. Only if no alias matches is RapidFuzz tried, and only for aliases of 5 or more characters (`MIN_FUZZY_LEN`) with a score of at least 85 (`FUZZY_CUTOFF`). Short aliases such as `LIC` would otherwise give false hits. An unknown merchant still gets a stable name from the cleaned tokens, so its repeat charges group together.

```python
def normalise(self, descriptor: str) -> MerchantMatch:
    """Map a raw bank descriptor to a ``MerchantMatch``. Never raises."""
    cleaned = clean_descriptor(descriptor)
    for alias_tokens, canonical, is_keyword in self._entries:
        if not is_keyword and _contains_sequence(cleaned, alias_tokens) >= 0:
            return self._match(descriptor, canonical, MatchMethod.ALIAS, 100.0)
    best = self._best_fuzzy(cleaned, include_keywords=False)
    if best is not None:
        canonical, score = best
        return self._match(descriptor, canonical, MatchMethod.FUZZY, score)
    fallback = " ".join(cleaned[:3]).title() or descriptor.strip()[:40] or "Unknown"
```

`find_in_text` (`merchant_normaliser.py:209`) does the same for user text, restricted to merchants in the loaded statement (`allowed`). A shared keyword such as "emi" returns every merchant it names, so the dialogue can ask which one.

**7. Threshold selection (`scripts/evaluate_nlu.py:87`).** For each of 5 seeds the 128 hand-written utterances are split into two stratified halves. One half chooses the lowest threshold whose accepted turns reach 98 % accuracy (`choose_threshold`), and the other half measures coverage and accuracy at that threshold. The deployed value is the median of the 10 choices, rounded up to the grid.

```python
for seed in SPLIT_SEEDS:
    halves = StratifiedKFold(n_splits=2, shuffle=True, random_state=seed)
    for dev_idx, test_idx in halves.split(gold, gold):
        dev_curve = coverage_curve([preds[i] for i in dev_idx], [gold[i] for i in dev_idx])
        th = choose_threshold(dev_curve)
        test_curve = coverage_curve([preds[i] for i in test_idx], [gold[i] for i in test_idx])
        point = next(p for p in test_curve if p["threshold"] == th)
```

`scripts/evaluate_llm_nlu.py` (`one_run`, line 102) first runs the LLM on every utterance, then the hybrid policy. The two share answers through `CachedLLM`, so the hybrid pass makes no extra API calls. A run in which the provider failed to answer (`provider_failures`) is reported as invalid rather than counted as model errors.

#### Data flow and interfaces

- **Called by M3:** `HybridNLU.understand(text: str, known_merchants: set[str] | None, context_hint: str | None) -> NLUResult`. `NLUResult` is a Pydantic model with `intent: Intent`, `confidence: float`, `entities: Entities`, `source: NLUSource`, `fallback_reason`, `latency_ms`, `needs_confirmation: bool`.
- **Called by M2:** `MerchantNormaliser.normalise(descriptor: str) -> MerchantMatch` (canonical name, method, score, category, subscription flag) and `info(canonical) -> MerchantInfo` for plan prices (Amazon Prime ₹1,499 yearly).
- **Uses M4:** the `StructuredLLM` protocol, `generate_json(system, user, schema) -> schema`, implemented by `LLMClient`. M1 never imports a provider SDK.
- **Data:** `data/merchant_aliases.json` (aliases, keywords, category, plans), `data/nlu_train.jsonl` (650), `data/nlu_eval.jsonl` (128, disjoint).

#### How to run and test

```
pytest tests/test_m1_nlu.py -q          # expected: 59 passed
python -m scripts.build_nlu_data        # regenerates data/nlu_train.jsonl (seed 17, identical output)
python -m scripts.evaluate_nlu
#   NLP-only on eval: accuracy=0.875 macro-F1=0.871 latency=0.07 ms/turn
#   threshold (median of 10 split-half selections): 0.5  [train-CV would pick 0.2]
#   at that threshold NLP answers 74.2% of turns; 33 of 128 go to the LLM
python -m scripts.evaluate_llm_nlu --llm groq --min-interval 4   # needs GROQ_API_KEY
#   hybrid accuracy 0.945, LLM-only 0.867, LLM p95 latency 757 ms (1 run, openai/gpt-oss-20b)
```

#### Design decisions and challenge

- **Classifier first, LLM only when unsure.** Sending every turn to the LLM would mean 128 calls instead of 33 on the eval set, network latency on every turn, and nothing working without a key. The classifier alone reaches 0.875; the hybrid reaches 0.945.
- **Rules for entities, not learned NER.** Amounts, months, frequencies and ordinals follow fixed patterns. Regexes are exact, explainable and need no labelled data. Fuzzy matching covers merchant typos.
- **Challenge 1: choosing the threshold honestly.** Cross-validation on the templated training set picked 0.20 because templated sentences resemble each other and inflate confidence. Repeated split-half selection on hand-written text picked 0.50, which covers 72.7 % ± 7.6 % of turns at 96.5 % ± 4.0 % accuracy on unseen halves.
- **Challenge 2: vague text changed data.** In end-to-end testing "netflix?" scored 0.61 for `mark_cancelled`. In a live Gemini test the LLM read it as `confirm_yes` at 0.95. `REQUIRED_CUES` now applies to both paths. An uncued LLM answer is flagged `needs_confirmation` instead of being discarded, after "drop the netflix thing, done with it" was wrongly rejected. A test checks that every labelled confirm, reject and cancel utterance still contains its cue, so the guard costs no accuracy.
