# CloudProbe v4 study (experimental, separate from the frozen demo)

Written December 23, 2026, by Claude Code (model Claude Sonnet 5.5) for the student team, from `docs/SI_STRENGTHENING_PLAN.md` (a planning note from Codex).
**Frozen and untouched:** retest policy version 3, Model B, `docs/PROTOCOL*.md`, `docs/freeze_log.json`, every historical score, data and checksum file.
New code, new outputs, new version label: `v4-study-1` (JavaScript), `v4-1` (Python). Nothing is published, uploaded or deployed beyond a loopback server.

## What was built
| Piece | File | What it does |
|---|---|---|
| Episode and repeat definitions | `science/v4_episodes.py` | stop run, apparent clearing, documented return, distinct episode, follow-up coverage |
| Grid and episodes | `science/v4_prepare.py` | writes `data/work/v4/<site>_grid.f32`, `results/v4/episodes_<site>.json` |
| Benchmark on the **app's own code** | `app/src/v4/study.js`, `tools/v4_benchmark.mjs` | builds each episode into the app's series, runs `choose` and `decide` (the real selector and verdict), plus a model-free control and a fixed-band variant |
| Labels, scores, history, ranking | `science/v4_analyze.py` | stages `dev`, `test`, `ga` |
| App page | `app/src/views/study.js`, route `#/study` | the evidence and its limits for a person; reads `app/data/v4/summary.json` (`science/v4_export.py`) |
| Tests | `tests/v4.test.js`, `tests/v4_view.test.js`, `tests/test_v4_episodes.py`, `tools/v4_trace.mjs` → `tests/v4_traces.json` | parity, no look-ahead, control has no model, DST, missing data, episode rules, page renders |

## Definitions (fixed before the held-out block was scored)
- **Stop run:** target under 2% of rating while the peer median is at least 30%, three intervals (15 min) in a row. A missing reading breaks a run. Alert = third interval.
- **Apparent clearing (decision time):** 30 minutes in a row at 50% or more of the peers while the peers make at least 10%. This can happen under cloud. The app's evidence is frozen here.
- **Documented return:** 30 minutes at 80% or more of the peers while the peers make at least 30%: normal output in light strong enough that the stop would show. **Only this ends an episode.** A stop run after an apparent clearing but before a documented return is the *same* episode continuing, not a new stop.
- **Stopped again:** any stop run after the apparent clearing and within 7 days after the close. Split into *continued* (before the documented return) and *new episode* (after it). Recurrence is the second kind only; both are shown.
- **Follow-up known:** at least 24 strong-light intervals in the 7 days, with the target read in 80% of them, or a stop was seen. Otherwise **unknown**, never counted quiet. Reported per method.
- **Simulated closure** = the app's evaluation-mode outcome "Recovery supported". The app's own recommendation (a person reviews; it never says "repaired") is recorded separately (`app` vs `sim` in `results/v4/decisions_*.json`).
- **Causal brightness:** neighbours only, scaled by their own 95th percentile over the 60 days **before** the decision. The frozen benchmark scaled with the full record and a median that included the target.
- **Peers:** the app's rule (8 nearest by number, target excluded, at least 3 reporting).

One definitional change was made after seeing **development** rows only: the first version counted a 30-minute run at 50% of cloud-dimmed neighbours as a "restart", which made 85% of immediate closes "repeat" mostly by chopping one intermittent stop into many. The documented-return rule above replaced it before any held-out row was scored. Sensitivity to the thresholds was **not** run.

## Splits
Episodes ordered by decision time; outage clusters (same inverter, stops under 14 days apart) stay whole; 14-day gaps drop anything whose decision or follow-up crosses a boundary. California: train 961, tune 373, **test 434** (later dates), 142 dropped. Operating points were chosen on train+tune by a rule written in `v4_analyze.py` and saved in `results/v4/operating_points.json` before the test block was scored.

## Results (California, held-out later dates, 434 episodes, 24 inverters; intervals resample inverters)
Per 100 episodes. "Quiet" = closed and 7 quiet days. "Again" = closed and stopped again.

| Method | Closed | Quiet | Again | Again per close |
|---|---:|---:|---:|---:|
| Close at once | 434 | 24.4 | 75.6 | 76% |
| Wait 24 h then look | 403 | 20.0 | 72.8 | 78% |
| Frozen matching (reference, uses Model B) | 202 | 12.0 | 34.6 | 74% |
| Model-free control (tuned on dev) | 85 | 6.0 | 13.6 | 69% |
| Four checks, fixed range (tuned on dev) | 205 | 17.1 | 30.2 | 64% |
| **App: four checks, learned range** | 157 | 12.7 | 23.5 | 65% |

What this says, no more:
1. **The app is much safer than closing at once or waiting a day** (about 52 fewer repeat stops per 100, interval −57 to −39) but it closes about 12 fewer per 100 quietly. Even so, **65% of its closes stopped again within a week.** This farm has chronic trippers. Not a safety result.
2. **Pre-specified comparison, against the model-free control: the answer to "more resolved without more repeats?" is no.** The control (tuned on development data, frozen) closes less than half as many cases (85 against 157). App minus control: +6.7 quiet closes per 100 (interval 3.1 to 11.4) but also **+9.9 repeat stops per 100 (interval 3.9 to 16.7)**. This is a regression against the plan's goal, reported as such.
   *Post hoc, added after the test block was first looked at:* matching the control to the app's number of closes (setting 193 vs 157 closes, chosen by close counts only, not pre-specified) the app's closes stopped again 65% of the time against 75%; difference −17 to −1 points. A small edge that was not planned and should not be the headline.
3. **The learned range (Model B) adds nothing here.** The same four checks with a fixed ±0.05 band closed more (205), with more quiet closes (74 vs 55) and the same repeat share (64% vs 65%; difference −4 to +6 points). Consistent with the earlier finding that the learned range matters little for decisions. The ±0.05 was chosen on development data.
4. **Frozen matching vs model-free control:** the old reference closes more than the control because the control's evidence is stricter. Not a like-for-like pair, kept for continuity only.
5. **Calendar-block resampling** (90-day blocks, shared weather) gives 19.8 to 28.5 repeats per 100 for the app, against 17.9 to 26.4 resampling inverters: the same story.

### Recent-alert flag (previous stop episode on the same inverter started within 30 days)
Among the app's closes with known outcomes on the held-out block: flag on, 71% stopped again (95 of 133); flag off, 29% (7 of 24). Leaving each inverter out in turn the gap stays 38 to 46 points. It is a **description**: it also means the flag is on for 85% of the app's closes, so holding them back sends 133 of 157 cases to a person to keep 17 quiet closes against 7 repeats (3.9 quiet and 1.6 repeats per 100). That is a workload most operators will not accept; at 20% review the model only caught 28 vs the flag's 21.

### Learned ranking (small L2 logistic regression, history only)
Gate (written first): at least 150 closed training cases with 30 repeats on 12 inverters, and 60 and 12 in tune and test. Met: 242 train closes (190 repeats, 20 inverters, 50 outage clusters), 101 tune, 157 test. Features: counts of earlier episodes in 30 and 90 days, days since the previous apparent clearing on that inverter, original stop duration (apparent clearing minus first stop), hours of normal operation since the clearing, a missing-history flag. No inverter or site identifiers, no future data. Regularisation tuned on tune. **At the flag's workload (133) the model caught 95 repeats, the flag 95 (difference −2 to +3).** At 10% review both caught 14, at 20% 28 vs 21, at 30% 42 vs 36. The comparison is close to uninformative, because the flag marks 85% of closes, so the 'same workload' is almost everything. **Decision: do not keep the learned addition** (not shown better than the flag). Keep the flag as a description only, shown to a person. The model's scores were never validated as probabilities and the app does not use them.

### Georgia (exploratory only; no tuning; no blind claim)
`results/v4/summary_ga_exploratory.json`. The frozen 30-day table was reproduced exactly from `results/trips_ga_9069.parquet`: 18 of 159 (11%) vs 22 of 83 (27%). Under the v4 definitions on the same farm the app closes 305 of 1,129 with 69 stopped again; the fixed band closes 356 with 96. Georgia informed the history idea, so none of this confirms it.

### Parity (what is and is not shown)
- `tests/v4.test.js` builds the built-in California and Georgia cases (`ca-stop`, `ca-string`, `ca-cleared`, `ca-nowindow`, `ga-stop`, `ga-miss`) through the benchmark's own path: grid slice → `episodeInputs` → series → the app's `choose` and `decide`. The grid holds the same readings the app opens (worst gap under 2e-5). With the case's stored brightness, windows, reasons, reads and outcomes equal the saved traces for both methods.
- Replacing the stored brightness by the new causal peer-only brightness changed **none** of the 12 window/outcome pairs on those cases. That says nothing about how often it changes the 1,910 episodes, which were not run both ways.
- The app and the benchmark share one code path (`choose`/`decide`); the other tests check that no later reading can reach it.

## Limitations
- One farm, one owner, no logs, no operator, no student user. Only one site's data tuned or tested v4.
- Episodes come from long outages on few inverters. Inverter resampling is the unit; intervals are wide and the 85%-of-closes flag shows how much of the signal is chronic units.
- Model B was trained on this farm's early years. The held-out dates are later than its training, but the farm is not new to it.
- The definitions of restart and repeat were chosen here; one revision after seeing development rows. No sensitivity analysis of the thresholds.
- Brightness is recomputed causally, so counts differ from the frozen benchmark (which also dedups one alert per week per inverter). The two are not comparable and are not mixed.
- The test stage ran twice: once, then again after adding the equal-workload and flag-withholding summaries. Operating points were unchanged. `operating_points.json` carries the hash of the analysis code from the first (dev) run.
- Georgia's follow-up is similar but reuses the California operating points; it is not independent confirmation.

## What remains (not done, not faked)
1. Independent site: `docs/V4_SITE_PROTOCOL.md` is a template; PVDAQ 1202 and 1203 were not checked (a download was not permitted). Operator answers are blank.
2. Real-user test: `docs/V4_USER_TEST_CHECKLIST.md` is empty on purpose.
3. Students must reproduce a case and the Georgia counts and write one decision up themselves (`PROGRESS.md` for dates).
4. Sensitivity of episode definitions; a site-stage in `v4_analyze.py` for a new site.
5. The Maryland sequence "decide before the reveal" already exists in the frozen demo; a v4-specific scramble for the study page was not added.
6. Novelty comparison (peer monitoring, low-light suppression, fixed waits, tuned matcher): not rewritten. Use `docs/BACKGROUND.md` leads and avoid "first" claims.

## Reproduce
```
cd science && ../.venv/bin/python v4_prepare.py ca_2107 ga_9069      # grid and episodes
cd .. && node tools/v4_benchmark.mjs ca_2107 && node tools/v4_benchmark.mjs ga_9069   # ~4 and ~2.5 minutes
cd science && ../.venv/bin/python v4_analyze.py dev && ../.venv/bin/python v4_analyze.py test && ../.venv/bin/python v4_analyze.py ga && ../.venv/bin/python v4_export.py
npm test && .venv/bin/python -m unittest tests/test_v4_episodes.py
```
