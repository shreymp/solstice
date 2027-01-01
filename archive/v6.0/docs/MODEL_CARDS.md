# Model cards

Both models were fitted from the raw measurements in this repository. No pretrained weights. Trainer: scikit-learn 1.7.2 histogram gradient boosting, quantile loss, seed 20261222.

## Model B: expected output

| | |
|---|---|
| Files | `models/model_b_pooled.joblib`, same trees in `app/data/model_b.json` |
| Question | Given its neighbors right now, what range of output is normal for this circuit? |
| Output | 5th, 50th and 95th percentile of output minus the neighbor median, as a fraction of rated power. Widened by a calibration factor learned on held-back days |
| Inputs | 9 numbers from the neighbors only: median, spread between quartiles, lowest, highest, change over 5, 10 and 15 minutes, and variability over 30 minutes |
| Never sees | The circuit being judged, later readings, the site's name, weather, faults |
| Training | 1.2 million five-minute readings, half Maryland ground and half California, equal weight per day. Days when a circuit sat more than 4.5% from its neighbors all day were left out |
| Used for | The healthy range in every retest. The center of that range is the **plain neighbor median**, because the learned center did not beat it |
| In the app | Runs live in the browser. Checked against Python in `tests/parity.test.js` |
| Do not use for | Circuits that face different ways without a correction, fewer than 3 neighbors, cadence other than 5 minutes, naming a fault |

Interval score ×100, lower is better. Typical days.

| Method | Maryland (later dates) | California (later dates) | **Georgia (never seen)** | Plain average of sites |
|---|---|---|---|---|
| **CloudProbe range** | 6.8 | 9.1 | **14.0** | **10.0** |
| Matched past days | 11.6 | 9.5 | 18.3 | 13.1 |
| Neighbors ± percentage | 10.1 | 10.2 | 26.5 | 15.6 |
| Ridge regression | 9.8 | 11.2 | 26.1 | 15.7 |
| Neighbors ± fixed amount | 12.8 | 9.9 | 26.8 | 16.5 |

Georgia is the weakest site. Coverage of the nominal 90% range: Maryland 92%, California 88%, Georgia 88%. With outage days included: 79%, 78%, 81%. The full table for all days is in [FINDINGS.md](FINDINGS.md).

What each input group is worth (score with it removed, Maryland / California): all inputs 6.8 / 9.1, no neighbor spread 11.9 / 10.5, no recent change 6.7 / 10.1, level only 12.6 / 9.9.

One site is not enough. Trained on Maryland alone it scored 11.6 in California, worse than a fixed band (9.9). Trained on California alone it scored 7.6 in Maryland, better than a fixed band (12.9).

A 60-day local calibration in Georgia did not help (coverage 83%, no better score).

## Model A: sunlight composition

| | |
|---|---|
| Files | `models/model_a_us_coarse.joblib` (used), `model_a_us_late.joblib` (confirmation test only), others kept for the comparisons below |
| Question | What share of the light on the panels is coming straight from the sun? |
| Inputs | One healthy circuit's power against a clear sky, its changes over 5 to 60 minutes, sun height and angle. Scale comes from the previous 60 days only |
| Answer key | A separate light instrument: tilted total and diffuse sensors at La Réunion, a sun-tracking beam sensor at NIST |
| Training | La Réunion plus Maryland 2015-16. Calibrated on 2017 |
| Used for | The "blocked beam" row at the Maryland carport. **Stored prediction** in the app, not run live. The cautious lower estimate is used |
| Do not use for | California, Georgia or uploaded files. No light split exists there to check it. The app uses a brightness index and says so |

Average error in percentage points of beam share:

| Test | Model A | Lookup table | Notes |
|---|---|---|---|
| La Réunion, later dates, 1-minute | **5.5** | 9.2 | ridge 12.8, variability rule 24.6 |
| La Réunion, 5-minute | **6.6** | | |
| Maryland, before any U.S. training | **13.7** | 16.3 | 90% range held only about half the readings |
| Maryland ground 2018, after U.S. training | **10.0** | 12.4 | range held 90%, average width 39 points |
| Maryland carport 2018 | **11.3** | 14.0 | range held 76% |

Trained on Maryland alone it scores 9.7, so the La Réunion data did not help in Maryland. Error with inputs removed: no recent change 11.3, no sun position 10.8, no power level 21.7.

It is **not** better than watching the largest power swing at finding sudden light changes. At three picks a day over 354 days it found 220 real ones against 243. At 300 picks a year it found 146 against 128, a gap that chance could explain.

**What it is worth in the decision.** With the sister model trained on 2017-18 and rule version 2, one retest day let 6 of 348 shadow alerts from 2015-16 through. With brightness instead, 231 of 356. With the real beam instrument, 11 of 356. The simple rule with no model, 3 of 348.

## The retest rule (not learned)

Version 3 in `science/policy.py`, mirrored in `app/src/lib/policy.js`. A half hour qualifies only if a continuing loss would fall outside the healthy range under all four explanations: a fixed share missing, a blocked beam (sun within 5° of where the loss was seen), a loss that grows with output, and a stop above a power level. Two qualifying days are needed.

## Third model: not built

A model for "is this hidden fault visible now?" needs confirmed fault labels at more than one site. We found 42 inferred string outages at one farm and 23 timed trials on one inverter. That is not enough to validate a probability, so none is shown.

## What the app uses, screen by screen

| Shown | Kind |
|---|---|
| Healthy range, retest choice, outcome | Model inference, live |
| Direct share of light, Maryland carport | Stored prediction |
| Brightness, California, Georgia, uploads | Simple rule |
| "Same sun, same power" | Simple rule |
| Fault name, repair status, defect probability | Unsupported, never shown |
