# 9. AI Assistance Disclosure

The brief asks us to disclose meaningful AI assistance. We used AI assistance substantially,
and we describe it here as it happened. [TODO: all four members read and confirm this
statement before submission.]

## 9.1 Tools used

| Tool | Version / model | Used for |
|---|---|---|
| Claude Code (Anthropic), desktop app | Claude Opus 5.5 (`claude-opus-5-5`) | Drafting code, tests, synthetic data generator, evaluation scripts, documentation and diagrams, following our written project instructions (`CLAUDE.md`) phase by phase |
| Google Gemini | `gemini-3.1-flash-lite` | **Part of the product**: the optional LLM path for low-confidence turns and number-checked rephrasing. Not used to write the project |

## 9.2 How we worked with it

- **We set the design.** The project choice, functional requirements, use cases, module
  split (25 % each), technology constraints (hybrid NLP + LLM, deterministic numbers, offline
  fallback, mock LLM for tests) and secret-handling rules were written by us in `CLAUDE.md`
  before any code was generated.
- **Phase gates.** Work was done in seven phases. After each phase we reviewed the output, ran
  the tests ourselves, and approved the next phase. We chose the Gemini model.
- **Verification, not trust.** Every claim in the report is backed by a test or a script
  output in `docs/evidence/`. The AI's own early mistakes were caught by these checks and are
  recorded in `docs/dev_log.md`, for example: an over-optimistic threshold from
  cross-validation (0.20), a missing-payment recall of 0.31, a Gemini timeout passed in
  seconds instead of milliseconds, a vague message that cancelled a charge, a declared but
  unused dialogue stage, and weak test assertions. An early draft of the dev log also
  contained "bugs" that never happened; we removed them so the log only records real events.
- **Ownership.** Before submission each member reviews their module line by line, practises
  the viva questions in their member document, and makes at least one improvement of their
  own in their branch [TODO: each member describes their own change and links the commit].
- **No secrets or personal data** were shared with the assistant: it never read `.env`, and all
  statement data is synthetic.

## 9.3 What we can each explain and reproduce

Every member can run their module's tests and evaluation from a clean clone using the
commands in their member document, explain the design decision and the technical challenge
in their section, and answer the listed viva questions.
