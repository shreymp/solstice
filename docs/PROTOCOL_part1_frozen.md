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
