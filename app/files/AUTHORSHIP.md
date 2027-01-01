# Who did what

Read this before entering anything. The challenge asks for original student work and for every tool to be cited.

| Work | Done by |
|---|---|
| Written plan (`CloudProbe_Build_Plan.md`) | Supplied to the agent before the build. The team should state who wrote it and how |
| Data preparation, model training, scoring, app, tests, documents, design | Claude Code, an AI coding agent (model: Claude Opus 5.6), December 22 to 23, 2026 |
| Protocol review before the Georgia score, called "outside review" in `PROTOCOL.md` | A second AI model. Not a person and not independent in the scientific sense |
| Science, software, usefulness, design and competition reviews | AI subagents. Agent critique, not user feedback |
| Freeze log (`docs/freeze_log.json`) | Written by the same agent it constrains. It shows file hashes and times, but nobody outside witnessed it |
| v4 study (`docs/V4_STUDY.md`, `science/v4_*.py`, `app/src/v4/`, `app/src/views/study.js`, `tests/v4*`, `tools/v4_*`, the three `docs/V4_*.md` files) | Claude Code, an AI coding agent (model: Claude Sonnet 5.5), December 23, 2026, from `docs/SI_STRENGTHENING_PLAN.md`, a planning note written by Codex (another AI agent). No student has yet reproduced, changed or explained any v4 step |
| v5 study and recovery watch (`docs/V5_*.md` except the plan, `science/v5_*.py`, `app/src/v5/`, `app/css/v5.css`, `tools/v5_*`, `tests/*v5*`) | Claude Code, an AI coding agent (model: Claude Opus 5.6), December 23, 2026, from `docs/V5_IMPROVEMENT_PLAN.md`, written by Codex (another AI agent). The adversarial review was done by the same agent that built it. No student or operator has taken part |
| v6 study and "Spot the defect" (`docs/V6_*.md`, `science/v6/`, `app/src/v6/`, `app/css/v6.css`, `app/data/v6/`, `tools/v6_*`, `tests/v6*`) | Claude Code, an AI coding agent (model: Claude Opus 5.6), December 26, 2026: one lead session, five subagents that built it and one more that tried to break it. Work order: `CloudProbe_v6_Claude.md`, supplied by the user. The team should state who wrote it and how. No student, teacher or operator has taken part |
| v6.1 corrections (`docs/V6_1_*.md`, `results/v6_1/`, `app/data/v6_1/`, and changes inside `science/v6/`, `app/src/v6/`, `tools/v6_*`, `tests/v6*`) | Claude Code, an AI coding agent (model: Claude Opus 5.6), December 27, 2026: one lead session and its subagents. The errors were found by an audit from ChatGPT/Codex, another AI, supplied by the user. The team should state who ran that audit and how. No student, teacher or operator has taken part |
| Measurements | NIST, the U.S. Department of Energy's Open Energy Data Initiative, the University of La Réunion, and (v6) UTFPR in Brazil and TECNALIA in Spain |

No operator, teacher, engineer or student has tested the app yet.

## What the team must do itself

1. Decide whether this level of AI help fits the challenge's originality rule. Ask the organizers if unsure.
2. Name Claude Code in the entry, with what it did.
3. Write the narrative, slides and video in your own words. Do not paste these documents in.
4. Rerun the work, change something, and be able to explain every step without notes.
5. Keep dated notes of what each member did, learned and changed.
6. Read each source in `BACKGROUND.md` before citing it.
7. Show it to someone who runs a solar site and write down what they say.

## v4 additions
- Every v4 file is listed with a SHA-256 in `docs/v4_manifest.json`, with the same check showing that every file that existed before is unchanged except the ones named there.
- The independent-site protocol and the user-test checklist are empty templates. Nothing in them has been done by anyone. Do not describe them as validation.
- The plan said to document what students actually did. As of this note, students did none of the v4 work.

## v5 additions
- Every v5 file is listed with a SHA-256 in `docs/v5_manifest.json`, with a check that every earlier file is unchanged except the ones named there.
- The California outcomes were known before v5 was designed. Do not call v5 a blind test.
- `V5_INDEPENDENT_SITE_PROTOCOL.md`, `V5_USER_TEST_CHECKLIST.md` and `V5_STUDENT_EXERCISES.md` are unfilled. Do not describe them as done.

## v6 additions
- Every v6 file is listed with a SHA-256 in `docs/V6_manifest.json`, with a check that every earlier file is unchanged except the seven named there.
- The v6.1 corrections are listed in `docs/V6_1_manifest.json`. The original v6 results, models and app data are unchanged, and the whole original build is in `archive/v6.0/`.
- The audit behind v6.1 and the reviewer who rechecked it are also AI. Neither is independent validation.
- The reviewer who challenged v6 was another AI agent. It had not built anything, but it is not an outside person. Do not call it independent validation.
- `V6_OPERATOR_INTERVIEW.md`, `V6_REVIEWER_STUDY.md`, `V6_STUDENT_EXERCISES.md` and the student lines in `V6_CONTRIBUTIONS.md` are unfilled. Do not describe them as done.
