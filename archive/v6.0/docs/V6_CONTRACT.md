# CloudProbe v6: working contract for the team

Lead: Claude Code main session. Written 2026-12-26 before any v6 method was scored. Everything known about outcomes at this point is listed under "Already seen".

## Mission

Can ordinary solar telemetry and natural changes in sunlight and temperature reveal a physical defect before a conventional alarm, distinguish plausible mechanisms, say when the defect would be visible, and verify recovery? A negative finding counts as a result. Never tune until SI wins.

## Hard rules

1. **Never write outside v6 paths**: `science/v6/ results/v6/ models/v6/ data/raw/v6/ data/work/v6/ app/src/v6/ app/data/v6/ app/css/v6.css tests/v6_*.test.js tests/v6/ tests/fixtures_v6/ tools/v6_* docs/V6_*`. `results/v6/integrity_before.sha256` fingerprints 372 earlier files and is checked at the end.
2. **Old scripts overwrite frozen files.** Never run a script in `science/*.py`, `tools/*.mjs` or `results/` in place. Import its functions, or run it in the throwaway copy `/private/tmp/claude-505/s/646790579416/scratchpad/repro`. Never touch `scratchpad/pristine`.
3. Only the lead edits `app/index.html`, `app/src/main.js`, `package.json`, `PROGRESS.md`, `README.md`, `docs/AUTHORSHIP.md`, `science/v6/common.py`, this file, `docs/V6_PROTOCOL.md`, `docs/V6_REPORT.md`, and runs `graphify update .`.
4. Never open the sibling folder `Presidential SI Challenge`. Nothing is published, sent or bought. Never use the user's Chrome.
5. **PVDAQ 1202 and 1203: metadata only.** No time series. They stay sealed.
6. No recursive agents. At most 4 processes each. Use `.venv/bin/python`. No new dependencies. Smoke test before a sweep. Cache under `data/work/v6/<your area>/`.
7. Report what the evidence shows. A tie goes to the simpler method. Never invent a person, a label, a saving or a repair.

## Shared interface: `science/v6/common.py`

`stream(key, unit)` gives one device as a causal frame with columns `y ref n_peers spread light t_mod el az v i v_ref i_ref day`.

| key | device, unit | cadence | light | label source |
|---|---|---|---|---|
| `ca_2107` | 24 AC inverters, unit 0 to 23 | 5 min | brightness **proxy**, past scale, target excluded | daily DC **current** (`labels.ca_daily`, `ca_episodes`), a separate channel. Inferred, no work orders |
| `md_ground` | 7 DC circuits | 5 min | measured plane-of-array | about 4 string losses in 2018, inferred from the same power channel. Circular, so description only |
| `md_canopy` | 7 DC circuits | 5 min | Model A estimate or proxy | NIST-documented building shadow on circuit 1 (unit 0). Environmental, not a defect |
| `utfpr` | 2 strings of 8 modules, unit 1 = the string that was worked on | 10 s | measured irradiance | **Documented interventions by the experimenters**: added resistance (12), short of a module (10), open string (10), 7 days, all near 850 to 990 W/m². No clock in the file |

`BANNED` lists label-only channels. Reading one at runtime is a leak. Also banned as features everywhere: device number, site name, date, time since start of file, position in a sequence, anything scaled with future data.

UTFPR traps: 1 to 3 second runs labelled "open" beside the resistance trials are breaker switching (`blip=True`): mask 60 s around every label edge when scoring, and never learn from them. Label 4 (shadow) flickers and is not verified. See the correction below: 4 open trials are on string 1. Trials follow a script, so order, spacing and string identity must not be usable. Nearly all trials last 10 minutes, so an alarm that needs longer is **censored**, not slower. All trials are in strong sun, so they cannot support a visibility-versus-light model.

California traps: an alarm outside `ca_episodes` is not false by default, because that list needs 8 days and a healthy lead-in. Count false alarms only on device-days whose DC current ratio is healthy (0.96 to 1.04). Other days are "unknown" and reported.

### Records (JSON)

- **Episode** `{id, source, unit, type, evidence, onset_known, start, end, group, block, split}`. `evidence` is one of `documented_defect, controlled_intervention, inferred_electrical, environmental_shading, confirmed_restoration, unknown, simulation`. `start/end` are ISO times, or seconds for `utfpr`.
- **Decision** `{episode_or_stream, method, decided_at, read_up_to, action, reason, detail}`. `action` is `alarm, clear, hold, wait, abstain, retest`.
- **Visibility row** `{type, light_bin, output_bin, n_intervals, n_days, n_devices, fired, share, lo, hi, supported}`.

### Splits (development data only, fixed now)

- California: devices in 4 folds, `unit % 4`. Time: `fit` before 2021-06-01, `score` from 2021-06-15 (`CA_T0`). A method scored on fold k is fitted on the other folds before the cut. So every scored device is unseen and later. Shipped weights are refitted on all folds of the `fit` period only.
- UTFPR: leave one whole day out (7 days with trials, 10 without).
- Georgia, Maryland, La Réunion, UTFPR and TECNALIA are all development evidence. There is no untouched test site until 1202 or 1203 is approved.

## Already seen by the lead before this was written

v5's published numbers; the UTFPR label table with median currents and voltages per trial (V2 is about 7% low under resistance, about 23% low under a short, current is zero when open; no detector was run); TECNALIA monthly medians for five modules.

## What we already know about TECNALIA (18306410)

The archive holds 5 of the 7 modules in the poster (`data/raw/v6/tecnalia_poster/poster.pdf`). **Missing: JASolar1, the healthy reference, and JASolar2.** JaSolar3 was fitted at unstated times with 400 mΩ in series or 165 Ω in parallel. No file gives the dates. Ningbo (yellowing, ribbon break), Trina (corrosion), Atersa (microcracks, shorted cells) and Photowatt (cell cracks, ribbon break) were damaged before the record starts, so there is no onset. The metadata file has wrong coordinates for the weather station and an end date that disagrees with the data. Extracted at `data/work/v6/tecnalia/`.

## Who owns what

| Agent | Files |
|---|---|
| 1 data | `science/v6/data_*.py`, `science/v6/heat_*.py`, `science/v6/physics_*.py`, `results/v6/data/`, `data/raw/v6/`, `tests/v6/test_data.py`, `docs/V6_DATA.md` |
| 2 detect | `science/v6/detect_*.py`, `models/v6/detect*`, `results/v6/detect/`, `app/src/v6/lib/detect.js`, `app/data/v6/detector.json`, `tests/v6/test_detect.py`, `tests/v6_detect.test.js`, `docs/V6_DETECTION.md` |
| 3 observe | `science/v6/vis_*.py`, `science/v6/recover_*.py`, `models/v6/vis*`, `results/v6/visibility/`, `results/v6/recovery/`, `app/src/v6/lib/visibility.js`, `app/src/v6/lib/recover.js`, `app/data/v6/visibility.json`, `tests/v6/test_vis.py`, `tests/v6_visibility.test.js`, `docs/V6_OBSERVABILITY.md` |
| 4 evaluate | `science/v6/eval_*.py`, `results/v6/eval/`, `tools/v6_repro*.mjs`, `tools/v6_blind_runner.py`, `tests/v6/test_eval.py`, `docs/V6_EVALUATION.md`, `docs/V6_SITE_SCREEN.md` |
| 5 product | `app/src/v6/*.js` (not `lib/`), `app/css/v6.css`, `app/data/v6/cases/`, `app/data/v6/samples/`, `tools/v6_export*.mjs`, `tools/v6_replay.mjs`, `science/v6/cases_*.py`, `tests/v6_view.test.js`, `tests/v6_replay.test.js`, `docs/V6_DEMO.md` |

### Browser interfaces, so nobody waits

- `lib/detect.js`: `export const VERSION; export function detect(series, spec) -> { points:[{t, expected, lo, hi, residual, score}], alarms:[{t, reason}], hypotheses:[{id, name, score, why}], state }`. `series = {t[], y[], ref[], spread[], light[], v[]|null, i[]|null, v_ref[]|null, i_ref[]|null, step}` with `null` for missing. `t` in seconds. Pure and causal: point k never changes when later values change.
- `lib/visibility.js`: `export function visibility(table, {type, light, output}) -> {share, lo, hi, n, n_days, n_devices, supported}` and `export function pickRetest(series, evidence, table, opts) -> {objective, windows:[{from, end, why}], abstain}`. Reads no target value after the alert cleared.
- `lib/recover.js`: `export function recover(series, plan, opts) -> {action, at, reason, log[]}`.
- Hypothesis ids: `open_circuit, short_circuit, series_resistance, shunt_loss, string_loss, shading, common_cause, sensor_or_logger, unknown`.
- Every parity test compares JavaScript with Python on a real saved stream within 1e-6.

## Case picks, fixed before any detector ran

First milestone, two separate replays that are never joined together:

1. **Known electrical defect**: UTFPR, the first series-resistance trial on the last day that has all three trial types (day 16, start 1330781 s). Control: the healthy stretch on the same day closest in median irradiance to the trial, same length, at least 10 minutes from any label edge.
2. **Commit, reveal, recover**: California, the first `ca_episodes` loss that starts on or after 2021-06-15, lasts at least 14 days and has a restoration date, taken in order of start then inverter number. Control: the same inverter, 30 days earlier, if its DC ratio is healthy, else 30 days after restoration.

## Corrections (dated, nothing above was scored yet)

2026-12-26, found by agent 1, checked by the lead against the raw currents. No v6 score existed.

- UTFPR: four of the ten open-circuit trials (starts 989370, 1157236, 1243508, 1246513 s) are on **string 1**. String 2 therefore has 28 trials: 12 resistance, 10 short, 6 open. For unit 1 those four are times when the **reference** is dead: neither misses nor healthy time. The right answer is to abstain or name the reference.
- UTFPR has 9 daylight days without trials, not 10. Day 0 is night only.
- UTFPR label 0 is not clean in weak light. The string ratio is 0.977 to 1.000 at 800 to 1000 W/m2 but falls to about 0.25 at 200 to 400 (looks like unlabelled shade). Count false alarms by light band, and headline only strong light.
- UTFPR index is a row count, not a clock. Time since dawn is also a leak.
- `results/v6/data/episodes.json` = `{meta, episodes[], masks[], cases[]}`, zero-based units. California `split` is fit, score or purged. `outage` is the independent event (many restorations share a day). `restored=null` does not mean the loss continued; read `ended_by`.
- Picks: `utfpr:series_resistance:11` and `ca:inv13:2021-08-30` (unit 12).
- 2026-12-26, after the independent review: the locked protocol counts 3,490 unknown days in California. The scorer uses 3,434. The locked text stays as it was.
- 2026-12-26: no age limit was added to the detector's 72 readings. On data before June 2021 the reviewer's rule picks no limit. Three days, tried after the scores, would drop 2 of 22 false alarms and lose nothing. We will not tune on the scored period, so the weakness stays and is shown (recording E).
