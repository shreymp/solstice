# CloudProbe evaluation protocol

Part 1 was written before any Georgia (PVDAQ 9069) measurement was downloaded or opened. Its hash and time are in `docs/freeze_log.json`.
Part 2 freezes features, thresholds and model files after development on Maryland, California and La Réunion, and is hashed again before the single Georgia score.

## Part 1. Site roles, fixed from metadata alone

| Site | Role | Reason |
| --- | --- | --- |
| NIST Gaithersburg, Maryland (Ground, Canopy) | Development; measured-beam test of the sunlight model | One campus, so it counts once for geography |
| PVDAQ 2107 Arbuckle, California | Development | 24 same-type inverters, fixed 25 degree tilt, 5 minute AC power and DC current |
| **PVDAQ 9069 Social Circle, Georgia** | **Untouched external test of the expected-output model** | 40 inverters, fixed 20 degree tilt, 5 minutes |
| PVDAQ 1202 Cherry Hill, New Jersey, then 1203 Wilmington, Delaware | Declared backups, in this order | Used only if Georgia fails eligibility below. The failure would stay in the site register |
| PVDAQ 2105 Maui, Hawaii | Eligibility audit, refusal example | Mixed roof orientations |
| PVDAQ 9068 Kersey, Colorado | Eligibility audit | Two inverters, single-axis tracking. Too few peers for this model |
| La Réunion | Trains the sunlight model; labeled shading trials | Outside the U.S. Never counted as a U.S. site |

### Georgia rules
1. **What the eligibility check may show:** row counts, date range, cadence, missingness, unit limits, and the clock check (power-weighted center of day against computed solar noon). It may not show any ratio between inverters, any model error or any event.
2. **Eligible if:** at least 200 days with 20 or more inverters reporting at 5 minutes; clock agrees with solar noon within 30 minutes after applying the published offset.
3. **Capacity rule from metadata:** listed strings per inverter (272 or 68) contradict the 85 or so current channels every inverter has. The totals agree if each channel carries two strings: 3,408 x 2 x 19 = 129,504 against 129,390 listed modules. So capacity of inverter i = channels(i) x 2 x 19 x 0.299 kW. No capacity is learned from Georgia power in the first-use score.
4. **Peers:** up to 8 circuits nearest by number, target excluded, at least 3 reporting. The same rule applies at every site.
5. **Local calibration study:** the first 60 eligible Georgia days may set a per-inverter scale and interval width. Reported separately, scored only on later days.
6. **One score.** Whatever it says is published. Any later change to the model makes Georgia a development site, and the documents will say so.
7. If the learned model ties or loses to the peer median, that result is published and the simpler method is used for the point estimate.

### Splits
Whole local days, in date order inside each development site: 60% train, 15% tune, 10% calibrate, 15% final test, with a 7 day gap between blocks. All circuits on a day stay together. La Réunion intervention days are removed from all sunlight-model fitting and kept for the mechanism check.

### Promotion rule
The learned model replaces the simple peer median as the point estimate only if it lowers normalized absolute error by at least 5% at a site it was not trained on, in both leave-one-site-out directions. Its interval is used for decisions only if first-use coverage of the nominal 90% interval is between 80% and 97% there.

## Part 2. Frozen after development, before Georgia was downloaded

### What is frozen
- Model files, feature list, thresholds and scoring code: every file hashed in the ledger entry "Part 2".
- **Expected output (Model B):** point estimate = peer median. Development showed the learned point estimate does not beat it (Maryland 10% worse, California 4% better). Interval = the pooled learned 5-95% interval with its conformal width.
- **Sunlight composition (Model A):** used for decisions only where a beam-light record exists for local adaptation. Trained on La Reunion alone it was 14.5 points off in Maryland with 45-53% interval coverage. No sunlight-composition claim is made for California or Georgia; there the app shows a brightness index and calls it that.
- **Retest policy:** sun tolerance 5 degrees, 30 minute window, 5 of 6 intervals, 15 minutes of sustained loss as evidence, 7 day horizon.

### Known before scoring, written down so it cannot be explained away later
- Maryland's final-test block prompted one change (outage screen from 7% to 4.5%), so it is no longer untouched.
- Trained on Maryland alone, the learned interval was 16% worse than a constant band in California. Trained on California alone it was 41% better in Maryland.
- On California rows that include real outages, coverage of the 90% interval is 80%, because failed inverters are not expected to sit in a healthy range. "All eligible" coverage in Georgia should be read the same way.

### Georgia: the one score
- **Primary measure:** interval score (Winkler, 90%) of the learned interval against two simple methods, a constant band and matching on peer power and variability. Mean over days, 95% interval by resampling days.
- **Primary rows:** typical days, meaning circuit-days whose daily ratio to neighbours is 0.955 to 1.045. The share of rows this drops is reported beside the score, and the score on all eligible rows is reported with the same prominence.
- **Success:** the gain against BOTH simple methods has a 95% interval above zero on primary rows, and coverage there is 80% to 97%. Anything else is reported as a miss.
- **Point estimate:** expected to tie. No claim of better accuracy will be made unless it improves by 5%.
- **Local calibration** (Part 1 rule 5): scales beyond 10% are treated as outages and ignored.

### Retest policy: confirmation on Maryland Canopy 2015-2016
The policy was built on Canopy 2017-2018 and California. Years 2015-2016 were not scored during development. (An early plot of the opening case window used all four years, so the shadow itself was known to exist in them.)
- **Primary claim to test:** with ONE retest day, the combined policy closes fewer still-shadowed alerts than simple matching. Development: 2 of 317 against 34 of 317. Confirmed if the paired difference, resampled by week, has a 95% interval above zero.
- **Light model used:** La Reunion plus Maryland 2018, calibrated on 2017. It has not seen 2015-2016.
- **Also reported whatever they show:** two retest days (development tie, 1 against 1 of 317), the light model that never saw Maryland (development 62 of 317), brightness only.
- This is one circuit and one shadow. Alerts on neighbouring days are repeats of the same cause, so weeks are the resampling unit and it is never described as hundreds of independent faults.

### Third model (probability that a hidden defect is visible)
Label audit result: **not shipped.** California's string outages are inferred from DC current at one site (42 episodes, 18 inverters), with no maintenance log. La Reunion has 23 labeled trials on one inverter. Neither can support a validated probability for other sites. The app uses the transparent rule above and says that no validated defect probability is available.

## Part 2b. Amendment, written after an outside review and before either one-shot test was run
Where 2b differs from Part 2, 2b applies. Neither Georgia nor Canopy 2015-2016 had been scored when this was written.

1. **Georgia baselines.** Part 2 named only the constant band and matching. The strongest simple method in development was the proportional band (Maryland .1008) and ridge (.0979), so success now means beating **constant, proportional and matching**, each with a 95% interval above zero. Ridge is reported beside them. Matching now gets the same calibration step as the learned interval; before, it had none.
2. **Georgia clock.** If the fixed UTC-5 check shows a seasonal step near one hour, the file is wall-clock time: re-read it as America/New_York, drop ambiguous hours, and check once more. This changes only the sun-height filter, not any model input.
3. **Canopy claim replaced.** Simple matching at a 2 degree tolerance closes 1 of 317 with one day, so "beats matching" would only have beaten a badly tuned rule. The primary claim is now: **one planned retest day is no less safe than two matched days**, margin 5 percentage points, paired by alert, resampled by week. Development: 2 of 317 against 0 of 317. Matching is frozen at 2 degrees, its best development setting.
4. **Expected ties, stated in advance:** combined against best-tuned matching at one day (2 against 1), and at two days (1 against 0). No claim of beating matching will be made. The practical benefit over two-day rules is time: in California restored outages were recognized after a median of 33 h with one day and 57 h with two.
5. **Usable days** are shown beside every false-closure count, because Canopy has no restored cases and a rule that never closes would look perfect there.
6. **Shared weather:** the pooled Model B trained on Maryland Ground days in 2015-2016, a different array on the same campus. A run with the California-only Model B is added as a check. Canopy tilt shares were checked against sensor data from all years, 2015-2016 included.
7. A crash before any metric is displayed does not count as the one score. It is logged if it happens.
8. The local-calibration step made the California dry run worse (coverage 64%). It is kept only because Part 1 promised it, and is expected to fail.

## Part 2c. Retest policy version 3, and an external test for it
**What had been seen of Georgia when this was written:** only the permitted eligibility output (column names, row counts, missingness, clock check). No power ratio, model error or event. The files were on disk.

**Result already in:** the Canopy 2015-2016 confirmation of Part 2b was run once with policy version 2 and met its margin (6 of 348 against 0 of 348, difference 1.7 points, interval 0 to 4.2). Any later Canopy number with version 3 is a regression check, not a blind test.

**Georgia clock:** the check showed about 55 minutes from March to October and about -4 in winter. Rule 2b.2 applies: the file is read as America/New_York.

**Why version 3.** A search of California found inverters that stop completely in strong sun, run normally under cloud and stop again. Version 2 had no explanation for that and wrongly closed 350 of 941 such alerts. Two changes:
1. A fourth explanation, H4: the fault appears only above a power level. An interval can test it only at or above the 25th percentile of neighbour power at which the loss was seen.
2. A loss seen between two passing retests restarts the count.

Development result with two days, 941 stops on 24 inverters: false closes 256 (combined), 273 (matching at 2 degrees), 406 (expected output alone), 559 (immediate). These stops are intermittent and **every method closes many of them wrongly.** String outages: 0 of 41 false, 24 of 24 restored recognized. Shadow: 0 of 317.

**Georgia test of the policy (one run).** Same alert definition, two retest days, 40 inverters.
- Primary: the combined policy's false-close rate is lower than that of the expected-output model alone and of immediate acceptance.
- Expected tie: simple matching. A loss to matching will be reported as such.
- If fewer than 20 alerts exist, the result is called uninformative.
