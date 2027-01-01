# CloudProbe v5 protocol

Written December 23, 2026, before any v5 variant was scored. Its hash and time are in `results/v5/protocol_lock.json`. The same agent wrote the protocol, the code and the hash. Nobody outside witnessed it, so it documents order and nothing more.

## What was already known when this was written

- Every California outcome used here. The 434 v4 "test" episodes were scored in v4 and examined again in `V5_IMPROVEMENT_PLAN.md`. **All California results for v5 are retrospective development evidence, not a blind test.**
- From the independent audit (`science/v5_audit.py`): with a common stop check, v4's app keeps 55 quiet and 63 repeat, the tuned matcher 26 and 29, the fixed range 74 and 95.
- From one exploratory run: a plain watch with no retest (wait K days, no stop seen, producing) gave about 80 quiet and 61 repeat at 3 days, and 73 and 33 at 5 days, on the same 434. So a plain watch is the control to beat.
- In 62% of the counted stop readings DC voltage is also exactly zero. A site revenue meter mostly confirms the lost power.
- Not known: any result with exposure, extra waits after a retest, history holds, queue orders, the incident null, or the ticket replay.

## Fixed definitions

The v4 rules are kept (`science/v4_episodes.py`): stop = 3 readings in a row under 2% of rating while the peer median is at least 30%; apparent clearing; documented return. Evidence is dated at the **end** of its interval. A decision at time T may use a stop confirmed exactly at T.

**Eligible episodes:** the v4 returned episodes, same IDs, same clusters. **Primary cohort:** the exact 434.

**Common rules, the same for every method** (the "stop check"):
1. A stop confirmed after apparent clearing and at or before the decision cancels the recommendation. The case is held for a person. It is not restarted.
2. A documented return must be complete.
3. No low run may be pending (last reading a stop reading).
4. At least 80% of the strong-light readings since clearing must be present.
5. The decision must come within 7 days of clearing. Otherwise the case stays open.
6. A scheduled retest that reads low before the decision holds the case, even after two passes.

**Outcomes:** *later repeat* = a stop confirmed after the decision and within 7 days. *Quiet* = none, with v4's follow-up rule met. *Unknown* = follow-up not adequate. Stops running across the decision are reported separately. Second clock: any stop after the decision and within 14 days of clearing, so waiting cannot win by shortening the exposure.

## Methods

| Family | Settings |
|---|---|
| Plain watch (no model, no retest) | decide after 0, 1, 2, 3, 4, 5 or 6 days, then the first three normal readings |
| Matching (no model) | v4's 12 settings |
| Four checks, fixed range (no model file) | ±0.05, 0.10, 0.15, 0.20 |
| Four checks, learned range | Model B, frozen |

Each retest method may add **one** of: nothing; an extra wait of 1, 2 or 3 days; or **sustained exposure**.

**Sustained exposure.** Reference level = median peer output in the original stop's first three readings. After clearing, each five-minute interval with peers at or above that level counts. It earns credit only if the target was read and made at least 80% of the peers. Need 60, 120, 300, 600 or 900 minutes on at least two local days. Intervals are chosen from peers only. Exposure can also be used alone, with no retest.

**History hold.** Hold for a person when the inverter had at least 1, 3 or 5 distinct earlier stop episodes with a documented return completed in the 30 days before clearing.

No setting is added after scoring.

## Choosing settings

For each family, on earlier episodes only: the most quiet closes per 100 among settings whose later repeats per 100 do not exceed the **budget**. Ties: fewer repeats, shorter median delay, name. Budget = later repeats per 100 of the v4 matcher (`free1_0.1`) with the stop check on the same earlier episodes. Also shown at half and double that budget. If nothing fits the budget, the setting with fewest repeats.

**Folds.** Expanding windows over v4's outage clusters with 14-day gaps: (A) choose on the first 35%, score to 55%; (B) choose on v4 train, score v4 tune; (C) choose on v4 train and tune, score the 434. Model B was trained on this farm until June 2021, so A and B are in-sample for the learned range. **Unseen inverters:** in C, settings are chosen on three quarters of inverters and scored on the other quarter, four times.

## Questions, in order

1. **Does the proposed v5 beat the plain watch?** v5 = the best setting among four checks (either range) with the stop check, exposure and optional history hold. Success needs a 95% interval for extra quiet closes above zero **and** for extra later repeats at or below zero, on the 434.
2. **Does choosing demanding conditions beat waiting?** Exposure against an extra wait with the nearest number of closes, and against exposure delays shuffled across cases (including "never reached").
3. **Does the learned range beat a fixed one?** Same everything else. If not, the fixed range is the one to use here.
4. **What does each part add?** Remove the stop check, exposure, history hold, learned range, second retest, one at a time. The between-retest loss check exists only in the four-check path of the frozen code; the matcher is also run with an equivalent model-free one.
5. **Does ordering help a reviewer?** Below.

Intervals: 2,000 resamples of inverters, paired. Also 90-day calendar blocks, leaving out each inverter, and leaving out inverters 6 and 7 singly and together.

## Review queue

Eligible: all recommendations of one base method, chosen as the plain watch at 1 day (largest pool) and the chosen v5. Session each Monday 08:00 local with 1, 2, 3 or 5 detailed reviews, only among recommendations since the last session. Orders: oldest first; 30-day flag; count of distinct episodes in 30 days; episodes per 100 observed high-output hours in 90 days; small logistic model. Ties: oldest, then ID. Report repeats flagged and quiet cases delayed.

**Model gate:** at least 100 known closes, 30 repeats and 12 inverters in training. L2 logistic, strength chosen by leave-inverter-group-out on training only. Features: log distinct episodes in 30 and 90 days, rate per 100 high-output hours, log days since documented return, no-history flag, log stop hours, share of normal readings since clearing, exposure minutes, other inverters stopped at the alert. No IDs. **Kept only if** it flags more repeats than the best simple order on unseen inverters with the 95% interval above zero.

## Incidents

Two stops are linked if they start within 15 minutes or overlap. Null: shift each inverter's whole days independently within 30 days and within the same third of daily site output, 300 times. Time of day and gaps are kept. Report excess overlap. Describe DC voltage and current. Compare with the revenue meter. **None of these names a cause.**

**Blind spot.** If most of the 8 nearest inverters stop too, their median falls and a stop is not counted. A second definition uses the sixth-brightest other inverter on site as reference. Whole analysis repeated with that definition for both the check and the label.

## Sensitivity (selected settings only, no re-tuning)

Stop level 5%; peer level 20% and 40%; run of 6; documented return at 90%; follow-up of at least 100 strong-light readings; history of 14, 60 and 90 days.

## Separate checks

Maryland shadow and California string-loss cases are run through v5 and reported on their own. They are few and are not averaged in. Georgia: run once at the settings chosen in C, exploratory only, nothing tuned.

## What would count as failure

If v5 does not pass question 1, the headline is that a plain watch is as good or better for stop alerts, and the app must say so.
