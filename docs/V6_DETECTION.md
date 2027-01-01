# CloudProbe v6 detection: Model C card

> **Superseded on December 27, 2026 by v6.1.** An outside audit found errors in the code and wording below. Corrected numbers: [V6_1_REPORT.md](V6_1_REPORT.md). This page is kept as it was written, so the change can be seen. The full original build is in `archive/v6.0/`.

Written 2026-12-26. Every number here comes from the **fit** period or from the UTFPR trials. All of it is development data. Agent 4 owns the official score on the later California period. No metric from that period was read to build or tune this.

## What ships

**Two simple rules, not a trained model.** The learned classifiers are saved and scored, but they did not earn a place in the app.

| | Neighbour mode | Electrical mode |
|---|---|---|
| Data | 5-minute power, neighbours' middle value and spread | 10-second voltage and current of two strings, plus measured sunlight |
| Rule | Middle shortfall over the last 72 usable readings (6 hours of usable light) reaches 9.8% | Power share, against its own past days, is 8% low over 3 minutes |
| Not judged | Neighbours under 10% or over 80% of rating, neighbours that disagree, missing data. A full stop is reported apart | Sunlight under 600 W/m², a missing channel, a dead comparison string |
| Fault name | Never an electrical name. "Part of the array missing" is a pattern | Suggested 3 minutes after the alarm |
| Files | `app/data/v6/detector.json`, `app/src/v6/lib/detect.js`, `science/v6/detect_decide.py` | same |

Four steps are reported apart: abnormal output, circuit located, mechanism suggested, damage confirmed. The last is always false. Hypothesis scores rank the evidence. They are not probabilities.

## Training data

- California: 23,599 healthy inverter-days and 31 string losses on 13 of 24 inverters, before June 2021. Labels come from DC current, which no detector reads. They are inferred, with no work orders.
- UTFPR: 32 documented trials at one plant and 130 healthy string-hours in strong light. Four open-circuit trials are on string 1, the other 28 on string 2.
- Fold k uses a model and a threshold from the other three folds. A missed first day costs up to 168 hours in "capped delay".

## California, fit period, unseen inverters

False alarms are counted on days the DC current calls healthy. Alarms latch for 24 hours. Delay runs from local midnight of the first labelled day, so about 7 of those hours are night.

| Method | Aim | False alarms per healthy day | Found in 7 days | Median delay | Mean capped delay |
|---|---|---|---|---|---|
| Conventional: 10% for 15 min | as is | 0.104 (2,446) | 30 of 31 | 9.5 h | 15.2 h |
| Daily energy, 10% | as is | 0.041 (965) | 30 of 31 | 24 h | 21.7 h |
| Conventional, told to ignore stops | as is | 0.078 (1,831) | 30 of 31 | 9.5 h | 15.3 h |
| Fixed threshold | 0.01 | cannot reach 0.01: full stops alone exceed it | | | |
| Fixed, told to ignore stops | 0.01 | 0.007 (158) | 11 of 31 | | 112 h |
| Capped CUSUM, stops ignored | 0.01 | 0.008 (180) | **31 of 31** | 34.8 h | 31.9 h |
| **Median rule** | 0.01 | 0.007 (165) | 30 of 31 | 10.8 h | 17.3 h |
| Logistic | 0.01 | 0.008 | 30 of 31 | 11.9 h | 17.1 h |
| Boosted trees | 0.01 | 0.009 (206) | 30 of 31 | 10.2 h | 16.9 h |
| Boosted trees + Model B | 0.01 | 0.008 | 30 of 31 | 10.2 h | 17.0 h |
| Fixed, told to ignore stops | 0.05 | 0.045 (1,071) | 30 of 31 | 9.5 h | 15.4 h |
| CUSUM | 0.05 | 0.022 (519) | 31 of 31 | 10.5 h | 12.4 h |
| **Median rule** | 0.05 | 0.040 (931) | 30 of 31 | 9.9 h | 16.5 h |
| Logistic | 0.05 | 0.023 (545) | 31 of 31 | 10.2 h | 14.8 h |
| Boosted trees | 0.05 | 0.034 (803) | 30 of 31 | 9.5 h | 16.0 h |
| **Median rule** | 0.005 | 0.005 (123) | 29 of 31 | 10.9 h | 27.9 h |
| Logistic | 0.005 | 0.002 (42) | 29 of 31 | 18.1 h | 43.2 h |
| Boosted trees | 0.005 | 0.005 (108) | 30 of 31 | 11.0 h | 17.7 h |
| **Median rule** | 0.002 | 0.003 (70) | 19 of 31 | 31.8 h | 76.6 h |
| Logistic | 0.002 | 0.001 (21) | 18 of 31 | 138.9 h | 98.8 h |
| Boosted trees | 0.002 | 0.004 (85) | 22 of 31 | 17.7 h | 62.0 h |

The frozen spec, refitted on all folds, gives 214 false alarms (0.009) and 30 of 31 on its own training data. **Use only its `fa0.01` setting.** The file also holds `fa0.05`, which came out as a 1.1% limit over 72 readings. The 0.05 row above used other windows, so that setting is untested.

**What this says**

- The rule does not find losses sooner than the conventional alarm. Both usually see a lost string on its first morning. **There is no early-detection claim here.**
- At its usual 10% setting the conventional alarm raised 2,446 false alarms against the rule's 165, with 30 of 31 found by both. **This is not a matched comparison.** Part of the gap is a definition: the rule reports full stops apart. Give the old alarm the same exemption and it still raises 1,831, about 11 times more.
- **The choice of the rule rests on the 0.01 setting, where it ties the learned models.** Boosted trees minus the rule, inverters resampled whole: same losses found, mean capped delay −0.5 h (−1.0 to +0.1).
- **The rule is not the best method at 0.05.** Logistic found 31 of 31 with fewer false alarms (difference −0.016 a day, −0.034 to −0.005). CUSUM also had fewer (−0.018, −0.040 to −0.0003). Boosted trees were 0.4 h quicker (0.2 to 0.7). A fixed threshold that ignores stops was 1.1 h quicker (0.0 to 3.5).
- At stricter settings boosted trees found one to three more losses than the rule. That gap was not tested.
- CUSUM is the strongest simple rival. At 0.01 it found all 31 but took about a day longer. **That day came from our setting:** its sum could climb to 20. Capped at its own limit it ties the rule (`docs/V6_CHALLENGE.md`).
- These intervals use mean capped delay. The protocol's primary measure is median delay, so do not reuse them for the official score.
- These figures lean optimistic. The stop exemption, the list of window lengths, the CUSUM cap and leaving out self-calibration were all chosen after seeing fit results for all 24 inverters.

**Parts that did not help**: judging an inverter against its own past share (same detection, +0.0 h), Model B's expected value (same detection), and the neighbour-spread guard (no better, kept only because it lets the tool abstain).

**The false alarms are not all false.** On 107 of the rule's 165 false-alarm days, the inverter's own AC power sat more than 7% under its neighbours for the day while DC current looked healthy. 76 of the 165 fall on four inverters (3, 12, 16, 18) in July to September 2018. We count them all as false, as the protocol says. They may be real losses the label cannot see.

## UTFPR trials (one plant, a case study)

| Method | Found | Median time | Named right | False alarms in 130 healthy strong-light hours |
|---|---|---|---|---|
| Conventional: 10% for 15 min | 2 of 32 | **censored** | | 0 |
| Voltage share only, 4% | 32 | 80 s | 32 | 41 |
| Current share only, 5% | 11 | 77 s | 10 | 20 |
| **Power share, 8%** | 32 | 84 s | 31 | 0 |
| Power share, threshold from the other days | 32 | 83 s | 31 | 5 |
| Logistic, leave one day out | 32 | 79 s | 32 | 10 |
| Boosted trees, leave one day out | 32 | 81 s | 31 | 7 |

- Nearly all trials last 10 minutes, so a 15-minute alarm could not fire. That is censoring, and no lead time can be claimed.
- **The 8% was set after we saw that healthy readings reach 6.2%.** The fair version, with the threshold taken from other days, gives 5 false alarms.
- No false alarm in 130 hours still allows up to about 0.023 an hour (95% bound).
- The classifiers use sunlight, and every trial sits at 830 to 990 W/m², so that input partly gives away the script. They do not ship.
- The rule also raised 37 alarms in periods the file marks as shadow. Those labels are unverified, so they are counted apart. A real plant would see about two a day.
- When string 1 was opened, string 2 was not blamed in any of the four trials.

## Where the fault name fails

- **Shade looks like a shorted module.** With the safety gate removed, the rule was run on 4,654 strong-light minutes of La Réunion shading trials. It gave an electrical name to 4,076 of them (88%). The two classifiers did so 98% of the time.
- So the name is allowed only for 10-second data with all four electrical channels. With the gate on, no electrical name was given in 23 La Réunion trials, 24 California inverters or 14 NIST circuits. **This is a written rule, not something the model learned.** Another plant's 10-second data would pass the gate, so shade is always listed beside a short.
- Resistance and a short differ here only in how much voltage is lost, at one light level. A larger resistor could look like a short.
- The "part of the array missing" pattern was checked 72 usable readings after the first alarm of each spell, on fit data. It was the top name in 19 of 22 California string losses and 3 of 25 healthy-day alarms. The known NIST shadow gave only one alarm, named unknown. The pattern limit was set on the same California losses, so this is not a validation.
- Not supported: shunt loss, soiling, ageing, bypass diodes, intermittent faults, cracked cells.

## Sunlight, a separate question

Does Model A find sudden light changes better than the largest power swing? **No.** The frozen 2018 result was reproduced exactly (220 against 243 real changes at three picks a day).

| Real changes found, Model A minus power swing | Picks made after the day | Alerts raised live, threshold from 2017 |
|---|---|---|
| 1 a day | −7 (−24 to +11) | +9 (−17 to +34) |
| 3 a day | −23 (−44 to −2) | −16 (−47 to +15) |
| 5 a day | −4 (−27 to +19) | |

The detector uses neither Model A nor Model B.

## Using it

- **A dead inverter raises no entry in `alarms`.** It appears in `stops` and as `state: "stopped"`. The screen must show those too.
- Neighbour mode counts readings, not minutes, and does not check `step`. Resample to 300 s first. The La Réunion gate check ran at 60 s, so its window was 72 minutes, not 6 hours.
- A short electrical clip needs `cal: {v, i}`, the past-days shares, as in `tests/fixtures_v6/detect.json`. Without it the detector assumes both are 1 until three past days exist.
- Pass `el` (sun height) if you have it. Without it, a farm-wide stop looks like night in California.
- Hypotheses, `state` and `stage` describe the last row given. To show an earlier moment, cut the series there.

## Known weaknesses

- One lost string of 14, as at NIST, is about 7%. The shipped 9.8% limit will not see it. It suits sites where one string is a tenth of the inverter or more.
- About 21% of daylight readings are not usable in the fit period, mostly near full power or when neighbours disagree.
- If most neighbours lose a string together, the healthy inverter looks high and the lossy one looks normal.
- Model B trained on all 24 inverters, and its calibration days are later California days. It was used unwidened, as a comparison only.
- 31 losses fall into 25 separate outages on 13 inverters. The intervals are wide.

## Rebuild

```
for k in 0 1 2 3; do .venv/bin/python science/v6/detect_features.py $(seq -s ' ' $k 4 23) & done; wait
.venv/bin/python science/v6/detect_rules.py
.venv/bin/python science/v6/detect_model.py
.venv/bin/python science/v6/detect_decide.py
.venv/bin/python science/v6/detect_light.py
.venv/bin/python -m unittest tests/v6/test_detect.py && node --test tests/v6_detect.test.js
```

Order matters: rules write the alarm files, then models and the frozen spec add to them. Alarm files are `results/v6/detect/alarms_ca_2107.parquet` and `alarms_utfpr.parquet` with columns `method, unit, t, score, fold, operating_point, threshold` (UTFPR adds `hypothesis`). `t` is seconds. Units start at zero. Method `shipped` is the frozen spec, fitted on every fold. Use `rule` for out-of-fold numbers. `detect_rules.py` rewrites the alarm files from scratch, so do not run it alone while someone is scoring them.
