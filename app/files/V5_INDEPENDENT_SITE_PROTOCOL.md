# CloudProbe v5: plan for an independent site

**Not run.** No site has been chosen, downloaded or looked at. Fill in the blanks with real answers only.

## The claim to test

At a new site, v5's split rule (five-day watch for stops, two fair retests with the learned range for partial losses) closes more alerts quietly than version 4 with the stop check, with no more repeats per 100 alerts than the operator will accept.

A second question matters as much: **does the five-day watch beat matching at that site?** It did in California and not clearly in Georgia.

## 1. Ask an operator first

| Question | Answer |
|---|---|
| How do you close an alert today, and who decides? | |
| What does keeping a ticket open three more days cost? | |
| What does one repeat stop cost, in hours or visits? | |
| How many extra repeats per 100 alerts would you accept? This is the margin | |
| How many tickets can one person review in a week? | |
| Can we see event logs and work orders? | |

If the margin is blank, use zero and call the test exploratory.

## 2. Choose the site without looking at outcomes

Check PVDAQ 1202, then 1203, as `V4_SITE_PROTOCOL.md` says. Prefer another owner with event logs. Downloading needs the team's approval. Require:

- 12 or more inverters, each with at least three usable neighbors facing the same way
- a clock within 30 minutes of solar noon
- a year of history before the test starts, and 14 days after the last alert
- a site-wide meter if there is one, to check that stops are real

Write down every site you reject, and why.

## 3. Decide how many alerts you need

Simulate from the California paired results, resampling inverters. Reach 80% power for a gain in quiet closes with the repeat margin above. In California the 95% range on repeats was about 15.4 points wide with 22 inverters. Expect to need several times as many. If you cannot reach it, say so before opening outcomes.

## 4. Freeze

- Settings: `W5` for stops, `learned` for partial losses, as in `app/src/v5/methods.js`
- Definitions: `science/v4_episodes.py`. Report the wider yardstick beside them
- Rivals: version 4 with the stop check, matching (`match5_0.2+w2`), 1, 3 and 5-day watches, and a five-day watch for any 10% loss
- Unit: one alert that seemed to clear. Denominator: all such alerts, per 100
- Missing follow-up: unknown, with both extremes reported

Hash this file and the code. Have the team leader store a dated copy outside this folder **before** any outcome is opened.

## 5. Score once

Success needs both:

- the lower end of the 95% range for extra quiet closes per 100 is above zero
- the upper end for extra repeats per 100 is below the margin

Resample whole inverters and show 90-day blocks beside it. Anything else is "inconclusive" or "worse". Report the split by loss type, the wait in days and every case that failed.
