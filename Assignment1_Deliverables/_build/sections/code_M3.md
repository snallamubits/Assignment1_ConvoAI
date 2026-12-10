### M3: Dialogue manager (Saravanan Nallamuthu, 2025ab05285)

#### Responsibilities

- Own the conversation state: what statement is loaded, which charges are still open, what "it" refers to, and what question is waiting for an answer.
- Route every user turn: understand it (via M1), fill pending clarifications, resolve which charge is meant, run the intent handler, and reply.
- Apply corrections (confirm, reject, frequency, amount, cancel) as undoable changes that report old → new totals; compute what-if savings without changing anything.
- Produce deterministic, number-carrying replies and accept an LLM rewording only if it keeps every number.
- Persist the full state (including undo history) to SQLite after every turn so sessions can be resumed.

#### Files and key functions

| File | Lines | Class / function | What it does |
|---|---|---|---|
| `dialogue/state.py` | 229 | `Stage`, `Slot`, `Pending`, `UndoEntry`, `TurnRecord` | Dialogue stages (IDLE, NEED_STATEMENT, CONFIRMING, SUMMARY), open-question slots, undo snapshots, turn log |
| | | `DialogueState` (`current_question`, `known_merchants`, `snapshot`, `restore`, `record_turn`, `to_dict`, `from_dict`) | Everything the assistant remembers; JSON-serialisable |
| `dialogue/policies.py` | 240 | `resolve_targets`, `Resolution` | Which charge(s) the user means: name → ordinal → unknown merchant → open question / focus → ask |
| | | `continues_previous` | Elliptical follow-ups ("and in October?") reuse the focus |
| | | `pick_from_options`, `bare_position`, `narrow_by_amount` | Answers to "which one?" ("2", "the ₹149 one") |
| | | `missing_slot`, `amount_problem`, `resolve_month_year` | Slot filling and validation rules |
| `dialogue/corrections.py` | 176 | `_apply`, `_sync_queue` | One undoable change: snapshot, replace immutable candidates, keep queue consistent |
| | | `confirm`, `set_frequency`, `set_amount`, `cancel` | User corrections returning `Change(description, total_before, total_after, fields)` |
| | | `undo`, `what_if`, `monthly_total` | Exact undo; hypothetical savings (`WhatIf`) without mutation |
| `dialogue/responses.py` | 345 | `BotReply`, `Attachment`, `TextLLM` | Reply contract to the UI; rephraser protocol |
| | | `analysis_reply`, `question_for`, `change_reply`, `summary_reply`, `spend_reply`, `what_if_reply` | Deterministic templates that carry every number |
| | | `export_attachment` | CSV / Markdown export with monthly and yearly totals |
| | | `numbers_in`, `safe_rephrase` | Number-preservation check on LLM rewording |
| `dialogue/store.py` | 89 | `SessionStore` (`save`, `load`, `list_sessions`, `delete`) | SQLite persistence; a corrupt row loads as `None` |
| `dialogue/manager.py` | 566 | `DialogueManager.handle_turn` | One turn end to end; never raises |
| | | `_dispatch`, `_run`, `_moves_on`, `_try_resume` | Routing, slot resumption, reference resolution |
| | | `_analyse`, `load_upload`, `load_named` | Ingest + detection (M2) and start of the confirmation loop |
| | | `_confirm`, `_correct_amount`, `_cancel`, `_undo`, `_explain`, `_ask_spend`, `_what_if`, `_summary`, `_export` | One handler per intent |
| | | `_record` | Turn history, structured log line, session save |
| `tests/test_m3_dialogue.py` | | 44 tests | Confirmation loop, corrections, undo, references, slots, persistence, rephrase check |

#### Code walkthrough

**1. One turn, one exception boundary (`manager.py:88`).** `handle_turn` is the only entry point the UI and API call. It asks M1 to understand the text, passing the merchants of the loaded statement and a hint about the open question so short answers ("yes") are read in context. Everything after that runs inside one `try`, so no user input or internal bug can crash the conversation; the turn is always recorded and saved.

```python
def handle_turn(self, state: DialogueState, text: str) -> BotReply:
    """Process one user message and return the assistant's reply. Never raises."""
    start = time.perf_counter()
    nlu: NLUResult | None = None
    try:
        nlu = self.nlu.understand(
            text, state.known_merchants() or None, self._context_hint(state)
        )
        reply = self._dispatch(state, nlu, text)
        reply, rephrase = resp.safe_rephrase(reply, self.rephraser)
    except Exception:  # boundary: never crash the conversation
        logger.exception("turn failed")
        reply, rephrase = (BotReply("Sorry, something went wrong on my side. Your data is "
                                    "unchanged; please try again or rephrase."), "error")
    self._record(state, text, nlu, reply, start, rephrase)
    return reply
```

`_dispatch` (`manager.py:124`) then applies the guards in a fixed order: an open `Pending` question is tried first (unless `_moves_on` decides the user clearly started a new request); a very unsure NLP-fallback guess (confidence below `LOW_CONFIDENCE_FLOOR = 0.40`) gets a rephrase request instead of an action; "yes"/"no" with nothing waiting is answered honestly; and an intent in `NEEDS_STATEMENT` without a loaded statement stores `Pending(Slot.STATEMENT, intent, ents)` and asks which statement (UC2). `_run` (`manager.py:166`) checks `missing_slot`, resolves targets and calls the handler from the `_handlers` table, one per intent.

**2. Slot resumption (`manager.py:260`).** When a clarification is open, the next turn is first tried as its answer. The original intent and entities were saved in `Pending`, so the request continues where it stopped: after "what are my subscriptions?" → "salaried", the statement is loaded and the list is shown without the user repeating the question.

```python
if p.slot is Slot.AMOUNT and ents.amount is not None:
    state.pending = None
    return self._run(state, p.intent, p.entities.model_copy(update={"amount": ents.amount}))
# ...
if p.slot is Slot.CANDIDATE:
    choice = pol.pick_from_options(p.options, state, ents)
    if choice is not None:
        state.pending = None
        return self._run(state, p.intent, p.entities, forced=(choice,))
```

`Slot.CONFIRM_ACTION` is the safety net for M1's `needs_confirmation` flag: an LLM-proposed cancel/confirm/reject without a cue word is turned into "Just to check: mark Netflix as cancelled? (yes/no)", and only "yes" applies it, to exactly the stored targets.

**3. Reference resolution (`policies.py:128`).** `resolve_targets` is a pure function of state and entities, so each rule is unit-tested on its own. The order matters: a named merchant always wins (narrowed by amount for "the ₹149 one"); then an ordinal over the last numbered list; then a merchant that is not in this statement (reported, never guessed); then the open question or the focus for "it"/"that"; otherwise numbered options are offered.

```python
if ents.ordinal is not None and state.last_listed:
    index = ents.ordinal - 1 if ents.ordinal > 0 else len(state.last_listed) - 1
    if 0 <= index < len(state.last_listed):
        return Resolution(targets=(state.last_listed[index],))

if unknown_mentions:
    return Resolution(unknown_merchants=unknown_mentions)

answering = intent in ANSWERS_CURRENT_QUESTION and state.current_question is not None
if answering and not ents.has_reference:
    return Resolution(targets=(state.current_question,))
if (ents.has_reference or answering) and state.focus in state.candidates:
    return Resolution(targets=(state.focus,))
```

Elliptical follow-ups are handled by `continues_previous` (`policies.py:64`): a turn that starts with "and / also / what about", names no merchant and has the same intent as the previous turn reuses the focus. Without it, "and in October?" after "how much was Spotify in August?" was answered for all charges.

**4. Undoable changes (`corrections.py:68`, `state.py:128`).** Every correction goes through `_apply`: snapshot first, then replace the affected candidates with Pydantic copies (candidates are frozen), then drop resolved candidates from the queue. The returned `Change` carries the total before and after, which is how every reply can say "₹16,831.92 → ₹16,891.92".

```python
def _apply(state: DialogueState, description: str, updates: dict[str, dict]) -> Change:
    before = monthly_total(state)
    state.snapshot(description)
    fields: list[FieldChange] = []
    for cid, changes in updates.items():
        old = state.candidates[cid]
        for name, value in changes.items():
            fields.append(FieldChange(cid, name, str(getattr(old, name)), str(value)))
        state.candidates[cid] = old.model_copy(update=changes)
    _sync_queue(state)
    return Change(description, before, monthly_total(state), tuple(fields))
```

Because candidates are immutable, `snapshot` stores only a shallow copy of the dictionary, the queue, stage and focus (bounded to `MAX_UNDO = 30` entries), and `undo` restores them exactly. Answering an open question with a correction ("Spotify is actually ₹199") also confirms the candidate (`_confirm_if_open`), and `_sync_queue` moves the stage to SUMMARY when the queue empties.

**5. What-if without side effects (`corrections.py:159`).** `what_if` sums the monthly equivalents of the named charges that are currently counted (DETECTED or CONFIRMED) and returns a `WhatIf` value object. It never calls `_apply`, so candidates, queue and undo history are identical before and after (UC6 asserts this). Charges that are not in the total anyway are listed as `not_counted` rather than silently ignored.

```python
counted = [c for c in cids
           if state.candidates[c].status in (CandidateStatus.DETECTED, CandidateStatus.CONFIRMED)]
saving = sum((monthly_equivalent(state.candidates[c].typical_amount, state.candidates[c].frequency)
              for c in counted), Decimal("0.00"))
total = monthly_total(state)
return WhatIf(tuple(counted), tuple(c for c in cids if c not in counted), saving, total, total - saving)
```

**6. Number-checked rephrasing (`responses.py:326`).** Every reply is first built from a template that contains all the numbers. If rephrasing is enabled, the LLM's text is accepted only if the set of numbers it contains is identical to the template's (`numbers_in` normalises `₹1,499.00` and `1499` to the same `Decimal`). Any provider error or mismatch keeps the template, so the LLM can never introduce or alter an amount.

```python
if llm is None or not reply.rephrasable:
    return reply, "template"
try:
    candidate = llm.generate_text(REPHRASE_SYSTEM, reply.text).strip()
except Exception as exc:  # boundary: any provider failure keeps the template
    logger.warning("rephrase failed (%s); using template", type(exc).__name__)
    return reply, "llm_error"
if not candidate or numbers_in(candidate) != numbers_in(reply.text):
    logger.info("rephrase rejected: numbers differ from template")
    return reply, "rejected_numbers"
```

**7. Persistence (`store.py:48`).** `SessionStore` keeps one row per session with the whole `DialogueState.to_dict()` as JSON. `save` is one `INSERT OR REPLACE` transaction, called from `_record` after every turn. `load` catches decoding and validation errors and returns `None`, so a corrupt row starts a fresh session instead of crashing the UI.

```python
def load(self, session_id: str) -> DialogueState | None:
    row = self._conn.execute(
        "SELECT state_json FROM sessions WHERE session_id = ?", (session_id,)
    ).fetchone()
    if row is None:
        return None
    try:
        return DialogueState.from_dict(json.loads(row[0]))
    except (json.JSONDecodeError, KeyError, TypeError, ValueError, ValidationError) as exc:
        logger.warning("session %s is corrupt (%s); starting fresh", session_id, type(exc).__name__)
        return None
```

#### Data flow and interfaces

| Direction | Interface | Types |
|---|---|---|
| Called by M4 (UI, API) | `handle_turn(state, text)`, `load_upload(state, data, filename)`, `load_named(state, name)` | `DialogueState`, `str` / `bytes` → `BotReply(text, table, attachment, rephrasable, options)` |
| Called by M4 | `SessionStore.save / load / list_sessions / delete` | `DialogueState` ↔ SQLite row (`session_id`, `updated_at`, `statement`, `state_json`) |
| Calls M1 | `HybridNLU.understand(text, known_merchants, context_hint)` | → `NLUResult(intent, confidence, entities, source, needs_confirmation)` |
| Calls M2 | `load_statement_bytes / load_statement_path`, `detect_recurring`, `monthly_breakdown`, `spend_in_month`, `explain_candidate` | → `IngestResult`, `DetectionResult`, `MonthlyBreakdown`, `Decimal`, `list[str]` |
| Calls M4 (optional) | `TextLLM.generate_text(system, user)` | `str` → `str`, guarded by `safe_rephrase` |

All mutation of `DialogueState` happens in `manager.py` and `corrections.py`; `policies.py` and `responses.py` are pure functions.

#### How to run and test

```
pytest tests/test_m3_dialogue.py -v                      # 44 passed
pytest tests/test_use_cases.py -k "UC2 or UC3 or UC4 or UC6" -v   # M3-owned use cases
```

Interactive check of the dialogue without the UI (offline, no key):

```
python - <<'PY'
from recurtrack.config import load_settings
from recurtrack.service import build_services
from recurtrack.dialogue.state import DialogueState
svc = build_services(load_settings(None, environ={"LLM_PROVIDER": "none"}))
s = DialogueState()
for t in ["what are my subscriptions?", "salaried", "I cancelled the gym", "undo"]:
    print(">>", t); print(svc.manager.handle_turn(s, t).text.splitlines()[0])
PY
```

Expected: the bot asks which statement, loads `salaried`, reports "Done: cancelled Cult.fit. Monthly total … → …", then "Undone: …" with the original total restored.

#### Design decisions and challenge

**Decision: explicit state with a confirmation queue and global intents**, instead of a strict form-filling flow or an LLM holding the state in its prompt. Users interrupt ("wait, why did you flag that?", "actually Spotify is ₹199"); global intents are handled in any stage and keep the queue position. An LLM-held state would be implicit, untestable and open to injected text; mutable candidates edited in place would need reverse operations for undo, whereas immutable objects plus snapshots make undo exact.

**Challenge: resolving "it", "the second one" and "and in October?".** A single `focus` field was not enough. The fixed resolution order in `resolve_targets`, `Pending` slots for "which one?" answers, and `continues_previous` for ellipsis (added in Phase 5 after the transcripts showed "and in October?" answering for all charges) solved it. A second issue came from live testing: after "which one: Cult.fit or Spotify?", the message "what if I cancel Netflix and Spotify?" was taken as the answer; `_moves_on` now drops the open question when a confident, different, non-answer-like intent arrives.

**Second challenge: exact undo without corrupting the queue.** Each change snapshots candidates, queue, stage and focus before applying; undo restores all four, so UC4 returns exactly from ₹16,891.92 to ₹16,831.92, and the undo history survives a restart because it is saved with the session.
