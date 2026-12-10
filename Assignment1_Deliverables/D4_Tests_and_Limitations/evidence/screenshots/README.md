# Screenshot checklist (take these on BITS Prayogshala)

Save each one in this folder with the file name shown. Before every screenshot, make sure
no API key is visible anywhere: not in the terminal, the editor, the `.env` file or the
browser. The sidebar shows only the provider and model name.

Setup on Prayogshala (clean clone, fresh venv):

```bash
git clone <repo-url> && cd recurtrack_prep && git checkout assignment-1
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && pip install -e .
cp .env.example .env      # add the key yourself in an editor, never with echo
```

| # | File name | What to show | Owner |
|---|---|---|---|
| 1 | `01_clean_install.png` | Terminal: `python --version` (3.12) and the end of `pip install -r requirements.txt` | M4 |
| 2 | `02_tests_passing.png` | Terminal: end of `pytest -v` with the "N passed" line | M4 |
| 3 | `03_lint_and_secret_check.png` | `ruff check .` and `python -m scripts.check_secrets` both clean, plus `git check-ignore .env` | M4 |
| 4 | `04_app_startup.png` | Streamlit app just opened: welcome message, sidebar with provider/model and LLM toggle | M4 |
| 5 | `05_uc1_load.png` | UC1: "load the salaried sample", the table with confidence and the bar chart | M2 |
| 6 | `06_uc2_missing_info.png` | UC2: "what are my subscriptions?" before loading, then "salaried" | M3 |
| 7 | `07_uc3_confirm_loop.png` | UC3 on the family sample: "it's quarterly", "no, that's food" with the "Next (n left)" question | M3 |
| 8 | `08_uc4_correction_undo.png` | UC4: "I cancelled the gym", "Spotify is actually ₹199", "undo" with old → new totals | M3 |
| 9 | `09_uc5_followups.png` | UC5: "why did you flag Spotify?" (evidence rows), "how much was it in August?", "and in October?" | M1 |
| 10 | `10_uc6_what_if.png` | UC6: "what if I cancel Netflix and Spotify?" and the unchanged total afterwards | M3 |
| 11 | `11_uc7_summary_export.png` | UC7: "summary" table and the CSV download button (open the CSV too) | M4 |
| 12 | `12_edge_invalid_csv.png` | E1: upload `data/statements/edge_invalid_rows.csv`, skipped rows listed | M2 |
| 13 | `13_edge_injection.png` | E4: upload `edge_prompt_injection.csv`, total stays ₹649 | M2 |
| 14 | `14_edge_llm_fallback.png` | E6: LLM toggle on with `LLM_PROVIDER=gemini` and no network or a wrong model id: reply still comes, caption shows `nlp_fallback`, sidebar warning | M4 |
| 15 | `15_state_panel.png` | Sidebar dialogue-state panel mid-conversation (stage, asking_about, focus, undo_steps) | M3 |
| 16 | `16_llm_path_caption.png` | With a Gemini key: a low-confidence turn whose caption shows `source: llm` | M1 |
| 17 | `17_m1_evaluation.png` | `python -m scripts.evaluate_nlu` output (accuracy, threshold) and `evaluate_llm_nlu --llm gemini` summary | M1 |
| 18 | `18_m2_evaluation.png` | `python -m scripts.evaluate_detection` output (P/R/F1 and stress tests) | M2 |
| 19 | `19_m3_session_resume.png` | Start a session, click "New session", then "Resume saved session" and show the restored chat | M3 |
| 20 | `20_api_docs.png` | `uvicorn recurtrack.api:app --port 8000` and the `/docs` page with a `/chat` call | M4 |
| 21 | `21_transcripts.png` | `python -m scripts.run_transcripts` output and the top of `docs/05_transcripts.md` | M4 |
