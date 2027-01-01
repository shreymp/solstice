# Findings

Good and bad results together. Numbers come from `results/`. The rules for the one-shot tests were written first and hashed in `docs/freeze_log.json`.

## 1. The illusion is real, and not rare at one site

At NIST's carport array we screened 2,977,904 one-minute readings from 2015 to 2018. A circuit at least 15% low suddenly matched its neighbors because a cloud dimmed them 118 times, on 106 days. Its own power fell in 116 of them. Direct sun returned within an hour in 69.

| Carport circuit | Events | Sun back within an hour | Loss back | Partly back | Gone |
|---|---|---|---|---|---|
| **1** (afternoons, documented shadow) | 57 | 16 | **14** | 2 | 0 |
| 7 (mostly 6 to 9 AM) | 60 | 53 | 12 | 21 | 20 |
| 2 | 1 | 0 | | | |

**The clean evidence is circuit 1.** Every time the sun came back, so did at least part of the loss. We cannot explain circuit 7 as well. It may be another shadow, or an error in our tilt correction at low sun.

**The effect needs one-minute data to see.** Repeated on five-minute averages, with a cutoff of 10% low, the same array gave 44 events, 18 with the sun back, and the loss back in **none**. The ground array next door had 35 one-minute events, with the loss back in 1 of 20.

The opening case (March 9, 2018, circuit 1) was picked for its large loss and measured light. Corrected for panel tilt it goes 56%, 101%, 68%. Averaged to five minutes it matches for one reading only, too brief for any alert rule here to close it. **It is a building shadow, not a broken part.** NIST's documentation describes the building. A shadow costs power only in direct sun, so a cloud hides it.

California: 562 such events in 49,245 circuit-days. Light returned in 138: back in 75, gone in 52, between in 11.

Georgia: 1,710 events, 919 with light back, loss gone in 757. **Most of these look like cloud edges**, not faults: at a 30 MW farm a cloud reaches one inverter before the next, and ratios jump to 2 and 3 as well as 0.4. We dropped the search as a source of Georgia cases for that reason.

## 2. A learned range transfers to a new state

One frozen score on Georgia, 40 inverters, 2,654 days. Every condition we set beforehand was met.

| Interval score, lower is better | Typical days | CloudProbe better by | All days | CloudProbe better by |
|---|---|---|---|---|
| **CloudProbe range** | **.140** | | **.420** | |
| Matched past days | .183 | 23% [23, 24] | .485 | 13% [13, 14] |
| Ridge | .261 | 46% [45, 47] | .664 | 37% [36, 37] |
| Neighbors ± percentage | .265 | 47% [46, 48] | .693 | 39% [39, 40] |
| Neighbors ± fixed amount | .268 | 48% [47, 49] | .692 | 39% [39, 40] |

Coverage is 88% on typical days and 81% on all days, against a target of 80 to 97% on typical days. "Typical" leaves out 15% of readings, from days when an inverter sat far from its neighbors all day. **All days is the harder and more honest test.**

- The brackets resample days. Resampling inverters instead gives a wider bracket: 33 to 47% against the fixed amount on all days.
- It is uneven. Typical-day coverage runs from 58% to 96% across the 40 inverters.
- All-day coverage falls from 85% in 2016 to 65% in 2023. **That is inverters being off, not the range going stale.** Readings under 2% of rating grew from 0.1% to 26%. Without them, coverage is 85% in 2016 and 86% in 2023.

**The learned best guess is not better.** Error was 1.91% of rating, the same as the plain neighbor median. The gain is in knowing how unsure to be.

## 3. It refuses most false all-clears

Counts of alerts closed while the loss was still there or came back within 7 days. Two retest days. The last column is the other side: real recoveries closed.

| Method | Carport shadow, 2015-16, 348 alerts | California strings, 41 | California stops, 941 | **Georgia stops, 1,184 (597 came back)** | Georgia, correctly closed |
|---|---|---|---|---|---|
| Close when it clears | 348 | 7 | 559 | 244 (41% of 597) | 353 |
| Wait 24 hours | 348 | 2 | 501 | 208 | 364 |
| Wait for bright light | 340 | 2 | 534 | 230 | 349 |
| Learned range alone | 348 | 1 | 406 | 85 (14%) | 289 |
| Same sun, same power | 0 | 0 | 273 | 33 (5.5%) | 149 |
| **CloudProbe** | **3** | **0** | **256** | **40 (6.7%)** | **202** |

- **Read the Georgia column with care.** The 1,184 are weekly alerts, not separate stops: one long outage raises a new alert each week, and 495 of them follow a still-open alert on the same inverter. 587 of the 1,184 never looked cleared within a week, so no method could close them wrongly. Of the 597 that did, closing at once was wrong 41% of the time. Of the alerts CloudProbe chose to close, 40 of 242 (17%) came back. For the simple rule it was 33 of 182 (18%). For the learned range alone, 85 of 374 (23%). For closing at once, 244 of 597 (41%).
- **Being careful leaves work open.** CloudProbe left 355 of those 597 open, and 160 of the 355 were in fact fine for the next week.
- **What these tests are made of.** Georgia is inverters that stop and restart. Maryland is one building's shadow on one circuit. **Few of the Maryland alerts are the cloud story:** of the 348 closed at once, 86 cleared the same day because the neighbors dimmed. The other 262 cleared on a later day, 252 of them before 9 AM, when the shadow had simply moved. The tests show the rule waits for a fair moment. They are not 348 clouds.
- **The Maryland label favors the simple rule.** It asks whether the loss is seen again with the sun within 3° of the same place, which is nearly what the simple rule checks.
- **Georgia, one frozen run.** Percentage points in this item are of all 1,184 alerts, as the protocol fixed. Our condition was fewer false closes than closing at once and than the learned range alone. Both met: 17.2 points fewer [11.1, 25.3] and 3.8 points fewer [2.3, 5.5], resampled by inverter.
- **Maryland 2015-16, one frozen run.** One planned retest day let 6 of 348 through, against 0 of 348 for two matched days. Difference 1.7 points [0, 4.2], inside the 5-point limit. This is one circuit and one shadow seen on many days, not 348 faults.
- **One retest day is not enough for stops.** In Georgia, one day gave 109 wrong and 306 right for CloudProbe, 83 and 240 for the simple rule. Two days gave 40 and 202, 33 and 149.
- **Never closing would also score zero.** So we count recoveries too. At Georgia CloudProbe correctly closed 202 alerts, after a median of 74 hours. In California it recognized 24 of 24 restored strings, and so did closing at once.

### What the SI adds to the decision

**The sunlight model adds a lot.** We ran the same rule on the Maryland shadow with three sources of light, one retest day each.

| Light source | Wrong closes |
|---|---|
| Brightness only | 231 of 356 (65%) |
| A real beam instrument | 11 of 356 (3%) |
| **Our sunlight model** | **6 of 348 (2%)** |

So on this array the model did the job of an instrument most sites do not have. This model was trained on later Maryland years, and the run used version 2 of the rule. The app shows a sister model trained on 2015 and 2016. The simple rule, with no model at all, was wrong on 3 of 348 (1%). A version that had never seen Maryland missed 52 of 348 (15%).

**The learned range adds little here.** We swapped it for simple fixed ranges inside the same rule, on development sites only, after all scoring (`science/fixed_range.py`).

| Range inside the rule | California stops: wrong, right, open | Wrong share of closes | Shadow 2017-18, one day | Strings missed, restored strings recognized |
|---|---|---|---|---|
| Learned | 256, 145, 540 | 64% | 2 of 317 | 0 of 41, 24 of 24 |
| Fixed amount | 279, 176, 486 | 61% | 5 of 319 | 0 of 41, 23 of 24 |
| Fixed percentage | 282, 178, 481 | 61% | 5 of 319 | 0 of 41, 23 of 24 |

The learned range is the better description of normal output (section 2). The four checks, not the learned range, do most of the work in the decision.

## 4. A simple rule is nearly as good

Waiting for the same sun position and same neighbor power, with no learning at all, was as safe as CloudProbe everywhere we looked. In Georgia it was wrong 33 times against 40 (difference 0.6 points [-0.4, 1.6], could be chance).

Where CloudProbe looks better: it recognized 202 real recoveries in Georgia against 149, 4.5 points more [2.5, 7.3]. **We noticed this after scoring.** It is a lead for a new test, not a result.

## 5. What fails

- **Stops that come and go.** Of the California stops CloudProbe closed, 64% (256 of 401) came back within a week. Two good half hours cannot rule out something random. The app shows a Georgia miss of this kind.
- **No light split, weaker shadow test.** In Maryland, brightness alone let 231 of 356 shadow alerts through after one retest day, against 6 of 348 with the light model. California, Georgia and uploads have only brightness.
- **A light model from elsewhere.** One that had never seen Maryland let 52 of 348 through. A new site needs its own light record.
- **HeatTrace.** With light and temperature matched, warming panels looked 1.1% worse [-1.4, -0.8]. Also matching sun angle and half of day flipped it to +1.0% [0.8, 1.3], and matching the light trend left +0.6% [0.1, 0.9]. Warming history cut held-out error by 1.7% beyond temperature, and by 1.1% once light history was known. We do not use it for decisions.
- **Model A as a transition finder.** No better than the largest power swing.
- **Local calibration in Georgia.** No gain.

## 6. Mechanism check at La Réunion

People shaded panels on a timetable. Partly covered modules (trial type 4) stayed visible in 98% of direct-beam intervals and were hidden in 7% of cloudy ones. We left out the March 25, 2022 trial: its loss vanished in one step at 12:45 with no change in light, which suggests the object stopped shading. Full-string trials stayed visible under cloud. That 7% is about 12 of 168 cloudy intervals. So clouds occasionally hide partial shade, and never hid a full string here.

## 7. Changes made after seeing results

- **The Maryland test block is not untouched.** While checking 2018 we found four circuits had each lost a string, enough to bias the neighbor median. We tightened the healthy-day screen from 7% to 4.5%. Before: Maryland .0831 (coverage 87%), California .0924 (89%). After: .0683 (92%), .0908 (88%). Part of the gain is harder days leaving the score.
- **Two rule versions in one table.** The Maryland column was scored with version 2 of the rule, the others with version 3. The version 2 code was not kept, so that exact run cannot be repeated. A reviewer's rerun with version 3 gave 0 of 348 for two days and 6 of 348 for one.
- **Retest rule versions.** Version 2 had no idea of a fault that stops only in strong sun and closed 350 of 941 California stops wrongly (recorded in the protocol; that run's file was not kept). Version 3 added that, before any Georgia value was seen.
- **A claim we withdrew before testing.** An early plan was to beat simple matching. A better-tuned matching rule tied us in development, so the claim became "no more than 5 points worse."

### How much the main setting matters

The rule needs the sun within 5° of where the loss was seen. We tried 2° to 7° on development data (317 shadow alerts, 41 string outages), before any final test. These runs used version 2 of the rule. Version 3 at 5° misses 2 in one day and 0 in two.

| Sun within | CloudProbe, one day, shadow missed | Same-sun rule, one day | CloudProbe, two days | Same-sun rule, two days |
|---|---|---|---|---|
| 2° | 2 | 1 | 1 | 0 |
| 3° | 2 | 9 | 1 | 0 |
| 5° | 2 | 34 | 1 | 1 |
| 7° | 8 | 80 | 1 | 10 |

No setting produced a false close among the string outages. CloudProbe is less sensitive to this choice. At its best setting (2°, used in every comparison above) the simple rule is just as good.

## 8. Limits

- Every fault label is inferred from readings, except NIST's documented shadow and the La Réunion trials. There are no service records.
- Three U.S. sites, two owners of data, one held-out farm. Georgia's 40 inverters share weather and equipment.
- "False close" means the same kind of loss was seen again within 7 days. A new, unrelated stop would count against us.
- **The app and the test differ slightly.** In the test, the rule kept learning from losses seen after the alert cleared, and kept going after a low retest. The app fixes what it knows when the alert clears, and stops at the first low retest. So the app's choice is fully blind, and the scores above belong to the closely related test version.
- The brightness index in the California and Georgia tests came from every inverter's median, including the one being judged. The app now leaves that one out.
- The freeze log has no outside witness.
- Waits come from recordings. Nobody has run this live.
- We have no evidence about money or energy saved.
