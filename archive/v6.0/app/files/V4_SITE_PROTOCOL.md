# CloudProbe v4: independent-site protocol (prepared, NOT run)

Status: a template. Nothing in this file has been executed. No operator has answered, no site has been downloaded, and no outcome has been seen.
The team leader must hold a dated copy of the final version (with the SHA-256 recorded in `docs/v4_manifest.json`) before any new outcome is opened.

## 0. What this protocol tests
Whether the v4 decision path, at settings frozen on California development data, resolves more alerts quietly than the strongest simple control
**without** accepting more repeat stops, at a site that was never used for development. Georgia cannot do this: it informed the history idea.

## 1. Operator interview (record the actual answers, in their words; do not fill in guesses)
| Question | Answer (blank until asked) |
|---|---|
| How do you close an alert today? Who decides? | |
| What does one repeat stop cost in staff time (hours, truck roll)? | |
| How many unresolved cases can one person review per week? | |
| What extra repeat stops per 100 closures would you accept to close more alerts? (this fixes the margin) | |
| Do you keep event logs and work orders that can confirm a stop and a repair? | |
| Who owns the site? Is it the same owner as California, Georgia or Maryland? | |
The review volume answers set the workload for the equal-workload comparison. The margin answer sets the non-inferiority margin. If the operator
cannot answer, the comparison is declared exploratory before scoring.

## 2. Site eligibility (check metadata only, in this order)
PVDAQ **1202** (Cherry Hill, NJ), then **1203** (Wilmington, DE). Eligibility is **unverified**: the metadata check needs a download that was not
permitted in the session that wrote this file. Requirements: at least 3 usable peers per target; comparable orientation; reliable clock
(power-weighted centre of day within 30 minutes of solar noon); at least one year of history before the test period; follow-up data for 7 days after
every decision. Prefer a different owner with event logs and work orders.
Log every rejected site and the reason here, even if rejected for a trivial reason:

| Site | Date checked | Checked by | Result | Reason |
|---|---|---|---|---|
| 1202 | | | | |
| 1203 | | | | |

## 3. Unit, endpoint and frozen settings
- **Unit:** one stop episode with an observed apparent clearing, using the definitions in `science/v4_episodes.py` (stop run, apparent clearing, documented return).
- **Endpoint:** per 100 eligible episodes, closures followed by 7 quiet days (`quiet_per_100`); safety: stopped-again closures per 100 (`repeat_per_100`).
- **Settings:** exactly the `operating_points` in `results/v4/operating_points.json` (written before the California test block was scored). Do not re-tune.
- **Primary test:** quiet closures per 100 higher than the strongest simple control, and the upper 95% bound of (method − control) repeat stops per 100 below the operator's margin.
- **Sample size:** to be computed from the operator's margin and the California paired variability *before* opening outcomes. If the available number of independent
  inverters cannot reach it, say so and call the comparison exploratory.
- **Exclusions (fixed now):** episodes without 7 days of follow-up with at least 24 strong-light intervals read in 80% (counted as unknown, reported); episodes where
  the site's own log shows planned maintenance.
- **Also report:** repeats per closure, unresolved cases, median delay, missing follow-up, per-site results, comparison at equal review volume, inverter-level resampling,
  calendar-block sensitivity. A small or uncertain difference is inconclusive.

## 4. Lock
1. Finish this file with the operator's answers and the site decision.
2. Compute `shasum -a 256 docs/V4_SITE_PROTOCOL.md`; the team leader stores a dated copy outside this folder.
3. Only then download the site and run `science/v4_prepare.py`, `tools/v4_benchmark.mjs`, `science/v4_analyze.py` (a site stage must be added; do not reuse the California test stage).
