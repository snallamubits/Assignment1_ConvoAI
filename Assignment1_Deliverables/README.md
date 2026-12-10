# Assignment 1 (Phase I) – Deliverables Index

RecurTrack (Group 17, Appendix A project #17, Recurring payment tracker). Each folder holds the
Word document (.docx) for one deliverable of the brief plus the supporting files copied from the repository.
The repository itself remains the source of truth.

| Folder | Brief item | Word document | Supporting files |
|---|---|---|---|
| D1_Problem_and_Use_Cases | D1 | `D1_Problem_and_Use_Cases.docx`: scope, users, objectives with metrics, functional requirements, 7 use cases with flows and success criteria, 7 edge cases, traceability | docs/01 |
| D2_Architecture_and_Design | D2 | `D2_Architecture_and_Design.docx`: design document with component, sequence, state and class diagrams, flowcharts, pipeline, data flows, interfaces, deployment, security, technology decisions | `diagrams/` (PNG + SVG) and `diagrams/source/` (Mermaid) |
| D3_Working_Core_Implementation | D3 | `D3_Working_Core_Implementation.docx`: startup commands, repository structure, code profile per module, source-code walkthrough per module, error handling, all transcripts | src, scripts, data, run scripts, requirements |
| D4_Tests_and_Limitations | D4 | `D4_Tests_and_Limitations.docx`: test strategy, expected vs actual for 7 scenarios and 7 edge cases, evaluation metrics, 12 defects fixed, limitations, full test inventory | tests, evidence (pytest log, junit, metrics) |
| D5_Member_Owned_Implementation | D5 | `D5_Member_Owned_Implementation.docx`: contribution matrix, measured module balance, each member's files, functions, design decision, challenge, run/test commands, video script, viva questions and commit table. | member notes, matrix, dev log |
| Technical_Report | Report | `Technical_Report.docx`: full report (problem, design, implementation, evaluation, limitations, transcripts) | `Technical_Report.md`, AI disclosure |
| Video_Demonstration | Video | `Video_Demonstration_Plan.docx`: time-coded plan, per-member scripts, upload checklist | video script |
| Submission_Package | Package | `Submission_Package.docx`: submission items and status, README, `.env.example`, requirements, tagging steps, final checklist | README, .env.example, requirements, run scripts |
| _build | – | Builds all Word documents: `python Assignment1_Deliverables/_build/build_all.py` (needs Node with `marked` and `docx`; `mermaid` + `puppeteer-core` only to re-render diagrams; set `NODE_DIR`). `find_duplicates.py` checks each document for repeated content | sections, diagrams, scripts |

## Still open (cannot be produced from the code)

- Commit hashes and PR links: each member pushes their own commits and pull request from their own GitHub account, then re-run `build_all.py`; `commit_evidence.py` lists each member's commits from `git log`.
- GitHub URL, Microsoft Stream link and video timestamps.
- Screenshots from BITS Prayogshala and its OS/Python versions.
- All four members confirm the AI-assistance disclosure.
