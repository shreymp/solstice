# CloudProbe progress log

Survives context loss. Newest decisions at the bottom of each section. Spec: `CloudProbe_Build_Plan.md`.

## Permissions the user gave (2026-12-22)
- App testing may use the **in-app browser pane** (replaces the plan's cloud-browser rule). Do NOT use the user's Chrome.
- Python scoring and automated Python/Node tests may run on this Mac.
- Nothing is pushed to GitHub or published. The sibling folder `Presidential SI Challenge` must never be read or reused.

## Status (2026-12-23)
- [x] Protocol frozen and hashed before any Georgia value was opened (`docs/freeze_log.json`; no git, no outside witness)
- [x] Data, Model A, Model B, one Georgia score, one Georgia decision test
- [x] HeatTrace, retest policy version 3 (FROZEN, do not change), label audit: no third model
- [x] App: cases, retest, record, compare, HeatTrace, CSV, export, presentation
- [x] Two design directions, A chosen. Impeccable and UI UX Pro Max critiques
- [x] Round one reviews: science, software, usefulness, design, competition. Findings fixed (`docs/CHECKS.md`)
- [x] Docs: FINDINGS, DATA, MODEL_CARDS, BACKGROUND, AUTHORSHIP, guides, ACCEPTANCE, CHECKS, example case
- [x] Pre-mortem (`docs/PREMORTEM.md`) and round two review, all findings fixed (`docs/CHECKS.md`)
- [x] Final screenshots, clean-copy launch, 68 of 68 tests

Rules that must hold: never change the rule or Model B after the Georgia score. Never read the sibling folder. Nothing is published.

## Findings so far
- NIST weather station has a pyrheliometer (`Pyrh1`, direct beam) and shaded pyranometer (`Pyrad1`, diffuse): a real U.S. test of Model A is possible.
- NIST Canopy circuit sizes differ. Strings per combiner read from TN 1896 Fig. D-1: 10-14-14-14-12-12-10 (=86 published). Ground: 14x6 + 12 (=96 published). Energy shares agree. Raw kW ratios are misleading; scale by strings.
- NIST Canopy circuit 1 is all east-tilted and closest to Building 227, which NIST says shades the array. The opening "recovery" (2018-03-09) is therefore a continuing building SHADOW plus tilt, not an equipment fault. Say so.
- "SI" is the federal term that replaced "AI" on 2026-09-29 (challenge site, orise.orau.gov/ai-challenge).
- Two concurrent downloads share data/raw_manifest.json; run `acquire.py --verify` after downloads.
- **CA 2107**: 4,052 circuit-days sit at exactly 5/6 of neighbours (DC current), more at 4/6 and 3/6: real single-string outages on nearly every inverter, lasting days to months. They stay visible under cloud (~94% of the time at 10-20% output). Inverter clipping rarely hides them.
- **NIST Ground 2018**: circuits 1 and 6 (March), 2 (May), 7 (July) each lose exactly one string (1/14 or 1/12). By July 4 of 7 neighbours are degraded, so the peer median itself is wrong. Label screen tightened from +-7% to +-4.5% because of this. NOTE: this was found by looking at the Maryland final-test block, so that block is no longer untouched. Old-screen scores: MD .0831 / coverage .867, CA .0924 / .891. New-screen: MD .0683 / .924, CA .0908 / .884. Part of the gain is the screen dropping hard days from the score, so 'all eligible' rows must be shown beside it.
- **Canopy tilt shares**: first reading of Fig 2-2 had gables reversed; data fit corrected it to [1,.43,.29,.57,.50,.75,0]. Orientation-corrected opening case: 56% -> 100% -> 70%.
- **Model B**: learned point estimate does NOT beat the peer median. Learned interval does (Winkler score) for pooled training. Trained on Maryland alone and tested in California it is 16% WORSE than a constant band: one of two leave-one-site-out directions fails. So the app uses peer median as centre and the learned interval as uncertainty.
- **Model A**: 5.5 pp MAE at La Reunion vs 9.2 lookup; on Maryland measured beam 14.5 vs 17.3, but 90% interval covers only 45%. Needs a U.S.-adapted version.
- PVDAQ 2105 (HI) irradiance is stamped in UTC and looks satellite-modelled (integers, clean DNI): not independent light evidence.
- PVDAQ 2107 POA sensor lags power by ~15 min: not used for alignment.

## v4 study (2026-12-23, Claude Code, Sonnet 5.5) — see docs/V4_STUDY.md
- [x] Separate versioned code and outputs: science/v4_*.py, app/src/v4/, results/v4/, data/work/v4/. Policy 3, Model B, frozen docs, scores and checksums untouched (docs/v4_manifest.json)
- [x] Benchmark runs the app's own choose/decide on 1,910 California stop episodes; model-free control; fixed-band variant; causal peer-only brightness
- [x] Distinct episode / apparent clearing / documented return definitions; follow-up coverage; unknown excluded and reported
- [x] Tests: tests/v4.test.js (parity, no look-ahead, control has no model, DST, missing data, low reading between passes), tests/v4_view.test.js, tests/test_v4_episodes.py
- [x] History flag and regularised ranking compared at equal workload: the model did NOT beat the flag, so it is not kept. Georgia exploratory only
- [x] App page #/study (experimental, separate from the frozen demo)
- [ ] Independent site (template only), operator interview, real-user test, student reproduction, threshold sensitivity: NOT DONE

## v5 study (2026-12-23, Claude Code, Opus 5.6) — see docs/V5_STUDY.md
- [x] v4 audit repeated without v4's code: all seven counts match. New problems found: unfair 24-hour baseline, yardstick fails when neighbors stop too, three mislabeled coefficients
- [x] Protocol hashed before scoring v5 variants (`results/v5/protocol_lock.json`). California outcomes were already known: retrospective only
- [x] One engine for app and study (`app/src/v5/engine.js`). With the stop check off it reproduces all 17 v4 methods on 1,910 episodes
- [x] Result: a plain five-day watch beats v4 and our own v5 proposal on full stops (73 quiet, 32 repeats of 434). The proposal failed its main test (63, 39). Fewer repeats than v4 is not proven in California, and in Georgia the watch had more repeats than v4 (+4.4 per 100). Exposure and the learned ranking added nothing and were dropped
- [x] Shadows are the opposite: the five-day stop watch would close 332 of 348; two fair retests with the learned range close none and catch 333
- [x] Adopted rule: time for stops, light for partial losses. Joined after seeing results, so it needs a new site
- [x] App pages `#/v5`, `#/v5/queue`, `#/v5/results`. Frozen demo and v4 page unchanged
- [ ] New site, operator interview, user test, student exercises, screen reader, Safari, Firefox: NOT DONE. Templates are blank on purpose

## v6 study (2026-12-26, Claude Code, Opus 5.6) — see docs/V6_REPORT.md and docs/V6_STATUS.md
- [x] Five agents built data, detection, observability, evaluation and product. A sixth, which built nothing, challenged them
- [x] Result: v6 did not beat the simple rules. Its one planned win tied once the rival change detector was built fairly. No trained model earned a place
- [x] App pages `#/v6`, `#/v6/map`, `#/v6/file`, `#/v6/results`. Earlier pages and files unchanged (`science/v6/manifest.py`)
- [ ] Blind test, operator, reviewers, students: NOT DONE. The entry closes Monday, December 28, 2026, 5:00 pm Eastern

## v6.1 corrections (2026-12-27, Claude Code, Opus 5.6) — see docs/V6_1_REPORT.md
- [x] An outside AI audit (ChatGPT/Codex, supplied by the user) found errors in v6. The first build is kept in `archive/v6.0/`, its results unchanged in `results/v6/`
- [x] Fixed: one rule set for every recovery answer, nothing shown past the current moment, past-only states and labels, honest map, stricter uploads, replay, blind runner and benchmark
- [x] Result: detection counts did not move. No advantage over a fair change detector. A plain seven-day watch does nearly as well as the retest, only slower. Our "0 of 23" for it was wrong
- [ ] Blind test, real full-stop case, operator, reviewers, students, registration check: NOT DONE. Only people can do them: `docs/V6_1_SUBMISSION.md`

### Fresh review of v6.1 (December 27, 2026): done
- [x] Two blockers and ten smaller faults, all fixed with tests or corrected wording. Scripts: `data/work/v6_1/review/`. Item by item: `docs/V6_1_MATRIX.md`
- [x] Results regenerated, lock renewed, full rebuild run: 59 of 59 files. The run itself said 58, because its new time check read two infinities as different. That was fixed and the kept copy compared again (`data/work/v6_1/review/bench_run2.log`, `bench_run2_compare.log`)
- [ ] People only: registration check, releases, student work, PDF, video, operator interview, blind-test approval. See `docs/V6_1_SUBMISSION.md`
