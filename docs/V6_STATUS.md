# CloudProbe v6: status

> **Superseded on December 27, 2026 by v6.1.** An outside audit found errors in the code and wording below. Corrected numbers: [V6_1_REPORT.md](V6_1_REPORT.md). This page is kept as it was written, so the change can be seen. The full original build is in `archive/v6.0/`.

December 26, 2026. Evidence for each line is in `V6_REPORT.md`.

## Done and checked

- [x] Measured replay, app against evaluator, six recordings: `npm run demo:v6`
- [x] Data register with sources, licenses, checksums: `V6_DATA.md`, `data/raw/v6/manifest.json`
- [x] Detector, fault naming, visibility map, retest and recovery watch, in the app under `#/v6`
- [x] Protocol hashed before the first v6 score. Later entries dated
- [x] Every method scored beside simple rivals, per site and per inverter, with parts removed
- [x] v5's claims rechecked from raw decisions. Four corrected
- [x] Independent agent review. One blocker and nine fixes handled, listed in the report
- [x] Clean rebuild and compare: `npm run bench:v6`, all 34 rebuildable files match, 33 minutes
- [x] Tests: 172 JavaScript, 21 older Python, 57 v6 Python, all passing
- [x] Older files fingerprinted before and after: `V6_manifest.json`
- [x] One-shot blind runner, rehearsed on made-up data, now with the fair rival
- [x] Student exercises, operator interview, reviewer study and scenario tool: written, **not used by anyone**

## Tried, and the answer was no

- [x] Trained detectors against a plain rule: no advantage
- [x] v6 against change detection: won the planned test, tied a fairer one
- [x] v6 recovery against its own copy with no model: tie. Against v5 on real returns: 2 fewer
- [x] Picking windows to tell causes apart: no better than random
- [x] Thermal history: no useful gain
- [x] Trained visibility map: slightly better score, no decision changed

## Unsupported

- [ ] Cracks, shunt loss, soiling, ageing
- [ ] Naming a fault from power alone
- [ ] Confirming that a repair happened or worked
- [ ] Any figure for money, other sites or the country

## Needs a person

- [ ] **Entry deadline: Monday, December 28, 2026, 5:00 pm Eastern, says the website.** The older guidebook says December 23. Confirm by email. See `V6_COMPETITION_CHECK.md`
- [ ] Originality: ask the organizers whether this much AI work is allowed. **Hiding AI use can disqualify a team**, so name it in the entry
- [ ] Narrative, slides and video in the students' own words
- [ ] Students redo, change and explain the work, and sign `V6_CONTRIBUTIONS.md`
- [ ] Approval, witness and operator margins for a blind test. PVDAQ 1202 stays sealed until then
- [ ] Operator interview and blinded reviewers
- [ ] PVPRO comparison: approve the package first

## Not tested

- [ ] Safari, Firefox, a real phone, a screen reader, a printed page. Checked only in the built-in browser, from 390 to 1920 pixels wide
