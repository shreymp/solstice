# CloudProbe v6: hostile review

By Claude Opus 5.6 as a separate reviewer agent, which built none of v6. Same model family as the builders, so not an outside witness. Development data. **Every rival, age limit and watch length below was tried after the scores were known, so they can weaken a claim, not support one.**
Scripts: `science/v6/challenge_*.py` and `.mjs`. Outputs: `results/v6/challenge/*.json`. Run everything from the project root, in this order (`py` is `.venv/bin/python`, and every script is in `science/v6/`):
`py challenge_base.py`; `py challenge_rule.py`; `py challenge_rivals.py 0 … 23`; `py challenge_compare.py`; `py challenge_onset.py`; `py challenge_causal.py prepare`; `node --max-old-space-size=12000 challenge_app.mjs streams`; `py challenge_causal.py check`; `node challenge_recover.mjs`; `node challenge_paths.mjs`; `py challenge_utfpr.py`.

"The rule" is the version scored out of fold (22 false alarms). "Shipped" is the version in the app (9.8%, 72 readings, 24 false alarms).

## Findings

| # | Severity | Finding | Evidence | Smallest fix |
|---|---|---|---|---|
| 1 | **BLOCKER** for "Advantage" as a general claim | **The 1.02 days is real, but it measures one setting of the rival.** The rival's sum may climb to 20 with an allowance of 0.05. After a long loss it needs (20 − limit) / 0.05 good readings to come down, so it rings after repairs. Tuning answered with limits of 18.6 to 19.4, which need 162 to 169 usable readings. First labelled days have 85 to 137. **It could not flag any of the 19 on day one.** With the ceiling set at the limit, and the allowance and limit tuned out of fold on pre-June-2021 data to the same 0.01 aim, the change detector finds 19/19 at **30 false alarms in 10.6 h**. The rule minus it: **+0.1 h (−0.2 to +0.6)**, matched by the project's own 1.5 factor | `challenge_rivals.py 0..23`, `challenge_compare.py` → `rivals.json`; `challenge_onset.py` → `onset.json`. With the rival's own reading filter, all six matched settings (ceiling at limit, or restart after an alarm) give −0.3 to +0.4 h, e.g. restart: 22 false alarms, 10.6 h, +0.1 h (−0.3 to +0.7). At the 0.01 aim, restart gives 48 false alarms: not matched. **Other settings favour the rule**, see the second table | `V6_EVALUATION.md` line 9: "**Locked comparison won, no general advantage.** 1.02 days sooner than one change detector whose sum could climb to 20. Against one capped at its own limit, tried afterwards: +0.1 h (−0.2 to +0.6)." Add the same sentence at line 40, `V6_DETECTION.md` line 62, `V6_DEMO.md` line 18, and in `tools/v6_export.mjs` (`short`, `answer`, `say` in `detection`, and the headline), then re-export |
| 2 | **FIX** | **A dead inverter is reported as "v6 raised no alarm".** `V6_DETECTION.md` says the screen must show `stops` and the stopped state. No v6 page reads `stops`. The export carries `state`, at one moment, but no stop list | `node science/v6/challenge_paths.mjs` → `paths.json`. Sample CSV, healthy inverter set to 0 from 27 June: 0 v6 alarms, 6 stops, 667 "stopped" readings, page text "v6 raised no alarm.", only "Unknown" listed. The ordinary-alarm row does fire | In `clocks.js`, when `v.seen(to - 1).stops` has an entry in the scan, add to the v6 row and lead: "It saw a full stop at …, which it reports apart from alarms." Healthy recording B has one such reading in its scan, so the line would show there too. Decide on a minimum length first |
| 3 | **FIX** | **A site-wide zero is not shown either.** For an uploaded file with no sun height, a whole day at zero is state "dark", the same as night. `V6_DETECTION.md` states this. The scan page does not. The upload check does warn that every circuit read zero | Same script, every inverter zero on 27 June: "dark" rises from 958 to 1,109 readings, no alarm, no stop | `toRecording` in `upload.js` already has the sun position: return `el: blank(sun.map((x) => x.el))`. Tried in a throwaway copy: the zero day then reads "common_cause" (102 → 228 readings) and nothing else gains an alarm. Then print that state on the scan page |
| 4 | **FIX** | **"901 alarms … nobody knows if they were right" is too harsh, and the reason given is wrong.** 795 of the 901 fall on days with a DC ratio of 0.80 to 0.87, the one-string-low level. 52 are under 0.80, 44 at 0.87 to 0.96, 10 missing, none above 1.04 | `challenge_rule.py` → `rule.json` | `V6_EVALUATION.md` line 41 and `say` in `v6_export.mjs`: "901 fall on days outside the labelled losses. On 795 of them DC current was also about one string low." |
| 5 | **FIX** | **The app says the strongest simple rule that closed none by mistake caught 342 of 348. False.** The seven-day loss watch caught 348 and closed none (it also closes 0 of 23 real returns) | `results/v6/eval/scores.json`, `W7\|loss`; `V6_EVALUATION.md` line 97 | `v6_export.mjs`, `recovery`: "The best fixed band that closed none by mistake caught 342." |
| 6 | **FIX** | **Without its loss watch, the version that ships holds 318 of 348, not 331.** 331 belongs to the version with models. 318 is below v5 (333) and the ±0.005 band (341 or 342). So the shipped 348 rests on the watch, which is the label's own test: 284 of the 348 are held by the watch, 64 by a retest | `node science/v6/challenge_recover.mjs` → `recovery.json`, `b_watch_length.7`, `d_why_348_were_held` | `V6_EVALUATION.md` line 106 and `V6_OBSERVABILITY.md` line 90: add "318 for the no-models version that ships" |
| 7 | **FIX** | **"0 of 348 … exact upper limit of 1.1%" treats 348 shadows as independent.** They are 92 weeks of one shadow on one circuit | 1 − 0.025^(1/92) = 3.9% | `V6_EVALUATION.md` line 103: "3.9% if each of the 92 weeks counts once. One building, so no limit for others." |
| 8 | **FIX** | **The retest times are chosen with the neighbours' later readings, up to 7 days ahead.** Each window uses only data up to its own end, so nothing leaks from the target. But the list shown as "The times are locked" could not be printed in advance on a live site | `recovery.json`, `a_future_changed`: change the neighbours after a cut and only 16 of 1,260 lists of later windows stay the same | `retest.js` line 35, add: "In live use each time is known only when its half hour ends, because the rule waits for the neighbors to show enough light." Same words in `V6_DEMO.md`, "We choose the next checks before seeing them" |
| 9 | **FIX** | **Two numbers for one name.** v5 holds 333 in the docs and 336 in the app | `scores.json`: 333 with Model A's light, 336 with neighbour brightness | App row: "v5 learned range, neighbor brightness" |
| 10 | **FIX** | **"Earlier days teach the detector what is normal"** (`file.js` line 34) is false for a CSV. That mode learns nothing from earlier days | `detect.js`, `neighbour()`: a fixed limit, no `pastBias` | "Earlier days fill the detector's first readings and set the brightness scale." |
| 11 | NOTE | **Old readings.** Of the rule's 1,404 alarms, 167 / 58 / 33 / 19 / 17 used a window spanning over 1 / 2 / 3 / 5 / 7 days. False alarms (22): 5 / 5 / 4 / 2 / 2. Detections (19): 2 / 1 / 1 / 1 / 0. Already disclosed in the app | `challenge_rule.py` → `stale.json`. **Fit data only:** my rule (smallest age that loses no detection and adds under 0.1 h) picks **no limit**. With 0.2 h allowed it picks 3 days. **Score period at 3 days, post hoc:** false alarms 22 → 20, 19/19, 10.75 h. Shipped: 24 → 23 | None needed. If a limit is added, use 3 days and call it post hoc |
| 12 | NOTE | The label's midnight is not always the start. In 5 of 19 the loss began before the labelled day, and in 2 the rule was already over its limit at midnight. This does not explain the gap: counted from the DC or AC step, it is still 24.5 h | `onset.json` | Add one line to `V6_EVALUATION.md` section 1 |
| 13 | NOTE | "19 of 19 … 82% to 100%" counts 19 independent losses. With 14 inverters, or the protocol's own 14 calendar groups, the lower end is 77% | 0.025^(1/14) = 0.77 | "82% (77% if each inverter counts once)" |
| 14 | NOTE | The app's detection table shows 22 false alarms. The settings the app runs gave 24 (19/19, 10.75 h, 1,403 alarms). The eval doc says so, the app does not | `rule.json` | Add to the table note: "The exact settings in the app gave 24." |
| 15 | NOTE | Stale text. `V6_OBSERVABILITY.md` line 97 says `plan.js` passes Model B's band. It passes the fixed ±0.02 band. Line 86 gives 341 and 340 with Model A's light, where the eval doc gives 342 with neighbour brightness. `V6_PROTOCOL.md` line 48 says 3,490 unknown days, scored with 3,434 | `plan.js` line 9, `scores.json` | Correct the first two. Leave the locked protocol text and add a dated remark |

## Other rivals, tuned before June 2021

| Method, aim 0.01 | False alarms | Found | Median |
|---|---|---|---|
| The rule, as scored | 22 | 19/19 | 10.7 h |
| Project change detector | 21 | 19/19 | 35.25 h |
| Change detector, ceiling at its limit, own filter | 30 | 19/19 | 10.6 h |
| Same, the rule's filter | 13 | 19/19 | 11.3 h |
| Running median, 8 window lengths, project's tuning | 24 | 19/19 | 9.8 h |
| EWMA | 46 (not matched) | 19/19 | 10.4 h |
| EWMA, aim 0.005 | 21 | 18/19 | 12.4 h |

**Matched settings that favour the rule.** Rule minus rival, inverters resampled:

| Rival, with the rule's reading filter | Aim | False alarms | Gap |
|---|---|---|---|
| Ceiling at its limit | 0.005 | 24 | −24.7 h (−29.3 to +1.6) |
| Restart after an alarm | 0.003 | 17 | −5.7 h (−6.5 to +0.8) |
| Restart | 0.004 | 23 | −1.7 h (−2.5 to +1.1) |
| Restart | 0.006 | 17 | −1.7 h (−3.5 to −1.0) |

At aims of 0.006, 0.007, 0.008 and 0.012 the first rival is within 0.8 h of the rule either way, as is restart at 0.008. EWMA at 21 false alarms is 1.7 h slower and misses one. With the ceiling left at 20, every matched retune stays about 2 days behind. So the rule may be an hour or two quicker than some change detectors. The full day is not general, and at the aim the project itself used, with the rival's own filter, it is a tie.

## What I tried and could not break

- **The counts.** My own code from the raw file gives the same labels (42/42 register losses, 19 in the score period, 17,093 healthy days), and the same alarm times on whole streams: rule 4,905/4,905, shipped 5,134/5,134, change detector 5,410/5,410. 22, 24 and 21 false alarms and the delays all reproduce.
- **The 1.02 days as arithmetic.** 19 of 19 pairs favour the rule (0.32 to 3.01 days). Resampling by inverter gives −1.07 to −0.98, by outage −1.08 to −0.98, by calendar group −1.11 to −0.97. The 24-hour latch hides little: 33 healthy days have any over-limit reading, against 22 counted.
- **Causality.** I replaced everything after a cut, neighbours included, with random values and 30% gaps, then rebuilt the streams. Five California streams and three cuts of a 16-day UTFPR string, which uses the past-days scale: every earlier point and alarm was identical in Python and in JavaScript. Recovery, 420 alerts at three cuts: 1,061 of 1,061 decisions already made, all 1,260 logs and all 1,260 lists of windows already ended did not move (`causal.json`, `recovery.json`).
- **Watch length.** From 2 to 14 days, no continuing loss was wrongly closed at either site (0 of 348, 0 of 7). A shorter watch only leaves more undecided: 347 held at 6 days, 344 at 5. California stays at 18 of 23 from 3 days up.
- **"No models".** No model is passed to the decision path (the study script does read Model B's file, for other variants), and it reproduces 420 of 420 saved decisions. On an alert list also built without models it holds 359 of 359, closes none wrongly, and closes 18 of 23 in California. One Maryland alert labelled "not repeated" is closed.
- **Mixed cases.** All 420 take the retest path, as the docs say.
- **UTFPR.** From the raw file: 28/28 found, 27 named, 94.5 s, 1 false alarm with limits from other days, and the same with limits from earlier days only. Naming limits learned without the held-out day still give 27. Without the past-days scale: 28 and 27. Day blocks change at night and never inside a trial. In the one-second record every trial starts and ends on its label. The 10-second steps at an edge can mix two labels, and short-circuit trials 06 and 07 have 4 inner steps in all that hold some other label. False alarms are masked around labels, and the 28 and 27 do not move.
- **App parity.** `detect.js` matches the saved alarms on all 24 whole inverter streams (5,134/5,134) and both UTFPR strings (9/9, 61/61). Records A to F all rebuild with no differing field, and their alarms equal the evaluator's. The demo's 99 seconds, 2 h 20 min and 42% to 98% are right.

## Verdict

It may be claimed that a simple six-hour running median found all 19 inferred string losses at one California farm with 22 false alarms in 17,093 healthy inverter-days (24 for the exact settings in the app, which the browser reproduces alarm for alarm without using later readings), against 674 for the ordinary 10% alarm once it also ignores full stops, and about 2 hours later than that alarm. It may not be claimed that it beats change detection, that the shipped retest is better than a seven-day loss watch at catching continuing losses, or that any of this holds at another site.

## Not checked

The boosted and logistic models, Model D, the La Réunion and NIST transfer counts, the retest-selector percentages and the visual pages were read, not recomputed. The bootstrap treats 14 inverters at one farm as the population, so none of the intervals cover a second site.

## Added by the lead after the review

`py challenge_rival_setting.py`, after `challenge_rivals.py`, picks one setting of the capped change detector for the blind test. The reviewer's four fold settings could not be frozen as they are, and averaging the two numbers separately gives a pair nobody chose. Result in `results/v6/challenge/rival_setting.json`.
