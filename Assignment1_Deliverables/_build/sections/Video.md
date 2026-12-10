@include cover.md title="Video Demonstration Plan" sub="Microsoft Stream recording: time-coded plan, per-member scripts and submission checklist"

## 1. Requirements from the brief

| Requirement | How the plan meets it |
|---|---|
| 12–20 minute screen-and-voice demonstration | 16 minutes planned |
| All four members individually identified with meaningful presentation and execution time | Each member opens their slot with name, registration number and webcam or name card; 3.5 minutes each |
| Each member identifies their own files, functions, classes, APIs or configuration | Every member script starts in their own folder (`nlu/`, `detection/`, `dialogue/`, `llm/` + `ui/`) |
| Explain a design choice, run or test their own implementation, describe a technical challenge | Each script has a design-decision line, a live run, a `pytest` command and a challenge line |
| Show start-up, repository structure, the scenarios and working code | 00:00–01:00 shows `tree -L 2` and the app starting; all seven use cases appear across the slots |
| Slides only or one presenter for all four is insufficient | No slides; each member speaks in their own slot |
| Upload to Microsoft Stream with a working institutional link; test playback and faculty permission | Checklist in Section 4 |
| Report, commits and video must agree | Files shown on screen are the files in each member's commit table (D5) |

## 2. Recording plan

@include ../../../docs/08_video_script.md demote=1 skipfirst=1

## 3. Per-member scripts

Each member's full script (what to show and what to say, with timestamps) is reproduced from their member document.

@include ../../../docs/members/M1_Bharath.md demote=1 section="## 7."

@include ../../../docs/members/M2_Rakeshkumar.md demote=1 section="## 7."

@include ../../../docs/members/M3_Saravanan.md demote=1 section="## 7."

@include ../../../docs/members/M4_Shweta.md demote=1 section="## 7."

## 4. Upload and submission checklist

| Step | Status |
|---|---|
| Record on BITS Prayogshala from a fresh clone at tag `assignment-1` | [TODO] |
| Confirm no key, `.env` content or personal data is visible in any frame | [TODO] |
| Upload to Microsoft Stream; set access for the course faculty | [TODO] |
| Test playback from a second (faculty-equivalent) account | [TODO] |
| Copy the real timestamps into the contribution matrix (D5) and the technical report | [TODO] |
| Paste the Stream link into the README and the technical report | [TODO] |

**Microsoft Stream link:** [TODO: Stream URL]
