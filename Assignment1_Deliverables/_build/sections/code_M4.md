### M4: Streamlit UI, LLM provider layer and integration (Shweta Gaur, 2025aa05644)

#### Responsibilities

- Provide the two front-ends: the Streamlit chat UI and a FastAPI callable API, both running the same assistant.
- Own the LLM layer: one provider-independent client (retries, JSON validation, statistics, circuit breaker) with Gemini, Groq and deterministic mock providers behind it.
- Own configuration and secret handling: `.env` plus environment, validated settings, graceful degradation to the offline NLP path, key redaction in logs.
- Wire all modules together (`build_services`) and produce the evidence: scripted transcripts, test report, latency benchmark, secret scan, and the end-to-end tests.

#### Files and key functions

| File | Lines | Class / function | What it does |
|---|---|---|---|
| `config.py` | 213 | `Settings`, `Provider` | Validated, immutable settings; provider enum (gemini, groq, mock, none) |
| | | `load_settings`, `_usable_provider` | Read `.env` + environment; switch to the provider whose key exists or degrade to `none` with a reason |
| | | `detect_provider`, `with_api_key` | Session-only key typed in the sidebar; provider from key prefix |
| | | `SecretRedactingFilter`, `configure_logging` | Mask key-shaped strings in every log line |
| `llm/client.py` | 208 | `LLMClient` (`generate_json`, `generate_text`, `_call`, `circuit_open`) | Retries on transient errors, Pydantic validation, circuit breaker |
| | | `LLMError` hierarchy, `Provider` protocol, `LLMStats` | One error contract; counters shown in the UI |
| `llm/providers.py` | 92 | `GeminiProvider` (`build_config`, `complete`) | `google-genai` call with JSON schema, temperature, timeout in ms; SDK errors mapped |
| `llm/groq_provider.py` | 103 | `GroqProvider` (`build_payload`, `complete`) | OpenAI-compatible HTTP call via `httpx`, JSON mode |
| `llm/mock.py` | 76 | `MockProvider` | Deterministic keyword rules or a scripted queue of outputs/errors (used by every test) |
| `service.py` | 84 | `build_llm`, `build_services`, `Services` | Composition root shared by UI, API and scripts |
| `ui/streamlit_app.py` | 230 | `sidebar`, `render_messages`, `main`, `_take_key`, `_session_services` | Chat UI, statement picker/upload, LLM toggle, state panel, sessions |
| `ui/components.py` | 88 | `message`, `turn_caption`, `monthly_chart_frame`, `state_panel`, `history_from_turns` | Rendering helpers shared by UI and API |
| `api.py` | 119 | `health`, `chat`, `load_statement`, `get_session` | FastAPI endpoints over the same session store |
| `scripts/run_transcripts.py` | 352 | `Scenario`, `SCENARIOS`, `run_scenario`, `render` | 14 scripted conversations (UC1–UC7, E1–E7) → `docs/05_transcripts.md` |
| `scripts/build_evidence.py` | 354 | `run_pytest`, `parse_junit`, `latency_benchmark`, `write_testing_doc` | Test log, junit, versions, latency, objectives table → `docs/04_testing_and_results.md` |
| `scripts/check_secrets.py` | 74 | `committable_files`, `find_key_like_strings` | Fails if a key-like string is in any committable file |
| `tests/test_m4_integration.py`, `test_use_cases.py`, `test_edge_cases.py` | | 57 + 21 + 9 tests | LLM client, providers, config, UI (`AppTest`), API, end-to-end scenarios |

#### Code walkthrough

**1. Retries and circuit breaker (`llm/client.py:153`).** `_call` is the single place where the application talks to any LLM. Only `LLMTransientError` (timeout, 429, 5xx, network) is retried, with exponential backoff `0.5 s × 2^attempt` up to `max_retries`; permanent errors (bad key, bad request) fail at once. Every logical call updates the breaker: after `breaker_threshold = 2` consecutive failures the client raises `LLMCircuitOpenError` without contacting the provider for 60 s, so the NLP fallback answers immediately.

```python
def _call(self, system: str, user: str, json_schema: dict | None) -> str:
    """One logical call with retries on transient errors."""
    if self.circuit_open:
        self.stats.short_circuited += 1
        raise LLMCircuitOpenError("provider cooling down after repeated failures")
    self.stats.calls += 1
    attempt = 0
    while True:
        start = time.perf_counter()
        try:
            text = self.provider.complete(system, user, json_schema)
        except LLMTransientError as exc:
            if attempt >= self.max_retries:
                self.stats.failures += 1
                self._record_outcome(ok=False)
                # ... log and re-raise
                raise
            delay = self.backoff_seconds * (2**attempt)
            attempt += 1
            self.stats.retries += 1
            self._sleep(delay)
            continue
```

`sleep` and `clock` are injected in the constructor (`client.py:95`), so tests verify backoff and cool-down without waiting. `generate_json` (`client.py:135`) parses the text (stripping a stray code fence), validates it against the caller's Pydantic schema and raises `LLMOutputError` on mismatch; invalid output is not retried because at temperature 0 the same prompt tends to repeat it.

**2. Provider configuration with a JSON schema (`llm/providers.py:55`).** `GeminiProvider.build_config` is separate from `complete` so a unit test can inspect the request. JSON mode plus `response_json_schema` (built from the caller's Pydantic model) constrains the model to the expected shape. The timeout is converted to milliseconds because that is the unit `google-genai` expects.

```python
def build_config(self, system: str, json_schema: dict | None) -> types.GenerateContentConfig:
    config: dict = {
        "system_instruction": system,
        "temperature": self.temperature,
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "http_options": types.HttpOptions(timeout=self.timeout_ms),
    }
    if json_schema is not None:
        config["response_mime_type"] = "application/json"
        config["response_json_schema"] = json_schema
    return types.GenerateContentConfig(**config)
```

`complete` maps SDK exceptions to the client's error contract: timeouts from both `httpx` and `httpx2` (google-genai 3.x uses `httpx2`, whose exceptions do not subclass `httpx`'s) become `LLMTimeoutError`, HTTP 408/429/5xx become `LLMTransientError`, everything else `LLMPermanentError`. `GroqProvider.build_payload` (`groq_provider.py:52`) does the same over Groq's OpenAI-compatible API with `response_format={"type": "json_object"}`, adding the schema to the system message; the key travels only in the `Authorization` header.

**3. Configuration and secret handling (`config.py:91`).** `load_settings` merges an optional `.env` with the process environment (environment wins), drops blank or placeholder keys, validates everything with Pydantic and stores keys as `SecretStr`. Validation errors name the variable but never echo a value. `_usable_provider` then makes the app degrade instead of failing: the requested provider is used if its key exists, otherwise the other provider's key, otherwise `none` with a reason shown in the sidebar.

```python
values = {field: raw[var] for var, field in _ENV_FIELDS.items() if raw.get(var) is not None}
for field in _KEY_FIELD.values():
    key = values.pop(field, None)
    if key is not None and key.strip() not in _PLACEHOLDER_KEYS:
        values[field] = key.strip()
try:
    settings = Settings(**values)
except ValidationError as exc:
    problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
    raise ValueError(f"invalid configuration: {problems}") from None
return _usable_provider(settings)
```

A key pasted in the sidebar goes through `with_api_key` (`config.py:156`): the provider is detected from the prefix (`AIza` Gemini, `gsk_` Groq), the key is held as a `SecretStr` for that browser session only, and nothing writes, logs or prints it. `SecretRedactingFilter` masks any key-shaped string in log records as a second line of defence.

**4. Composition root (`service.py:68`).** The UI, the API, the transcript runner and the evidence builder all build the assistant through `build_services`, so they run exactly the same stack. `use_llm=False` builds the same stack without an LLM, which is what the sidebar toggle uses to demonstrate the offline path. The same `LLMClient` serves M1 (`generate_json`) and, only if `LLM_REPHRASE` is on, M3 (`generate_text`).

```python
def build_services(settings: Settings, use_llm: bool = True,
                   store: SessionStore | None = None) -> Services:
    llm = build_llm(settings) if use_llm else None
    store = store or SessionStore(settings.session_db)
    nlu = HybridNLU(llm=llm, threshold=settings.nlu_confidence_threshold)
    manager = DialogueManager(
        nlu=nlu, store=store, rephraser=llm if (llm and settings.llm_rephrase) else None
    )
    return Services(settings, manager, store, llm)
```

`build_llm` (`service.py:39`) imports the Gemini or Groq provider only when it is selected, so the offline and mock modes need no SDK at import time.

**5. Streamlit loop (`ui/streamlit_app.py:210`).** Streamlit reruns the script on every interaction; settings, the session store and services are cached with `st.cache_resource`, and the `DialogueState` lives in `st.session_state`. The UI contains no conversation logic: it renders the history, passes the prompt to `handle_turn` and appends the reply with a caption (intent · source · confidence · ms) taken from the last `TurnRecord`.

```python
def main() -> None:
    state, messages = _session()
    services = sidebar(state)
    st.title("RecurTrack 💳")
    # ... optional monthly-cost bar chart from ui.monthly_chart_frame(state)
    render_messages(messages)
    prompt = st.chat_input("Ask about your recurring charges…", max_chars=2000)
    if prompt:
        messages.append(ui.message("user", prompt))
        reply = services.manager.handle_turn(state, prompt)
        _add_bot(reply, state)
        st.rerun()
```

The sidebar (`streamlit_app.py:127`) offers the sample picker and CSV upload (handled by `load_named` / `load_upload` on the offline services, since loading needs no LLM), the masked key field (`_take_key` clears the field immediately and keeps only "key set" visible), the LLM toggle with live `LLMStats` and a warning while the circuit breaker is open, a JSON view of `state_panel(state)`, and new/resume session controls backed by `SessionStore.list_sessions` and `load`.

**6. FastAPI endpoints (`api.py:93`).** The API is a thin wrapper: request bodies are validated by Pydantic (`message` 1–2000 characters, `session_id` at most 64), each call loads the session from the shared SQLite store (or starts a new one; an unknown id returns HTTP 404), runs the same `DialogueManager`, and returns the reply with a state summary. A conversation started over the API can be resumed in the UI.

```python
@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    """Handle one turn; omit ``session_id`` to start a new session."""
    state = _load_or_new(request.session_id)
    reply = services().manager.handle_turn(state, request.message)
    return _response(state, reply)
```

The other endpoints are `GET /health` (status and provider/model label, never the key), `POST /sessions/{id}/statement` (load a bundled statement) and `GET /sessions/{id}` (state summary).

#### Data flow and interfaces

| Direction | Interface | Types |
|---|---|---|
| User → UI / API | chat input, sidebar actions; `POST /chat {message, session_id?}` | `str` → rendered `BotReply`; `ChatResponse(session_id, text, table, attachment, state)` |
| UI / API → M3 | `handle_turn`, `load_named`, `load_upload`, `SessionStore` | `DialogueState` → `BotReply` |
| M1 → LLM layer | `StructuredLLM.generate_json(system, user, schema)` | Pydantic model class → validated instance, or `LLMError` |
| M3 → LLM layer | `TextLLM.generate_text(system, user)` | `str` → `str` |
| LLM layer → provider | `Provider.complete(system, user, json_schema)` | raw text, or `LLMTransientError` / `LLMPermanentError` |
| Config → everything | `load_settings()` → `Settings`; `build_services(settings, use_llm, store)` → `Services(settings, manager, store, llm)` | Pydantic (frozen), dataclass |

#### How to run and test

```
pytest tests/test_m4_integration.py -v          # 57 passed
pytest tests/test_use_cases.py -v               # 21 passed (UC1–UC7 criteria + no-crash runs)
pytest tests/test_edge_cases.py -v              # 9 passed (E1–E7)
streamlit run src/recurtrack/ui/streamlit_app.py   # or run_app.sh / run_app.bat; http://localhost:8501
uvicorn recurtrack.api:app --port 8000          # http://localhost:8000/docs
curl -s localhost:8000/health                   # {"status":"ok","llm":"none (offline NLP)"} without a key
python -m scripts.run_transcripts               # writes 14 scenarios to docs/05_transcripts.md
python -m scripts.build_evidence                # pytest log, junit.xml, versions, latency → docs/04
python -m scripts.check_secrets                 # exit 0 = no key-like strings in committable files
```

All tests use `MockProvider`, so the suite runs offline with no key or network.

#### Design decisions and challenge

**Decision: one provider-independent client with thin providers and a mock**, instead of calling the Gemini SDK directly from NLU and responses (retry logic duplicated, SDK errors leaking everywhere, tests needing network and a key), retrying every error (pointless for bad keys; invalid JSON at temperature 0 repeats), or a framework such as LangChain (a large dependency for a two-method protocol). Because of the mock, all 250 tests run offline in about 3 seconds.

**Challenge: the Gemini timeout unit.** `LLM_TIMEOUT_SECONDS=15` is in seconds, but `google-genai`'s `HttpOptions.timeout` is in milliseconds. Passing 15 directly would have produced a 15 ms timeout: every live call would time out and silently fall back to NLP, so the hybrid would appear to work while the LLM was never used. `GeminiProvider` stores `timeout_ms = int(timeout_seconds * 1000)`, and a test with a fake SDK client asserts the request carries `timeout == 15000`, temperature 0, JSON mode and the schema.

**Second challenge: slow turns when the LLM is down.** The E6 scenario showed that one turn could make two LLM calls (NLU and rephrase) with three attempts each, up to about 90 s at a 15 s timeout. The circuit breaker in `LLMClient` (2 failed calls → skip for 60 s, then one trial call) makes the NLP fallback answer immediately; the sidebar shows a warning while it is open, and the behaviour is tested with an injected clock.
