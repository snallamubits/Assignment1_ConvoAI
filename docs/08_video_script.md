# 8. Video Plan (Microsoft Stream, 16 minutes)

The brief asks for 12–20 minutes with every member identified and given an equal share. Plan:
1 minute shared introduction, 3.5 minutes per member, 1 minute shared wrap-up. Each member's
full script (what to show, what to say) is in section 7 of their own document in
`docs/members/`.

**Before recording (on BITS Prayogshala)**
- Fresh clone at tag `assignment-1`, venv created, `pip install -r requirements.txt && pip install -e .`
- `.env` created with the key typed in an editor off-screen. **Never show `.env`, the key, or
  `env` / `printenv` output.** Close any tab that shows the key.
- Terminal font large (≥ 16 pt), browser zoom 125 %, notifications off.
- Each member says their name and registration number at the start of their slot, with
  their webcam or name card on screen.

*Table 8. Recording plan.*

| Time | Who | What is shown | Use cases / tests |
|---|---|---|---|
| 00:00–01:00 | M1 (host) | Team and registration numbers, the problem in one sentence, repository structure (`tree -L 2`), `./run_app.sh` starting the app | App start-up |
| 01:00–04:30 | M1 Bharath M | NLU files; hybrid policy and threshold; a low-confidence turn with caption `source: llm`; follow-ups; `python -m scripts.evaluate_nlu`; `pytest tests/test_m1_nlu.py -q`; challenge: threshold choice and the vague-cancellation guard | UC5 |
| 04:30–08:00 | M2 Rakeshkumar Pudi | Detection files; load the salaried sample, confidence column and chart; "why did you flag Spotify?"; upload invalid and injection CSVs; `python -m scripts.evaluate_detection`; `pytest tests/test_m2_detection.py -q`; challenge: missed payments and two plans | UC1, E1, E4 |
| 08:00–11:30 | M3 Saravanan Nallamuthu | Dialogue files and state panel; ask before loading; family confirmation loop; corrections and undo; what-if; resume a saved session; `pytest tests/test_m3_dialogue.py -q`; challenge: reference resolution and exact undo | UC2, UC3, UC4, UC6 |
| 11:30–15:00 | M4 Shweta Gaur | UI and LLM layer files; sidebar (provider/model, toggle, stats); summary and CSV export; LLM failure → NLP fallback; FastAPI `/docs` call; `python -m scripts.run_transcripts`; `pytest tests/test_m4_integration.py tests/test_use_cases.py -q`; challenge: ms timeout and circuit breaker | UC7, E6, API |
| 15:00–16:00 | M2 or M3 (host) | `pytest -q` (all green), `python -m scripts.check_secrets`, limitations, Phase II plan, thanks | All tests |

All seven use cases and three edge cases appear across the recording. After uploading:
check playback, set faculty permissions, and copy the real timestamps into
`07_contribution_matrix.md` and the report [TODO].
