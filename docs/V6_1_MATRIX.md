# v6.1, item by item

The outside audit had 14 items. This is what was done for each, where, how it is checked, what moved, and what is still open. Results and limits are in `V6_1_REPORT.md`. The first build is in `archive/v6.0/`.

| # | Status | Main files | Tests | What moved | Still open |
|---|---|---|---|---|---|
| 1. False clears | Fixed. A fresh reviewer found one more, also fixed | `app/src/v6/lib/recover.js`, `plan.js`, `record.js`, `science/v6/recover_engine.mjs` | `tests/v6_1_recovery.test.js` | The audit's case no longer clears without evidence. 0 of 420 study decisions changed. One decision time moved by 40 minutes in a side version, because the map was rebuilt | No real pure full stop exists in our data, so the stop watch has made-up tests only |
| 2. Seeing the future | Fixed | `plan.js`, `retest.js`, `scan.js`, `clocks.js`, `record.js` | `tests/v6_1_recovery.test.js` | F stops at Jul 13, 8:15 AM before the lock. C's five-day answer shows only after the last reveal. Accepting at the clearing (C, 18:15 UTC) is apart from W0 (18:30) | |
| 3. Marks after the event | Fixed | `clocks.js`, `tools/v6_demo.mjs` | `tests/v6_1_recovery.test.js`, `tests/v6_demo.test.js` | The mark 248 s late now says it was late. Time to detect and time to name are apart: A takes 99 s and 279 s | |
| 4. History rewritten by one late reading | Fixed | `lib/detect.js`, `science/v6/detect_rules.py`, `detect_decide.py` | `tests/v6_1_detect.test.js`, `tests/v6/test_v61_detect.py` | 1,222 changed states are now 0. All 1,294,914 California alarm rows are the same. One trained-model alarm in Brazil shade is gone, because unread time no longer counts as quiet | No rule about how old evidence may be was added. Recording E still shows the false alarm that causes |
| 5. Labels that looked ahead | Fixed | `science/v6/vis_labels.py` | `tests/v6/test_v61_vis.py` | 40,106 to 38,234 and 37,359 to 35,067, on the same 57,878 rows. Recounted by the fresh reviewer's own code | |
| 6. Visibility map | Fixed | `science/v6/vis_table.py`, `app/src/v6/map.js` | `tests/v6/test_v61_vis.py`, `tests/v6_1_map.test.js` | "42% to 98%" became 73% over all readings, 80% to 98% by kind of light and output inside its limits, 0% outside | One farm, one kind of loss |
| 7. Trained forecast | Tested. No benefit shown | `science/v6/vis_model.py`, `map_decide.py`, `map_guard.py`, `map_comparisons.py` | `tests/v6/test_v61_vis.py` | 0 of 12 later decisions changed, and only 7 could have. Limit 26% of all, 41% of those 7 | More later alerts are needed. PVPRO was never run. `results/v6_1/visibility/comparisons.json` names each comparison that data cannot support |
| 8. Your own file | Fixed | `upload.js`, `file.js`, `share.js` | `tests/v6_1_upload.test.js`, `v6_1_file.test.js`, `v6_1_share.test.js` | Empty days are not offered. Stamps stay put. Up to 14 days after the scan are kept. Impossible readings are left blank, with a note | Changing a setting on a large file takes about a second. Stamps on the half minute move by up to 30 s, and the page says so |
| 9. Memory, replay, access | Fixed where it could be tested | `data.js`, `engines.js`, `tools/v6_replay.mjs` | `tests/v6_1_engines.test.js`, `tests/v6_replay.test.js` | Detector memory for recording F went from 62 to 3.5 MB. Forged and doubled fields are refused | No screen reader, Safari, Firefox, real phone or paper. A digest is not a signature |
| 10. Blind test | Ready and **sealed** | `tools/v6_blind_runner.py`, `science/v6/eval_gaps.py`, `eval_parity.py` | `tests/v6/test_v61_eval.py`, `tests/v6/test_eval.py` | Matches the app at 5,134 of 5,134 alarm times. Missing evidence is never zero. Counts with gaps: still 19 of 19 and 22 false alarms | Needs people: approval, a keeper of the data, an operator's margins, and documents for PVDAQ 1202 |
| 11. Benchmark | Rebuilt | `tools/v6_bench.py`, `science/v6/eval_lock.py`, `docs/V6_1_LEGACY_LINKS.md` | `tests/v6/test_v61_eval.py` | 59 files instead of 34, with the reviewer's own checks. Missing, extra and stale files are errors | |
| 12. Rival and trial claims | Fixed | `tools/v6_demo.mjs`, `tools/v6_export.mjs` | `tests/v6_demo.test.js`, `tests/v6_view.test.js` | The demo uses the fair, capped rival. 22 and 24 false alarms are named apart. 26 of 28 trials lasted under 15 minutes | No advantage and no proof of equality |
| 13. Recovery claims | Fixed, with one error of our own | `tools/v6_export.mjs`, `docs/V6_1_REPORT.md`, `README.md`, `docs/AUTHORSHIP.md` | `tests/v6_view.test.js` | The plain seven-day watch recognizes 17 of 23 returns, not 0 | One circuit in Maryland, inferred returns in California, no timed human work |
| 14. Entry | Guide written, rules read December 27 | `docs/V6_1_SUBMISSION.md` | Read by hand | Closing dates, tracks, credit and gaps are listed | **All of the people's work below** |

## Only people can do these

- Confirm that the team was registered by December 23. The entry is due Monday, December 28, 5:00 pm Eastern
- Confirm each member's eligibility and signed releases
- Ask the organizers whether this much AI-built work meets "100% original"
- Choose the track, and read every source that is cited
- Do the reproduction steps, change something, and keep dated notes
- Interview an operator. Do not invent one
- Write the PDF and make the video
- For the blind test: name an approver and a separate keeper of the data, and get dated margins from an operator

The full list is at the end of `V6_1_SUBMISSION.md`. Nothing has been submitted, published or signed.

## Resume

```
.venv/bin/python science/v6/eval_lock.py check
npm test
npm run test:v6
npm run bench:v6
.venv/bin/python science/v6/manifest.py
```

If a file under `app/src/v6/lib` changes, rerun `recover_run.py`, `eval_score.py recovery`, `node science/v6/challenge_recover.mjs`, `node science/v6/challenge_paths.mjs`, `map_comparisons.py` and `node tools/v6_export.mjs`, in that order. Then write a new lock with `eval_lock.py amend "reason"`.
