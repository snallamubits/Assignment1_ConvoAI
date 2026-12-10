# RecurTrack: Recurring Payment Tracker (Conversational AI, Assignment 1)

A task-oriented conversational assistant that finds recurring charges in bank/card statements,
asks you to confirm the ambiguous ones, applies your corrections, and estimates your monthly
total. BITS Pilani WILP, S1-26_AIMLCZG521, Appendix A project #17.

> Assignment 1 (Phase I) submission: tag `assignment-1`. Phase II extends this repository (see `docs/06_limitations_and_phase2.md`).

## Team (Group 17)

| ID | Member | Reg. No. | Module |
|---|---|---|---|
| M1 | Bharath M | 2025aa05641 | Hybrid NLP + LLM understanding |
| M2 | Rakeshkumar Pudi | 2025aa05763 | Ingestion + recurring-charge detection |
| M3 | Saravanan Nallamuthu | 2025ab05285 | Dialogue manager |
| M4 | Shweta Gaur | 2025aa05644 | Streamlit UI, LLM provider layer, integration |

## Setup (Python 3.12)

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

## Configuration

Two run modes:

- **(a) With Gemini:** `cp .env.example .env`, then set `GOOGLE_API_KEY`. The model is pinned to `gemini-3.1-flash-lite`.
- **(a2) With Groq instead:** set `GROQ_API_KEY` (model pinned to `openai/gpt-oss-20b`). If only a Groq key is present, Groq is used automatically.
- **(b) Without any key:** `cp .env.example .env` and set `LLM_PROVIDER=none` (or just leave the key unset: the app then falls back to the offline NLP path and says so in the sidebar). Everything, including all tests, runs offline. Tests always use a mock LLM.
- **(c) Mock LLM demo:** `LLM_PROVIDER=mock` uses a deterministic offline stand-in, so the LLM path can be shown without a key.

`.env` is git-ignored. Never commit it.

**Or paste the key in the app:** the sidebar has a masked "Gemini or Groq API key" field; the provider is detected from the key's prefix (`AIza…` Gemini, `gsk_…` Groq). After you press Enter the field is cleared and only "key set: ••••••••" is shown. The key is used for that browser session only: it is never written to disk, `.env` or the session database, and never logged. "Forget key" removes it.

## Run the app

```bash
./run_app.sh                              # macOS/Linux: creates .venv on first run, then starts Streamlit
./run_app_linux.sh                        # Linux (e.g. BITS Prayogshala): checks Python >= 3.12, venv, install, start
run_app.bat                               # Windows: same checks, then starts Streamlit
streamlit run src/recurtrack/ui/streamlit_app.py
```

On macOS you can also double-click `run_app.command`. The sidebar shows the provider and model (never the key), an LLM on/off toggle and the live dialogue state.

Optional HTTP API (same assistant, same session store):

```bash
uvicorn recurtrack.api:app --port 8000    # then open http://localhost:8000/docs
```

## Commands

Run scripts as modules from the repository root:

```bash
python -m scripts.generate_statements     # regenerate synthetic statements (seed 17)
python -m scripts.build_nlu_data          # regenerate the NLU training set (seed 17)
python -m scripts.evaluate_detection      # detection P/R/F1 + stress tests -> docs/evidence/metrics.json
python -m scripts.evaluate_nlu            # intent accuracy, macro-F1, threshold choice -> metrics.json
python -m scripts.evaluate_llm_nlu --llm gemini --min-interval 4   # LLM-only vs hybrid, 1 run (needs a key)
python -m scripts.evaluate_llm_nlu --llm groq --min-interval 4     # same with Groq (comparison)
python -m scripts.run_transcripts         # UC1-UC7 + edge cases -> docs/05_transcripts.md
python -m scripts.build_evidence          # pytest log, junit.xml, versions, latency -> docs/04
python -m scripts.build_report            # docs -> docs/report/Technical_Report.{md,docx,pdf} (pandoc + Chrome)
pytest -v                                 # all tests, offline
ruff check . && ruff format --check .     # lint
python -m scripts.check_secrets           # fails if a key-like string is committable
```

## Repository layout

See `docs/02_architecture.md` for the architecture, module interfaces and data description.

## Links

- GitHub: https://github.com/2025aa05641/recurtrack_prep
- Microsoft Stream video: [TODO: link]
