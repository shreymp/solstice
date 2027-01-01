# CloudProbe | A stronger test of the SI

December 23, 2026 · Internal planning notes from Codex for the student team

**Question to answer next**  
Can CloudProbe help an operator resolve more alerts without accepting more repeat stops? The most promising new input is the inverter's history. A fair retest can expose a shadow, but an intermittent fault can pass two good retests.

## What Claude built and what holds up

- **Model A estimates direct sunlight.** At the Maryland carport, the historical one-day test missed 6 of 348 shadow alerts with the light model and 231 of 356 with brightness alone. The simple matching rule missed 3 of 348. These groups differ, the old policy version is unavailable, and the shadow comes from one building. Repeat with identical alerts before attributing the entire gap to Model A. The demo uses stored light estimates. Georgia did not test this model.
- **Model B estimates a range of normal output.** In [Georgia's saved scores](../results/external_ga_9069.txt), the interval penalty fell from 0.4855 to 0.4203 on all eligible readings (13.4%) versus matching on peer power and variability. On typical days it fell from 0.1829 to 0.1402 (23.3%). This score rewards narrow ranges and penalizes misses. It does not measure the accuracy of fault diagnosis. Typical-day point error tied at 1.91% of rated power. Keep the peer median as the center.
- **The retest policy uses four written checks.** It looks for conditions that would expose a missing share of power, a shadow, a loss that grows with output or a stop above a threshold. The learned range helps define what is detectable. The app leaves uploaded cases to a human even after two good days. No maintenance logs confirm repair.
- **Verified in this review.** All 68 JavaScript tests passed. The exported [carport record](example-case/REPORT.md) replayed as “Loss recurred.” All 11 files in the final Part 2c freeze entry matched their hashes. Across earlier entries, the current acquisition and La Réunion trial scripts differ from their last listed hashes. Preserve the ledger and document those changes separately. I checked saved results without retraining or rerunning the external test.

## What the totals hide

I paired the two methods on the same 597 Georgia weekly alerts that looked clear within seven days. Of 1,184 total alerts, the other 587 stayed open under both methods. These records come from one farm and include repeat alerts. “Quiet” means no qualifying stop was recorded in the seven days after that method's close. The two methods can start that clock at different times.

| Georgia benchmark | Quiet after close | Stopped again | Still open | Repeat share of closes |
|---|---:|---:|---:|---:|
| Close immediately | 353 | 244 | 0 | 40.9% |
| Match sun and power | 149 | 33 | 415 | 18.1% |
| CloudProbe | 202 | 40 | 355 | 16.5% |

**CloudProbe recorded 53 more quiet closes and 7 more repeat stops than matching.** It closed 101 alerts that matching left open. Of those, 83 stayed quiet and 18 stopped again. Matching alone closed 41, of which 31 stayed quiet and 10 stopped again. Both closed 141 and neither closed 314. The results do not establish that either method is safer.

### A new lead from the existing data

| Same inverter's prior weekly alert | Quiet | Stopped again | Repeat share among CloudProbe closes |
|---|---:|---:|---:|
| Within 30 days | 61 | 22 | 26.5% |
| None recorded within 30 days | 141 | 18 | 11.3% |

I chose 30 days after seeing the original study. The gap remained 11.4 to 17.4 percentage points when omitting each inverter in turn. That range is a sensitivity check, not a confidence interval. The pattern varied by year. Long outages can create repeated alerts, and records near the dataset start have limited history. A blanket veto would also withhold 61 quiet closes. Use this as a hypothesis only.

**How to reproduce the two tables.** In [the saved alert rows](../results/trips_ga_9069.parquet), sort all 1,184 rows by unit and start time. Mark each row if the immediately preceding start on the same unit was within 30 days. Do this before filtering. Select rows with a nonmissing immediate acceptance time. Cross-tabulate the two “again” fields for CloudProbe combined and simple matching. Their stored strings are “False” for quiet, “True” for repeat and “None” for open. For the history table retain the 242 CloudProbe closes, then group by the prior-alert flag.

## Work in priority order

### 1 · Make the test match the app

Keep [version 3 and Model B frozen](PROTOCOL.md). Give the new evaluation a separate version and output directory.

1. Replay the actual [app selector](../app/src/lib/policy.js) and [decision function](../app/src/lib/decide.js) on development cases. Freeze the evidence at apparent clearing, use only other circuits for subsequent window selection, and stop at the first decisive low retest. The [historical benchmark](../science/benchmark.py) starts watching after the alert, updates evidence and can restart after a low. Its brightness scale also uses the full record and includes the target. Compute new scales from past peer data only.
2. Make a genuinely model-free control. The current matching calculation uses only sun and power, but its evidence list is filtered through Model B's lower bound. Use the same independently defined stop alerts for all methods. For the fully simple path use fixed loss and duration thresholds throughout. Retain the old matching path as a separate reference.
3. Test identical time stamps, missing data, daylight-saving transitions and a low reading between two passes. Replace later target readings with blanks, zeros and normal values. Chosen windows must stay identical. Also append data after a decision and verify that the prior decision does not change.
4. Count a new stop only after a documented return to production. The existing “hidden once” field can count continuation of the original stop. Keep it out of recurrence labels. Treat gaps in follow-up as unknown. Report how many are excluded. Separate the app's human review recommendation from a simulated closure.

**Done when** one saved trace shows the same windows, reason and disposition in the app and evaluator, with automated checks across all built-in cases. Report any changed counts separately from the frozen study.

### 2 · Test whether learning improves the decision

Start with California stop records. Keep Maryland shade and California string cases as separate checks. Georgia has already informed this idea and cannot independently confirm it.

| Candidate | What it tests |
|---|---|
| Simple matching with fixed thresholds | What can a completely transparent method do? |
| Four checks with a fixed band, then a learned band | Does Model B change outcomes when all other conditions stay the same? |
| Current app plus a recent-alert flag | How far does one simple history rule get? |
| Current app plus a small regularized logistic model | Does combining several past signals improve on the flag? |

For the last two candidates, calculate the history at the same decision time. Use earlier distinct stop episodes, time since the previous restart, duration of the original stop and observable operating hours since restart. Exclude site and unit identifiers, future measurements and labels. Missing history is unknown. Limit the model to ranking cases for review until its probabilities have been validated.

Train on earlier periods, tune on later periods and leave a gap spanning the decision and follow-up windows. Keep a continuous outage in one split. Compare against the simple flag at the same review workload. If too few independent episodes remain, retain a descriptive history display and skip the fit.

**Decision to make** · Keep the learned addition only if it improves decisions beyond the flag. Avoid a general “fault probability” model. The available outcomes concern repeat stops, and several causes can produce the same signal.

### 3 · Run one independent test

- Ask an operator how alerts are closed today, what a repeat costs in staff time, and how many unresolved cases they can review. Record their actual answers. Use these to choose an acceptable error margin and workload before scoring.
- Check metadata for the [previously listed backup sites](PROTOCOL.md), PVDAQ 1202 and 1203, in that order. Eligibility is unverified. Require comparable orientations, at least three usable peers per target, reliable clocks, enough history and complete follow-up. Prefer another owner with event logs and work orders. Log rejected sites and reasons.
- Define the unit as an outage episode with an observed return. Lock the endpoint, thresholds, sample-size requirement, exclusions and analysis with a dated copy held by the team leader. Do this before seeing new outcomes.
- **Primary test** · Per 100 eligible returned episodes, count closures followed by seven quiet days. Require an improvement over the strongest simple control while the upper uncertainty bound on extra repeat stops per 100 stays below the pre-agreed margin. Freeze operating points on development data. If the margin or sample size cannot be justified, describe the tradeoff and call the comparison exploratory.
- Also report repeats per closure, unresolved cases, median delay, missing follow-up and results by site. Show the comparison at equal review volume. Resample paired episodes by inverter and check sensitivity to shared weather by calendar block. A small or uncertain difference is inconclusive.

### 4 · Demonstrate the result to a person

Use the real Maryland sequence. The circuit fell from 5.5 to 4.2 kW while its relative reading rose from 56% to 101%. Ask the viewer to decide before revealing the retest. Show what changes if the later readings are scrambled. Then show a Georgia miss and explain why two clear days cannot exclude a random restart. Give a new viewer one unseen case and ask them to choose the next action and explain what remains unknown. Record mistakes and revise one part of the demo.

For the novelty comparison, cover peer monitoring, low-light alarm suppression, fixed waiting periods and the tuned simple matcher. Show exactly which of them selects a retest before reading the target and checks several possible causes. Use the [prior-work notes](BACKGROUND.md) as leads. Avoid claims of being first, nationwide accuracy or savings.

## Priorities for the current entry

| When | Deliverable |
|---|---|
| Dec 23 | Team leader verifies registration by 5 p.m. ET. Review [authorship](AUTHORSHIP.md), document what students actually did and ask organizers about the extent of agent assistance. |
| Dec 24–25 | Students independently reproduce a case and the Georgia counts, check the baseline, and document one decision they investigated themselves. Prioritize the app comparison over a new model. |
| Dec 26–27 | Test the explanation with a fresh viewer. Complete a student-written proposal and a video under four minutes. Check citations, permission-free video access and file limits. Leave unfinished experiments under next steps. |
| Dec 28 | Team leader submits before 5 p.m. ET. Reserve the new-site study and recurrence model for the next phase unless independently validated. |

The [official timeline](https://orise.orau.gov/si-challenge/about/timeline.html) and [FAQ](https://orise.orau.gov/si-challenge/resources/faq.html) agree on these dates. The FAQ permits SI tools and expects student work. The [rules](https://orise.orau.gov/si-challenge/complete-the-challenge/rules.html) require original content and tool citations. Disclose Claude Code's implementation and this Codex review if used. The [Trailblazer rubric on page 25](https://orise.orau.gov/si-challenge/documents/guidebook.pdf#page=25) assigns 40 points to the SI solution and validation together. Novelty research is the first tie-breaker.
