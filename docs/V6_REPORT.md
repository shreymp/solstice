# CloudProbe v6: report

> **Superseded on December 27, 2026 by v6.1.** An outside audit found errors in the code and wording below. Corrected numbers: [V6_1_REPORT.md](V6_1_REPORT.md). This page is kept as it was written, so the change can be seen. The full original build is in `archive/v6.0/`.

December 26, 2026. Development data only. The same team made the methods, the rules and the scores, and knew some outcomes beforehand. Nothing here is a blind test.

## Answer in one minute

**v6 did not beat the simple rules.** It works, it runs in the app, and it is honest about when a loss can hide. No trained model earned a place in the detector or the recovery watch.

| Question | Answer | Status |
|---|---|---|
| Does it **detect** a lost string? | Yes: 19 of 19 at one California farm, 22 false alarms in 17,093 healthy inverter-days. A properly built change detector does the same (19 of 19, 30 false alarms, 0.1 hours apart) | Demonstrated, no advantage |
| Can it **diagnose** the change? | At one small plant with 10-second current and voltage: 27 of 28 scripted faults named. Trained models tie it. From power alone: no | Exploratory, one plant |
| Can it say when a loss is **observable**? | Yes. The same missing string is flagged in 42% to 98% of readings, depending on light and output. Checks picked by the sun find a continuing shadow 90% of the time, random ones 18%. v5 already picked as well | Demonstrated at two sites, picking not new |
| Does it judge **recovery** better? | No. It held 348 of 348 continuing shadows, but a copy with no model did too, and v5 recognized more real returns (20 of 23 against 18) | Negative |

**What can be said in public:** a six-hour running median against neighbors found all 19 inferred string losses at one farm, with 22 false alarms where the ordinary 10% alarm had 1,462 (674 if it also ignores full stops). It was about two hours later than that alarm.

**What cannot be said:** that AI improved it, that it beats change detection, that it warns earlier, that it finds cracks or confirms repairs, or that it works at another site.

## 1. Detection

One missing string in six, dated from DC current, which no method reads. Thresholds come from other inverters before June 2021.

| Method | Found | Typical time | False alarms |
|---|---|---|---|
| **v6: median shortfall over 72 usable readings, 9.8% limit** | 19 of 19 | 10.7 h | 22 |
| Change detector as first planned | 19 of 19 | 35.2 h | 21 |
| **Change detector built fairly by the reviewer** | 19 of 19 | 10.6 h | 30 |
| Ordinary alarm: 10% for 15 minutes | 19 of 19 | 8.5 h | 1,462 |
| Trained: logistic | 19 of 19 | 11.7 h | 16 |
| Trained: boosted trees | 19 of 19 | 9.6 h | 36 |

Times count from midnight, so about six hours of each are night. The last two rows are at the strict setting. The exact settings in the app gave 24 false alarms and 19 of 19.

**How the win disappeared.** The locked comparison came out 1.02 days in v6's favor (0.98 to 1.07). Then a reviewer who had built none of it asked why the rival was so slow. We had let its running sum climb far past its own limit. Capped, it ties: +0.1 hours (−0.2 to +0.6). That test came after the scores, so it could only weaken the claim. It did. The one setting now frozen for the blind test ties as well: 20 false alarms, 19 of 19, 10.7 hours. A second problem points the same way: our locked text says "not matched" if the rate *reached* is more than 1.5 times off, and both methods came out about 8 times under the target.

**Alarms on other days.** v6 raised 1,404 alarms. 481 fell in labelled losses, 22 on healthy days, 901 on days outside both. On 795 of those 901 the DC current was also about one string low.

**When nothing can be compared.** The California farm often reads zero everywhere in daylight: 30 to 58 hours in each of the four recordings in the app. v6 is blind then. The app says so and does not guess why.

## 2. Diagnosis

UTFPR, Brazil: 28 scripted trials on one string, seven days, strong sun. A case study.

- Power 8% under the other string flagged 28 of 28 in about 95 seconds and named 27 correctly. With the limit taken from other days: the same, with 1 false alarm in 69 hours. The 8% in the app was set after seeing healthy readings, so its 0 false alarms are not held out.
- Logistic (28 named) and boosted trees (27) tie it. The plain rule ships.
- The ordinary alarm caught 2 of 28 because it needs 15 minutes and the trials last about 10. **That is a limit of the trials, not a win.**
- **Shade looks like a shorted module.** Without its gate, the naming rule gave an electrical name to 88% of shaded minutes at La Réunion. The gate is a written rule: 10-second readings of both strings, or no name.
- Four levels stay apart in the app: abnormal output, circuit located, mechanism suggested, damage confirmed. The last is always false.

**Physics that held up.** Added resistance costs 12.2% of voltage (11.9 to 12.5). A short removes 2.00 modules (1.98 to 2.02). A missing string costs the same share at every output, 16 to 17%. At equal total light, a shadow costs 22.5 points more in direct sun (19.1 to 26.3). **What did not:** that resistance loss grows with the square of current. The data cannot settle it.

## 3. Observability

- The v6 alarm is on in 79% of readings (76 to 81) while a string is known to be missing. It drops to 42 to 46% when inverters are at their ceiling.
- The boosted visibility model scored slightly better than a plain table, but changed no decision. The table is in the app. Cells with little data show no number.
- One planned look exposes the shadow in 90% of alerts (85 to 94). Random: 18%. Right after a big swing: 5%. Brightest light: 1%.
- **Picking windows to tell causes apart failed:** 10% against 13% for random ones.
- Thermal history (HeatTrace) added at most 0.002 AUC. It stays out of every decision.

## 4. Recovery

| Method | Maryland shadows held, of 348 | Wrongly closed | California returns recognized, of 23 |
|---|---|---|---|
| **v6 with no trained model (in the app)** | 348 | 0 | 18 |
| v6 with models | 348 | 0 | 18 |
| v5, with its own light model | 333 | 0 | **20** |
| v5 rule, brightness from neighbors | 336 | 0 | **20** |
| Best fixed band, brightness from neighbors | 342 | 0 | 18 |
| Seven-day watch for a 10% loss | 348 | 0 | 0 |
| Five-day watch | 344 | 4 | 18 |

**The 348 is nearly circular.** "Continuing" means the loss came back within seven days, and v6 watches for that for seven days. Without the watch, the app's version holds 318, fewer than v5. All 348 come from one building's shadow on one circuit over 92 weeks.

v5 had four claims that needed correcting. Its learned range does not beat fixed bands. Its "model-free" rivals used Model A's light. 5 of 30 California cases go down the full-stop path. Of 235 site-wide zeros, 102 were logger faults. v5's files are untouched; the corrections are in `V6_EVALUATION.md`.

## 5. A measured replay

`npm run demo:v6` prints this for six recordings and opens the page. App and evaluator raise the same alarms on all six, and on all 24 whole inverter records (5,134 of 5,134).

| Case | Decision | Strongest rival | Result | Limitation |
|---|---|---|---|---|
| **A**, `utfpr:series_resistance:11` | Minute 11:40, 99 seconds after the resistance went in. Named later: added resistance, then shade | Trained classifier, 11:30 | Found. No lead time to claim | One plant, one string, strong sun |
| **C**, `ca:inv13:2021-08-30` | Aug 30, 10:55 AM. **Guess at the alarm: unknown, then sensor or logger fault. Right only later: part of the array missing.** Ready for a person to review Sep 16 | Ordinary alarm, 8:35 AM. Change detector, Aug 31 | Found, 2 h 20 min after the ordinary alarm | Onset known to the day |
| **E**, inverter 9 | Jul 26, 2:00 PM | Neither rival fired | **False alarm**, partly from old readings | Healthy means DC current looked normal |

## 6. The independent challenge

A new agent, which had built nothing, rewrote the detector from its description, matched every saved alarm, then attacked. It is the same kind of AI as the builders, so it is not an outside witness. Full list: `V6_CHALLENGE.md`.

| Finding | What we did |
|---|---|
| One-day lead came from a weak rival | Headline, results page and documents changed. **The blind test now uses the fair rival** |
| A dead inverter read as "no alarm" | The scan now reports full stops. Test added |
| A site-wide zero looked like night in uploads | Uploads now carry sun height, and the scan says nothing could be compared. Test added |
| The app hid that a seven-day watch also caught 348 | Row added |
| "The times are locked" hid that live times depend on neighbors | Said on the retest page |
| Wrong or loose numbers (318, 3.9%, 77%, 336 against 333, 901) | Corrected |
| Alarms from old readings after data gaps | **Not changed.** Data from before June 2021 give no reason for a limit, and choosing one from the scored period would be tuning on the test. Shown in the app and in case E |

It could not break: the counts, use of later readings (random values and gaps after a cut changed no earlier alarm in Python or JavaScript), the no-model claim, the UTFPR counts, or app parity.

The lead also found and fixed: the menu ran 63 pixels off every page at widths near 1430, and two hidden files that stopped a clean rebuild.

## 7. What did not get done, and what unblocks it

| Item | Blocker | Tried or fallback | To resume |
|---|---|---|---|
| Test at an untouched site | Needs a person's approval, a named witness and an operator's margins | Runner ready and rehearsed on made-up data. PVDAQ 1202 is the candidate: 6 inverters, reading step and strings per inverter unknown. 1203 is out (2 inverters) | Fill in `site.json`, then `tools/v6_blind_runner.py freeze`, then `score` with a signed approval |
| Comparison with PVPRO | Not installed, new packages not allowed, 10-minute trials cannot fit its model | A weak stand-in found 2 of 28. Do not quote it | Approve the package and find a long current and voltage record |
| Series against shunt at TECNALIA | No dates for the interventions in the archive, two modules missing | UTFPR used for resistance. Shunt is unsupported | Ask the authors for dates |
| Operator interview, blinded reviewers, student work | Needs people | Blank forms: `V6_OPERATOR_INTERVIEW.md`, `V6_REVIEWER_STUDY.md`, `V6_STUDENT_EXERCISES.md` | People do them |
| Money saved, national impact | No operator numbers | `tools/v6_scenario.mjs` works out what a user types in. `V6_NATIONAL_SCALING.md` lists what is missing | Operator's own figures |

**Unsupported on purpose:** cracks, shunt loss, soiling, ageing, repair confirmation, naming a fault from power alone.

## 8. Next experiment worth the most

Ask one operator with 12 or more like inverters for 5-minute AC power, string current and **dated work orders**. Freeze first, score once, with the fair change detector as the rival. No public site we found has work orders, and they are the only thing that would replace labels we inferred ourselves. On current evidence, expect a tie on speed. The open question is whether the low false alarm rate holds elsewhere.

## 9. Reproduce

```
npm run demo:v6      six recordings, app against evaluator, then the page
npm run bench:v6     rebuilds the benchmark in a throwaway copy and compares it with the saved results
npm test ; npm run test:py ; npm run test:v6
.venv/bin/python science/v6/manifest.py      proves the older files did not change
```

The last rebuild matched all 34 files it can rebuild, in 33 minutes. Five dated records, such as the plan and the protocol lock, are carried over as they are. An earlier one found that `audit.json` was out of date and lacked two rows. It was refreshed and no existing number moved.

The rebuild does not cover the reviewer's own files in `results/v6/challenge/`, which the headline leans on. Their commands are in `V6_CHALLENGE.md`, and a test in `npm run test:v6` rescores the change detector that ties v6.

Split, seeds and rules: `V6_PROTOCOL.md`, hashed in `results/v6/eval/protocol_lock.json`. The first hash came before any v6 score. Four later entries are dated, one of them after the first scores. Predictions: `results/v6/detect/alarms_*.parquet`, `results/v6/recovery/decisions.json`. Models: `models/v6/`. Settings: `app/data/v6/detector.json`.
