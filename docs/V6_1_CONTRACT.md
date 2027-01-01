# v6.1 contract

December 27, 2026. An outside audit of v6 found release blockers. This file fixes names and rules so several people can repair them at once. The numbered items are the audit's.

## Where things live
- `results/v6`, `data/work/v6`, `models/v6`, `app/data/v6` and `archive/v6.0` are the first v6. **Read only.** `common.OLD` points at the dated records (plan, protocol lock, site screen, provenance).
- Corrected output goes to `results/v6_1`, `data/work/v6_1`, `models/v6_1`, `app/data/v6_1` through `common.OUT`, `WORK`, `MODELS`. v6 source is edited in place; the originals are in `archive/v6.0`.
- Never edit: anything under `app/src/lib`, `app/src/v4`, `app/src/v5`, `science/*.py` (outside `science/v6`), `science/v6/eval_metrics.py`, `docs/V6_PROTOCOL.md`, `app/files/V5_IMPROVEMENT_PLAN.md`, `app/data/model_b.json`. Wrap them from v6 code.
- New files have `v6` in their path. JavaScript tests: `tests/v6_1_*.test.js`. Python tests: `tests/v6/test_v61_*.py`.
- Red first: write the failing test, save its failing output to `data/work/v6_1/red/<item>.txt`, then fix the cause.
- No rule or threshold is chosen from score-period results. Alarm times of the shipped detector do not change.

## One recovery state machine (`app/src/v6/lib/recover.js`)
`commitRetest(series, table, opts)` decides the **kind** from readings before the clearing only:
- `retest`: a partial loss was seen (`partial(series)` is not empty). Mixed cases go here, and a later full stop still holds them.
- `stop_watch`: no partial loss, and a full stop **was** seen: 3 readings in a row under 2% with neighbors at 30% or more.
- `cannot_judge` (reason `no_evidence`): neither. An empty list is not proof of a full stop.

`stateAt(series, plan, cut)` is the only source of an action. It reads nothing at or after `cut` (target **and** neighbors) and returns `{ kind, phase, action, code, at, index, reason, windows, log, through }`:
- `phase`: `watching` or `decided`. `action` while watching is `wait`.
- `action` when decided: `clear`, `hold`, `abstain`, `incomplete`, `wait` (undecided at day 7, only when seven days were really read).
- The record ending before the horizon without a decision is `incomplete`. No text may say "day 7" then.
- Since `v6-recover-3`: three readings near zero since the clearing (15 minutes in all, in a row or not) while the neighbors make at least 10% give `hold`, code `zeros`, for every kind of watch.
- `clear` in a stop watch needs positive coverage: strong-light readings present on the days watched and 80% of them read. No strong-light reading at all is not coverage.
- Shared outage, unknown, no window, missing neighbors: never `clear`.
- `windows` holds only windows whose half hour has ended by `cut`. A window becomes known as neighbors arrive.

Page, print, export, replay, demo and `science/v6/recover_engine.mjs` all call `stateAt`.

## Clocks and cuts
Six different moments, never merged: **scan** (how far the visitor looked), **alarm**, **apparent clear**, **commitment**, **reveal** (the cut now), **adjudication** (when label and comparators open).
- `v.state = { cur, far, done, mark, alert, plan, cut, final }`. `alert`: id of the chosen alert, default the earliest of ordinary and v6 by decision time; the page lists all and says which was taken. `cut`: reading index, null before the lock. `final`: true only after the visitor presses the last reveal.
- Nothing from the target or neighbors at or after the cut appears in a chart, scrubber, readout, label, explanation, log, comparator, print or export. A comparator that decided later shows "not decided by then" until the final reveal.
- If the visitor had already seen target readings after the clearing (`far` past it), the record and page say `replay_mode: "retrospective"`. Otherwise `"in_order"`.
- After the visitor answers, the scan page shows this device only up to the apparent clearing until the retest is finished.
- Simple rules: **"Accept at the clearing"** acts at the clearing itself (C: 18:15 UTC). **W0** is v5's rule and also waits for 30 minutes of documented return (C: 18:30 UTC). They are two rows, in the app and in the study.
- An event is scored on decision time, start exclusive, end inclusive. Marks and alarms outside it are early, late, unlabelled or censored, never "You saw it". Lead time needs both inside the same event. Time to detect and time to name are separate.

## Record format `cloudprobe-v6-record-2`
`visitor: { marked_reading, furthest_reading_seen_first, alert, retest_locked, cut_reading, final_reveal }`, all reading indexes into the recording. `replay_mode`. `engines` also holds `comparator` versions (`v5/engine.js`, `v5/methods.js`, `lib/policy.js`). Format 1 records replay with the archived code in `archive/v6.0`. A digest finds accidental edits. It does not authenticate anyone.
`app/src/v6/share.js` exports `redacted(record)`: no file name, location, ratings, circuit names or settings. The exact export warns that it holds them.

## Series kind (item 4)
A series is `electrical` when all four of `v, i, v_ref, i_ref` are **declared columns** (arrays, even if every value is missing) and its step is the electrical step. Values never decide it. `detect()` result gains `evidence: { as_of, last_usable, age_s, span_s, missing_since }`, and `stage.abnormal_output` and `stage.circuit_located` are false when the last row cannot be judged (`stage.judged` false).

## Who edits what
| Role | Files |
|---|---|
| Recovery and pages | `app/src/v6/{plan,retest,scan,record,clocks,data,parts,index,chart6}.js`, `app/src/v6/lib/{recover,visibility}.js`, `app/css/v6.css`, `science/v6/{recover_engine.mjs,recover_run.py}`, `tests/v6_view.test.js`, `tests/v6_visibility.test.js` |
| Science | `science/v6/vis_*.py`, new `science/v6/map_*`, `app/src/v6/map.js`, `tests/v6/test_vis.py` |
| Integrity | `tools/v6_blind_runner.py`, `tools/v6_bench.py`, `science/v6/{eval_*,challenge_*}` except `eval_metrics.py`, `tests/v6/test_eval.py` |
| Files and replay | `app/src/v6/{upload,file,engines,share}.js`, `app/css/v6_file.css`, `tools/v6_replay.mjs`, `tests/v6_replay.test.js` |
| Lead | everything else: `common.py`, `detect_*`, `evidence.js`, `lib/detect.js`, `results.js`, `v6_export.mjs`, `v6_demo.mjs`, docs, graph, manifest, regeneration |

## Added while building, December 27, 2026

- **Cuts a page can reach.** The clearing, the end of a retest, the moment the watch decides, and one day after the last cut when nothing happened in between. Replay accepts those and no others.
- **Uploads read past the scan.** The scan is at most seven local days. Up to 14 more days are loaded after it, so that a clearing late in the scan still has its seven day watch. `c.follow = { ends, wanted }`: when `ends` is earlier than `wanted`, the file itself ended. When they are equal, the part that was loaded ended.
- **Old records.** Format 1 is replayed by the code in `archive/v6.0`. Its marks and its count of revealed retests must also be in bounds. The digest finds accidental edits. It is not a signature.
- **Saved results are valid JSON.** A missing number is `null`, never `NaN`.
- **Stop watch.** Five local days with 30 minutes of strong light read on each (`STOP_DAYS = 5`, `STOP_READS = 6`). Chosen before any result was looked at. No study case is a pure full stop, so this rule has only made-up tests behind it, not real evidence.
- **Waits.** W0 is 30 minutes of return plus three more normal readings, so it is later than "accept at the clearing". W7 reads up to two hours past day 7 to see its three normal readings, with no loss watch in those two hours.
- **`state.seen`.** The furthest reading shown in an earlier pass. A second look at the same recording is recorded as `retrospective`.
