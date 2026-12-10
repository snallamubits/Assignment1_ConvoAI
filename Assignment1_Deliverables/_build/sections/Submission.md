@include cover.md title="Submission Package" sub="GitHub repository contents, setup and run instructions, configuration, tagging and final checklist"

## 1. Submission items required by the brief

| Item | Requirement | Status | Where |
|---|---|---|---|
| GitHub repository | Runnable source code, tests, dependency files, README with setup and run commands | Ready (source, 250 tests, `requirements.txt`, `pyproject.toml`, README) | repository root |
| Phase I tag | Tag named `assignment-1` | [TODO: create after the final merge] | `git tag assignment-1` |
| Faculty access | Faculty added to the repository; readable commit history kept | [TODO] | GitHub settings |
| Configuration template | `.env.example` with placeholders if configuration is required | Ready | `.env.example` |
| Technical report (PDF) | Problem, objectives, five use cases, architecture, design choices, implementation summary, transcripts, test results, limitations, Phase II, GitHub and video links | Ready except links and screenshots | `Technical_Report/Technical_Report.pdf` |
| Contribution matrix | One row per student: registration number, owned feature, files or functions, commit or PR links, video timestamps | Ready except commit links and timestamps | report Section 7; D5 |
| Microsoft Stream video | 12–20 minutes, faculty access, equal share per student | [TODO: record and upload] | Video Demonstration folder |
| AI-assistance disclosure | Meaningful AI assistance disclosed | Ready; all members to confirm | report Section 8 |
| No secrets or private data | Keys and private data kept out of repository, report and video | `scripts/check_secrets.py` passes; `.env` git-ignored | |

## 2. README (setup and run commands)

@include ../../../README.md demote=1 skipfirst=1

## 3. Configuration template (`.env.example`)

@include ../../../.env.example code=1

## 4. Pinned dependencies (`requirements.txt`)

@include ../../../requirements.txt code=1

## 5. Tagging and publishing steps

```
git checkout main && git pull
pytest -q                                  # 250 passed
ruff check . && ruff format --check .
python -m scripts.check_secrets            # must report no key-like strings
git tag -a assignment-1 -m "Assignment 1 (Phase I) submission"
git push origin assignment-1
```

Then add the faculty as repository collaborators, paste the repository URL and the tag into the README and the report, and rebuild the PDFs (`_build/build_all.py`).

## 6. Final checklist

| Check | Status |
|---|---|
| A fresh clone at the tag runs using only the README (`run_app.bat` / `run_app_linux.sh` / `run_app.sh`) | [TODO: verify on Prayogshala] |
| `pytest -q` is all green on Prayogshala; screenshot saved | [TODO] |
| Report, repository commits and video agree (files, functions, tests) | [TODO: final review] |
| All `[TODO]` markers in the report replaced (links, timestamps, commits, screenshots, Prayogshala versions) | [TODO] |
| Every member can explain and reproduce their claimed work (viva questions in D5) | [TODO] |
