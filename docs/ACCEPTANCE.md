# Acceptance report

December 23, 2026. "Done" means built and checked by the agent that built it. Nobody outside has used CloudProbe yet.

## The plan's checklist

| Requirement | Status | Where to look |
|---|---|---|
| Independent build | **Done** | `python3 serve.py`, nothing to install. `uv.lock` pins the science packages. Works from a copy with no other folders |
| Three U.S. states, one untouched | **Done** | Maryland, California, and Georgia held out. [DATA.md](DATA.md), `results/split_manifest.json` |
| Models trained from source data | **Done, two models** | [MODEL_CARDS.md](MODEL_CARDS.md), `models/`, `results/predictions_*.parquet` |
| Third model, fault visibility | **Not built, on purpose** | Too few trustworthy labels. The count is in the model cards |
| Usable application | **Done** | Cases, reveal, retest, record, compare, HeatTrace, CSV import, export, print, presentation, reset |
| Reproducible science | **Done, with one gap** | [FINDINGS.md](FINDINGS.md), [example case](example-case/REPORT.md). Gap: version 2 of the retest rule, which scored the Maryland 2015-16 run, was not kept. Version 3 gives a similar result |
| Retest blind to later readings and labels | **Done** | [example case](example-case/REPORT.md), `tests/`, and the "Scramble" button |
| Design review with two concepts | **Done, agent critique only** | [design/REVIEW.md](design/REVIEW.md) |
| Two rounds of adversarial review and a pre-mortem | **Done, agents only** | [CHECKS.md](CHECKS.md), [PREMORTEM.md](PREMORTEM.md) |
| Verification and result log | **Done** | [CHECKS.md](CHECKS.md) |
| Operator and presenter guides | **Done** | [OPERATOR_GUIDE.md](OPERATOR_GUIDE.md), [PRESENTER_GUIDE.md](PRESENTER_GUIDE.md) |
| "A new viewer can explain it" | **Not tested** | Needs a real person. Try it on someone who has not seen it |

## Changed from the plan, by the user's choice

- Testing used the in-app browser on this Mac, not a cloud browser.
- Python scoring and automated tests ran on this Mac.

## Completed, tested, untested, research only

| | |
|---|---|
| **Completed and tested** | Eight built-in cases, reveal, both retest methods, record, export and replay, CSV checks, compare, presentation, keyboard route, phone and laptop sizes |
| **Completed, lightly tested** | CSV files from real plants. We used one real recording cut into an example, a broken version of it, and edited copies. Exports from commercial monitoring systems are untested |
| **Untested** | Real screen readers, Safari and Firefox, touch hardware, a projector, a live alert feed, any actual user |
| **Research only** | HeatTrace, the sunlight model outside Maryland and La Réunion, the brightness index as a stand-in for direct sun |

## Unresolved risks, and what would settle them

| Risk | Evidence that would settle it |
|---|---|
| A simple rule with no learning is about as safe | A new site, scored once, with "real recoveries closed at the same error rate" as the only question, written down first |
| The cloud illusion is shown cleanly on one shaded circuit | One-minute readings with a light sensor from several arrays with known shade |
| No service records, so no repair was ever confirmed | An operator's work orders joined to readings |
| Random stops defeat two retests | Longer watching, or fault codes from the inverters |
| Georgia's 40 inverters are one farm | More held-out farms with different owners |
| 355 of 597 returned stops stayed open. Too cautious? | An operator saying how many open cases they can live with |
| The freeze log was written by the agent it binds | A dated commit or a note sent to a teacher before the next test |
| Originality rule and AI help | A written answer from the organizers. See [AUTHORSHIP.md](AUTHORSHIP.md) |
