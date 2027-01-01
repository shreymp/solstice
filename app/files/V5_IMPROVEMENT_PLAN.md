# CloudProbe v5 improvement plan

23 December 2026 · Codex · Design and retrospective audit only

**Can a person resolve more solar alerts without accepting more repeat stops or spending more time on review?** Keep CloudProbe's ability to choose a fair retest. Add a separate check for evidence that the inverter keeps shutting down. A machine can pass two fair tests and still be unreliable.

## What changes the design

I checked the saved California v4 test rows against the five-minute power grid. All 434 episodes from 22 inverters are now development evidence for v5. No new site was opened. The v4 results remain unchanged.

[The v4 scorer](../science/v4_analyze.py#L71) counts a qualifying stop from apparent clearing through seven days after the simulated close. The [app](../app/src/lib/decide.js) checks for losses between selected retests in its four-check path. A stop before the first pass can escape that check. The matching path also differs in how it handles intervening losses.

| Timing of qualifying stop confirmations | App | Tuned model-free matcher |
|---|---:|---:|
| Before simulated close only | 17 | 6 |
| Both before and after | 22 | 24 |
| After only | 63 | 29 |
| Neither, with adequate follow-up | 55 | 26 |
| Total simulated closes | 157 | 85 |

**The first improvement to test is a common stop check.** If any qualifying stop was confirmed from apparent clearing up to the proposed close, keep the case open. Apply this to both methods. In a retrospective filter, the app would withhold 39 recommendations and the matcher 30. The app would retain 55 quiet outcomes and 63 later repeats, versus 26 and 29 for the matcher. This still misses the objective. Withholding a recommendation does not prevent a physical stop. A live replay must also track overlapping alerts and the subsequent human workload.

Three findings set priorities.

- **Review alone has a hard limit.** To match 29 repeats while keeping more than 26 quiet outcomes, a filter on the app's 118 remaining recommendations must withhold at least 34 repeat cases while losing at most 28 quiet ones. Even a perfect 20% queue can select only 24. At 40% it would need to find at least 34 repeats in 47 reviews. This is an optimistic bound for a fixed list, assuming every selected case stays open. The percentages are design examples, not operator preferences.
- **Chronic units drive the result.** Two inverters account for 41 of 63 later repeats. The 30-day flag still marks 100 of 118 recommendations. A score can look effective simply by identifying a few machines. Require tests on other machines and report results with each high-volume unit removed.
- **Investigate shared events.** In 44 of 63 cases, another inverter also met the stop condition over the first repeat's same three intervals. Only 24 had another qualifying run start at the same instant. Overlap alone says little about cause. An overlap at the original alert barely separated later outcomes, 40/74 versus 23/44. Use this clue to investigate common events and redundant work. Avoid a blanket veto based on overlap.

## Build order

### 1. Reconstruct each decision on one timeline

**First two work sessions.** Build a separate v5 event ledger and a streaming replay. Preserve the frozen model, policy 3, v4 implementation, hashes and outputs. Use the app's selector and verdict directly, with the new check outside the frozen path. Give each recommendation its evidence cutoff, pass times, stop confirmations, coverage, reason and next action.

- Keep the [v4 definitions](../science/v4_episodes.py) initially. A stop needs three consecutive five-minute readings below 2% of rating while at least three peers have a median of at least 30%. Apparent clearing starts the watch. Only a documented return ends the physical episode. Record continuation and distinct recurrence separately.
- Timestamp evidence at the **end** of each interval. An event confirmed exactly at the decision is already known. Cancel a candidate on a confirmed stop before or at the decision. Require a documented return before recommending closure. A pending low run, insufficient history or unavailable monitoring gets an explicit reason to wait. Do not silently restart a failed case. Link a subsequent episode to the same open ticket until a human resolves it.
- Count a later stop in the next seven days only. Flag runs crossing the decision boundary separately. Also report harm from apparent clearing to day 14 on a common clock, so methods cannot win by waiting. Count each physical repeat once in the incident report and show episode-level results separately.
- Require the full seven-day span. Start with v4's 24 strong-light opportunities and 80% target coverage. Add peer availability over expected daylight, days with coverage and longest gap. A confirmed repeat counts even with gaps. Otherwise insufficient coverage means unknown. Report bounds treating all unknown closes as quiet and then as repeats. Missing prior history has its own category.

**Pass condition** — An exported trace and the app agree on time, windows, reasons and action. Tests cover a stop before the first pass, between passes, at the decision, just after it, at seven days, a missing peer group and a long outage. Changing any later target reading cannot alter chosen windows. Appending future readings cannot rewrite an earlier decision. Verify the model-free control runs with no model file. Reconcile every change from v4 by episode ID.

### 2. Test whether stronger exposure reveals intermittent stops

**Next two sessions.** Compare two passing snapshots with sustained production under the conditions that previously exposed the loss. For example, two cool mornings may give little evidence about an inverter that stopped after prolonged high output.

1. Freeze the median peer output during the original stop's first three readings. Starting at apparent clearing, accumulate minutes when peer output meets or exceeds that level, with the same peer-quality checks. Choose qualifying intervals without reading target power. Use the target only to judge the selected evidence and detect intervening stops. Missing intervals earn no credit.
2. Test a short list of added exposure requirements on California development folds, for example 0, 60 and 120 minutes across at least two local days. Keep the seven-day deadline. If exposure never occurs, show what remains untested. Compare with the same extra elapsed wait to isolate the value of choosing conditions.
3. Compare the matcher, four checks with a constant range and four checks with Model B. Give all three the same stop check, clocks, monitoring rules and opportunity to use exposure. Change one component at a time. Keep Maryland shadow and California string loss as separate regression checks. An improvement on one type cannot cancel a regression on another.

**Pass condition** — Extra exposure must improve the quiet-versus-repeat tradeoff over waiting and the strongest simple rule at comparable delay and workload. If a fixed range performs as well, keep it for this task. Report interval prediction quality separately.

### 3. Give the operator one useful queue

**Next two sessions.** Separate evidence of current production from history of recurrence. Show the retest result, previous distinct episodes per observed high-output hour, time since documented return, coverage and the reason to review. Include the relevant event-log time range. A person makes every closure decision.

- For a possible shared incident, group overlapping alerts on screen with unit-level traces and a way to split them. Compare overlap with a null that shifts whole days independently by unit within season, preserving time of day and missing readings. Inspect the existing California DC current and voltage alongside AC power for telemetry inconsistencies. Neither overlap nor these channels establish the cause. Keep all episodes in the primary score.
- Compare first-in-first-out, the 30-day flag, a count of distinct recent episodes and an exposure-adjusted rate. Give each the **same eligible cases and same number of review slots per shift**. Use only cases available at that time. Break ties by oldest pending case, then stable case ID. V4's 193 versus 157 closes did not equalize workload. Report queue size, deferred quiet cases, repeats flagged, delay and minutes actually spent when measured.
- Only if there are enough independent machines, clusters and both outcome classes, compare a small regularized model with the best simple ordering. Use one feature schema for both fitting and coefficient labels. In [v4](../science/v4_analyze.py#L187), the missing-history indicator is fourth in the matrix and last in the exported names. Test the saved score against a manual reconstruction. No unit IDs, site IDs or future outcomes. Drop the model if its advantage disappears on unseen units or within uncertainty.

**Pass condition** — More later repeats identified at the same review capacity, without hiding the number of quiet cases deferred. If review capacity is too small to meet the target, report that explicitly. Show rankings as priorities only.

### 4. Decide what earns an independent test

Use expanding time folds in California with a gap covering all decision and follow-up windows. Keep each outage cluster intact. Separately hold out whole inverters from fitting and tuning the new components. Report the number of independent units and clusters, per-unit results, leave-one-unit-out sensitivity and paired uncertainty by inverter and calendar block. Check stricter return, coverage and exposure definitions. Keep Georgia exploratory. Model B has already seen California.

| Decision | Evidence to require before advancing |
|---|---|
| Choose a candidate | Consistent improvement across development periods against the strongest simple method. Show quiet, repeat, unknown and open per 100 eligible episodes, delay and review burden. Publish losing settings in the local report. |
| Lock a test | Obtain actual operator capacity and an acceptable margin in extra repeat closes **per 100 eligible episodes**. Reconcile the denominator throughout the [site protocol](V4_SITE_PROTOCOL.md). Estimate sample size by simulating paired differences with clustering. Freeze settings, code, tie rules, missingness, analysis and sample size with a dated copy before accessing outcomes. |
| Claim success | On a genuinely new site, require a positive lower 95% bound on the gain in quiet closes and an upper 95% bound on extra repeats below the agreed margin, within the review budget. For a literal “no more repeats” claim use zero as the margin. If precision or coverage is inadequate, call the result inconclusive. |

An independent site, event logs, operator preferences and user feedback are still missing. Use the [existing site screening order](V4_SITE_PROTOCOL.md) only when authorized. No Georgia tuning, new blind claims, downloads or outreach are part of this plan.

### 5. Show the decision in under two minutes

Start with the Maryland cloud sequence. Ask for a decision, reveal the preselected retest, then scramble later target values to show that the window stays fixed. Follow with these two California cases selected for illustration from the [saved decisions](../results/v4/decisions_ca_2107.json). Times are Pacific local time in 2022.

| Case | What to reveal, in order | Lesson |
|---|---|---|
| Inverter 3 · `ca_2107:2:461220` | Apparent clearing March 21 at 13:15. A stop was confirmed at 14:00. Retests passed March 22 at 11:40 and March 23 at 11:55. | A person already had a reason to keep the ticket open 45 minutes after clearing. Show the earlier stop beside the passes. |
| Inverter 1 · `ca_2107:0:477995` | Apparent clearing May 18 at 18:25. Retests passed May 20 and 21 at 17:25. The next stop was confirmed May 24 at 10:50. | The common stop check would miss this one. Ask what evidence is still missing before revealing the later stop. |

Give a fresh viewer an unseen case using the [test checklist](V4_USER_TEST_CHECKLIST.md). Record whether they choose the right next action, distinguish a fair retest from a repair and find the evidence without coaching. Record time and mistakes. Revise the screen and repeat with another viewer. Students should independently reproduce one timeline and explain one comparison in their own words. Record only work actually done.

## Reproduce the planning audit

Run this read-only check from the project root in the existing Python environment. It keeps the saved v4 candidates and does not search for new settings. The pre and post windows below use five-minute array indices. A close index is the first interval after a decision. The two top units are selected descriptively after observing outcomes.

```python
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, "science")
from v4_episodes import peer_median, HORIZON_STEPS

base = Path("results/v4")
meta = json.loads((base / "episodes_ca_2107.json").read_text())["meta"]
grid = np.fromfile("data/work/v4/ca_2107_grid.f32", np.float32)
grid = grid.reshape(meta["n"], meta["units"]).astype(float)
rows = pd.read_csv(base / "episodes_labeled_ca.csv").query("block == 'test'")
assert (len(rows), rows.unit.nunique()) == (434, 22)
low = np.column_stack([(grid[:, u] < .02) & (peer_median(grid, u)[0] >= .30)
                       for u in range(meta["units"])])
three = low[2:] & low[1:-1] & low[:-2]
start = np.zeros_like(low)
start[2:] = three
start[3:] &= ~low[:-3]
for method in ["app", "free1_0.1"]:
    events = []
    for _, row in rows.dropna(subset=["close_" + method]).iterrows():
        u, c = int(row.unit), int(row["close_" + method])
        pre = start[int(row.clear):c, u].any()
        later = np.flatnonzero(start[c:c + HORIZON_STEPS, u])
        j = c + later[0] if later.size else None
        assert row["label_" + method] == ("repeat" if pre or later.size else "quiet")
        events.append(dict(unit=u, pre=pre, post=j is not None, flag=row.flag30,
                           original=three[int(row.alert)-2].sum() > 1,
                           overlap=j is not None and three[j-2].sum() > 1,
                           simultaneous=j is not None and start[j].sum() > 1))
    frame = pd.DataFrame(events)
    print(method, pd.crosstab(frame.pre, frame.post))
    remaining = frame[~frame.pre]
    print(remaining[["post", "flag", "overlap", "simultaneous"]].sum())
    print(remaining.groupby("unit").post.sum().nlargest(2))
    print(remaining.groupby("original").post.agg(["sum", "size"]))
```

This document and audit were prepared by Codex. No new method has been validated, and no student or operator action is attributed here.
