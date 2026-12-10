### M2: Statement ingestion and recurring-charge detection (Rakeshkumar Pudi, 2025aa05763)

#### Responsibilities

- Load a statement (bundled sample or upload), validate every row, and report each bad row by line number and reason while still analysing the valid rows.
- Detect recurring charges deterministically: group debits by canonical merchant, split groups into series (plans, mixed spending, single plan charges), and test interval regularity and amount stability.
- Score each candidate (frequency, typical amount, confidence, ambiguity reasons) and attach `Evidence`, so "why did you flag it?" is answered from data, never by an LLM.
- Normalise confirmed charges to a monthly figure with exact `Decimal` arithmetic.
- Generate the seeded synthetic statements with ground truth and edge files, and evaluate detection against them, including stress tests.

#### Files and key functions

| File | Lines | Class / function | What it does |
|---|---|---|---|
| `src/recurtrack/schemas.py` | 150 | `Transaction`, `MerchantMatch`, `Evidence`, `RecurringCandidate`, `Frequency`, `AmbiguityReason`, `CandidateStatus` | Shared immutable Pydantic contracts (`frozen=True`, `extra="forbid"`, `Decimal` money) |
| `src/recurtrack/detection/validate.py` | 132 | `validate_row`, `parse_amount`, `parse_date`, `clean_description`, `missing_columns`, `RowError`, `RowErrorCode` | Row validation in a fixed order; untrusted descriptors made safe |
| `src/recurtrack/detection/ingest.py` | 104 | `load_statement_path`, `load_statement_bytes`, `parse_csv_text`, `IngestResult` | File limits (2 MB, 20,000 rows), UTF-8 with BOM, header check |
| `src/recurtrack/detection/grouping.py` | 177 | `group_debits`, `segment_group`, `exact_amount_clusters`, `overlaps`, `_plan_or_single`; `MerchantGroup`, `Series` | Debits by merchant; split into series |
| `src/recurtrack/detection/recurrence.py` | 152 | `interval_stats`, `is_regular`, `classify_frequency`, `amount_cv`, `detect_price_change`, `similar_amounts`, `confidence_score`; `IntervalStats` | Pure statistics on dates and amounts |
| `src/recurtrack/detection/engine.py` | 161 | `detect_recurring`, `analyse_series`, `DetectionResult` | Pipeline and candidate scoring |
| `src/recurtrack/detection/monthly.py` | 108 | `monthly_equivalent`, `monthly_breakdown`, `spend_in_month`, `statement_months`; `MonthlyBreakdown` | Monthly normalisation and per-month spend |
| `src/recurtrack/detection/explain.py` | 71 | `build_evidence`, `explain_candidate` | Evidence records and plain-language explanations |
| `scripts/generate_statements.py` | 905 | `SeriesSpec`, `nth_billing_date`, `schedule`, `build_series`, `student_profile`, `salaried_profile`, `family_profile`, `build_truth`, `edge_files`, `generate_all` | Seeded (17) statements, ground truth, edge CSVs |
| `scripts/evaluate_detection.py` | 264 | `match_candidates`, `jaccard`, `evaluate_clean`, `evaluate_stress`, `drop_one_payment`, `heavy_date_jitter`, `unknown_descriptors` | Precision, recall and F1 against ground truth; stress tests over 5 seeds |
| `tests/test_m2_detection.py` | | 50 tests | Validation, grouping, recurrence, monthly maths, explanations, generator |

#### Code walkthrough

**1. Row validation (`validate.py:84`).** Each row is checked in a fixed order: transaction id, date, amount, positive amount, description, type, duplicate id. The same bad row therefore always gives the same error code. The function returns either a `Transaction` or a `RowError`, never raises, so one bad line cannot stop the file. `parse_csv_text` (`ingest.py:74`) collects the errors with line numbers (`index + 2` for the header and 1-based counting) and still analyses the valid rows (E1).

```python
date = parse_date(row.get("date") or "")
if date is None:
    return RowError(line, RowErrorCode.INVALID_DATE, f"cannot read date {row.get('date')!r}")
amount = parse_amount(row.get("amount") or "")
if amount is None:
    return RowError(
        line, RowErrorCode.INVALID_AMOUNT, f"cannot read amount {row.get('amount')!r}"
    )
if amount <= 0:
    return RowError(line, RowErrorCode.NON_POSITIVE_AMOUNT, f"amount {amount} is not > 0")
# ... description, type
if txn_id in seen_ids:
    return RowError(line, RowErrorCode.DUPLICATE_TXN_ID, f"txn_id {txn_id} repeats")
```

`clean_description` strips control characters and caps descriptors at 200 characters. Descriptors are treated as untrusted display text and never interpreted, which is part of the prompt-injection defence (E4).

**2. Grouping and segmentation (`grouping.py:95`).** Only debits are grouped (`group_debits` skips credits such as salary), and they are grouped by the canonical merchant from M1's normaliser. A group is not always one series, so `segment_group` applies three rules in order. A regular group is one series. Otherwise, clusters of identical amounts that are regular on their own become series, because subscriptions bill exact amounts and random spending almost never repeats to the paisa. Leftover charges that match a published plan price become single-occurrence series.

```python
if is_regular(_dates(txns)):
    return [Series(transactions=txns, **base)]

clusters = [
    c for c in exact_amount_clusters(txns).values() if len(c) >= 2 and is_regular(_dates(c))
]
in_clusters = {t.txn_id for c in clusters for t in c}
residual = [t for t in txns if t.txn_id not in in_clusters]

reasons: set[AmbiguityReason] = set()
if residual:
    reasons.add(AmbiguityReason.MIXED_MERCHANT)
concurrent = any(overlaps(a, b) for i, a in enumerate(clusters) for b in clusters[i + 1 :])
if concurrent:
    reasons.add(AmbiguityReason.MULTIPLE_PLANS)
```

This turns Jio ₹449 + ₹749 into two plan candidates (`multiple_plans`), Swiggy One ₹149 into one candidate amid food orders (`mixed_merchant`), and a lone ₹1,499 Amazon charge into "Prime, yearly" (`single_occurrence`).

**3. Regularity robust to missed payments (`recurrence.py:56`, `:90`).** Each gap is compared with the nearest multiple of the median gap. A 61-day gap in a monthly series counts as two periods (one missed payment), not as irregularity. Spread is measured by the median absolute deviation (MAD), which a single outlier cannot inflate, and the worst gap gets a looser cap.

```python
multiples = [max(1, round(g / median)) for g in gaps]
deviations = [abs(g - k * median) for g, k in zip(gaps, multiples, strict=True)]
# ...
return (
    stats.mad <= _tolerance(TYPICAL_DEVIATION, stats.median)      # max(2 days, 10 %)
    and stats.max_deviation <= _tolerance(WORST_DEVIATION, stats.median)  # max(4 days, 35 %)
    and stats.max_multiple <= MAX_GAP_MULTIPLE                     # at most 2 misses in a row
    and stats.missed_periods <= max(1, n_gaps // 3)
)
```

Frequency bands are in days (`FREQUENCY_BANDS`: weekly 6–8, monthly 26–35, quarterly 84–98, yearly 350–380). This way a 28-day telecom plan that drifts through the calendar is still monthly, which calendar-month bucketing would miss.

**4. Scoring a series (`engine.py:61`).** `analyse_series` assigns a frequency from the median gap, or for a single charge from the plan catalogue (else assumed yearly). It drops irregular series and two-charge series whose amounts differ by more than 2 %. It then adds amount-based reasons: a clean step (`detect_price_change`, `[119, 119, 119, 139, 139, 139]` → `(119, 139)`) is a price change and uses the latest price, and a coefficient of variation above 2 % is a variable bill and uses the mean. Any reason makes the candidate `AMBIGUOUS`, so the dialogue asks about it.

```python
cv = amount_cv(amounts)
step = detect_price_change(amounts)
if step is not None:
    reasons.add(AmbiguityReason.PRICE_CHANGE)
    typical = amounts[-1]
    notes.append(f"Price changed from {money(step[0])} to {money(step[1])}.")
elif cv > VARIABLE_AMOUNT_CV:
    reasons.add(AmbiguityReason.VARIABLE_AMOUNT)
    typical = to_paisa(Decimal(str(statistics.fmean(float(a) for a in amounts))))
else:
    typical = amounts[-1]
ordered_reasons = tuple(r for r in AmbiguityReason if r in reasons)  # stable order
```

The confidence (`confidence_score`, `recurrence.py:138`) is 0.4 × regularity + 0.3 × amount stability + 0.3 × occurrences (capped at 4 charges). Each missed payment costs 0.15 regularity, and a clean price step counts as fairly stable (0.8). `detect_recurring` (`engine.py:127`) gives candidates stable slug ids (`netflix`, `jio-749-plan`) and sorts clear candidates before ambiguous ones, so output is deterministic.

**5. Monthly normalisation (`monthly.py:31`, `:67`).** Every figure is `Decimal`, and each line is rounded half-up to the paisa once. The total is the exact sum of the displayed lines, so the breakdown always adds up. Only `DETECTED` and `CONFIRMED` candidates count, and irregular ones are skipped until the user gives a frequency.

```python
MONTHLY_FACTOR: dict[Frequency, Decimal] = {
    Frequency.WEEKLY: Decimal(52) / Decimal(12),
    Frequency.MONTHLY: Decimal(1),
    Frequency.QUARTERLY: Decimal(1) / Decimal(3),
    Frequency.YEARLY: Decimal(1) / Decimal(12),
}

def monthly_equivalent(amount: Decimal, frequency: Frequency) -> Decimal:
    if frequency not in MONTHLY_FACTOR:
        raise ValueError(f"no monthly equivalent for frequency {frequency.value!r}")
    return to_paisa(amount * MONTHLY_FACTOR[frequency])
```

`spend_in_month` answers "how much was it in August?" from the candidate's evidence dates and amounts (UC5).

**6. Evidence and evaluation (`explain.py:25`, `scripts/evaluate_detection.py:47`).** `build_evidence` stores transaction ids, dates, amounts, interval median and std, and amount CV. `explain_candidate` turns that record into the lines shown for "why did you flag it?", with no LLM involved. The evaluation matches candidates to ground-truth series one to one by the best Jaccard overlap of transaction ids (≥ 0.5). It then perturbs the statements on purpose (one missed payment, ±5-day posting jitter, an unseen descriptor) over seeds 1–5 to estimate robustness honestly.

```python
for cand in candidates:
    ids = set(cand.evidence.txn_ids)
    scored = [
        (jaccard(ids, set(s["txn_ids"])), s) for s in series if s["series_id"] not in taken
    ]
    best = max(scored, key=lambda x: x[0], default=(0.0, None))
    if best[1] is not None and best[0] >= MATCH_JACCARD:
        taken.add(best[1]["series_id"])
        pairs.append((cand, best[1]))
```

The generator (`scripts/generate_statements.py`) describes each stream as a `SeriesSpec`: merchant, descriptor templates, frequency, `cycle_days` for 28-day plans, date and amount jitter, price change and expected ambiguity reasons. `nth_billing_date` (line 139) computes nominal billing dates, and `build_truth` writes `ground_truth.json` from the same specs, so ground truth cannot drift from the data.

#### Data flow and interfaces

- **Input:** CSV bytes or a path. `load_statement_bytes(data: bytes, source: str) -> IngestResult` (`transactions: tuple[Transaction, ...]`, `row_errors`, `fatal_error`, `missing`), called by M3's `DialogueManager.load_upload` and `load_named`.
- **Detection:** `detect_recurring(transactions, normaliser) -> DetectionResult` (`candidates: tuple[RecurringCandidate, ...]`, counts, `ambiguous`). Each `RecurringCandidate` has `frequency`, `typical_amount: Decimal`, `confidence`, `status`, `reasons` and `evidence: Evidence`.
- **Answers for M3:** `monthly_breakdown(candidates) -> MonthlyBreakdown` (lines, `total`, `yearly_total`), `spend_in_month(evidence, year, month) -> Decimal`, `explain_candidate(candidate) -> list[str]`.
- **Uses M1:** `MerchantNormaliser.normalise` and `info` (plan prices).

#### How to run and test

```
pytest tests/test_m2_detection.py -q      # expected: 50 passed
python -m scripts.generate_statements     # regenerates data/statements/*.csv (seed 17, identical output)
python -m scripts.evaluate_detection
#   family / salaried / student / MICRO   P 1.000  R 1.000  F1 1.000  ambiguity recall 1.000
#   stress over seeds 1-5: missed_payment recall 1.000 ± 0.000
#                          date_jitter_5d recall 0.661 ± 0.082
#                          unknown_descriptor recall 0.985 ± 0.031
```

#### Design decisions and challenge

- **Deterministic rules, not a trained model or an LLM.** There is no real labelled data, the rules are few and checkable, and every number must be exact and explainable. No LLM appears anywhere in `detection/`.
- **Interval medians, not calendar months.** A 28-day plan drifts across months and would look irregular in calendar buckets.
- **Challenge 1: a missed payment made a subscription disappear.** The first rule required every gap within max(3 days, 15 %) of the median. Clean data scored F1 = 1.0, but the stress test showed recall of 0.31 with one missed payment and 0.37 with ±5-day jitter. Comparing gaps with multiples of the period, MAD-based spread, a looser worst-gap cap and an `irregular_interval` reason gave missed-payment recall 1.00 and jitter recall 0.66, with clean precision still 1.00. Tuning stopped there to avoid overfitting the stress set.
- **Challenge 2: two plans under one merchant.** Jio bills ₹449 and ₹749 on the same day. Grouped together they look like one irregular, variable bill. Exact-amount clusters that are each regular and overlap in time are split into two candidates with the `multiple_plans` reason.
