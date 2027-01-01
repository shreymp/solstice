# CloudProbe v5: the study

December 23, 2026. Built by Claude Code (Claude Opus 5.6) from `V5_IMPROVEMENT_PLAN.md`, a plan by Codex. No student or operator has taken part yet. All California results look back at outcomes we already knew. **This is not a blind test.**

## The question

Can CloudProbe close more alerts quietly, without more of them failing again and without more work for a person?

## The answer

**For full stops, only partly.** At the California farm the best rule was a plain five-day watch: close only if the inverter returned clearly, ran normally at the end, and never stopped in between. On the same 434 alerts it kept 73 quiet closes and let 32 fail. Version 4 with the same stop check kept 55 and let 63 fail. More quiet closes is well supported. Fewer repeats is not proven, because its range includes zero.

It has costs. It takes five days instead of two, and it leaves 329 alerts to a person instead of 316. **In Georgia it raised repeats:** compared with version 4 it gave +13.4 quiet closes per 100 alerts (10.5 to 16.4) but also +4.4 repeats (0.7 to 8.4).

We had already seen this watch do well (about 73 and 33) in a trial run before the protocol was locked, so its numbers confirm the code, not the idea.

**Our own proposal failed its test.** The first v5 design combined fair retests, hard running and a hold for repeat stoppers. It kept 63 and let 39 fail in about two days. That is better than version 4 on both counts, but the protocol said it had to beat the plain watch, and it did not.

**For shadows, the opposite is true.** The five-day stop watch would have closed 332 of 348 Maryland shadow alerts with the shadow still there. Two fair retests closed none, and with the learned range they caught 333, typically within a day.

So v5 asks what the loss was before it asks for proof. A stop needs time. A partial loss needs the right light.

## Main comparison

434 California alerts from 22 inverters, February 2022 to October 2023. Every method sees the same alerts and, except where stated, the same stop check. "Later repeat" counts a stop confirmed in the seven days after the close.

| Method | Closed | Quiet | Later repeat | Quiet /100 | Repeat /100 | Share that failed | Unknown | Left to a person | Median wait, days | Repeat by day 14 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Close at clearing (needs a clear return) | 361 | 98 | 263 | 22.6 | 60.6 | 73% | 0 | 73 | 0.0 | 288 |
| v4 app, no stop check | 157 | 72 | 85 | 16.6 | 19.6 | 54% | 0 | 277 | 1.9 | 99 |
| v4 app + stop check | 118 | 55 | 63 | 12.7 | 14.5 | 53% | 0 | 316 | 1.9 | 74 |
| v4 tuned matcher + stop check | 55 | 26 | 29 | 6.0 | 6.7 | 53% | 0 | 379 | 1.8 | 32 |
| v4 fixed ±0.05 + stop check | 169 | 74 | 95 | 17.1 | 21.9 | 56% | 0 | 265 | 1.8 | 110 |
| Matching, no model, 2 extra days | 109 | 62 | 47 | 14.3 | 10.8 | 43% | 0 | 325 | 3.9 | 56 |
| Matching + 600 min exposure | 107 | 45 | 62 | 10.4 | 14.3 | 58% | 0 | 327 | 2.0 | 73 |
| Four checks, fixed ±0.15, 2 extra days | 113 | 67 | 46 | 15.4 | 10.6 | 41% | 0 | 321 | 4.0 | 55 |
| Four checks, learned range, 1 extra day | 91 | 49 | 42 | 11.3 | 9.7 | 46% | 0 | 343 | 3.0 | 50 |
| Four checks, learned + 600 min exposure | 88 | 45 | 43 | 10.4 | 9.9 | 49% | 0 | 346 | 2.0 | 52 |
| 900 min exposure, no retest | 125 | 60 | 65 | 13.8 | 15.0 | 52% | 0 | 309 | 2.1 | 75 |
| 1-day watch, hold at 5 recent stops | 125 | 70 | 55 | 16.1 | 12.7 | 44% | 0 | 309 | 1.0 | 67 |
| **Proposed v5** (four checks ±0.15, 60 min exposure, hold at 5) | 102 | 63 | 39 | 14.5 | 9.0 | 38% | 0 | 332 | 1.9 | 48 |
| **Adopted for stops: 5-day watch** | 105 | 73 | 32 | 16.8 | 7.4 | 30% | 0 | 329 | 5.0 | 40 |

Read the "no stop check" row with care: 39 of those 157 alerts had already stopped again before v4 closed them. Version 4 published 55 quiet and 102 repeat because it counted those as repeats. Both ways of counting are in `results/v5/audit.json`.

## The targets we set

| Target | Result |
|---|---|
| Keep at least 55 quiet closes | Met: 73 |
| Bring later repeats from 63 toward 29 | Nearly: 32. A six-day watch reaches 28 with 69 quiet, but it was not the setting chosen on earlier data |
| Better ordering at real review capacity | Only at one review a week: 18 failures found against 11 for oldest first |
| Beat the strongest simple control | **Not met.** The strongest simple control became the adopted rule |

## Uncertainty

| Difference per 100 alerts | Quiet | 95% by inverter | 95% by 90-day block | Later repeats | 95% by inverter | 95% by 90-day block |
|---|---:|---:|---:|---:|---:|---:|
| v5 minus plain watch | −2.3 | −4.8 to 0.8 | −5.6 to 0.0 | 1.6 | −1.9 to 4.7 | −1.0 to 5.1 |
| v5 minus v4 app + stop check | 1.8 | −1.9 to 10.1 | 0.0 to 4.8 | −5.5 | −9.8 to 3.5 | −7.8 to −0.9 |
| v5 minus matching | 0.2 | −2.7 to 6.2 | −2.5 to 3.4 | −1.8 | −4.9 to 1.5 | −5.7 to 3.4 |
| v5 minus exposure alone | 0.7 | −2.1 to 5.7 | −2.0 to 6.3 | −6.0 | −9.0 to −1.5 | −8.4 to −0.7 |
| learned minus fixed, with exposure | −1.4 | −5.3 to 1.2 | −3.3 to 2.9 | −3.7 | −8.8 to 0.0 | −6.7 to 2.4 |
| v4 app + stop check minus plain watch | −4.1 | −11.3 to −1.1 | −8.0 to −2.8 | 7.1 | −2.7 to 12.7 | 3.9 to 9.5 |
| exposure alone minus plain watch | −3.0 | −6.5 to −1.2 | −11.4 to 0.6 | 7.6 | 1.6 to 10.6 | 2.0 to 10.2 |

The five-day watch beats v4 on quiet closes. It also let 7.1 fewer fail per 100, but the 95% range by inverter runs from 12.7 fewer to 2.7 more, so that part is not proven. Two inverters make up 40% of the cases.

**Georgia, exploratory.** Five-day watch minus v4 with the stop check, 1,129 alerts: +13.4 quiet closes per 100 alerts (10.5 to 16.4) but also +4.4 repeats (0.7 to 8.4). Both ranges exclude zero, so the extra repeats there are a real regression.

## What each part added

| Version of the proposal | Setting | Quiet | Later repeat | Share failed |
|---|---:|---:|---:|---:|
| Proposed v5 | `fixed0.15+e60#h5` | 63 | 39 | 38% |
| without the history hold | `fixed0.15+e60` | 79 | 98 | 55% |
| without exposure | `fixed0.15#h5` | 68 | 40 | 37% |
| one retest instead of two | `fixed0.15+e60\|one#h5` | 65 | 49 | 43% |
| learned range instead | `learned+e60#h5` | 40 | 22 | 35% |
| without any retest (exposure only) | `E+e60#h5` | 69 | 53 | 43% |
| without the stop check | `fixed0.15+e60\|nocheck#h5` | 77 | 48 | 38% |
| none of the additions (v4 form) | `fixed0.15\|nocheck` | 101 | 125 | 55% |

- **Stop check:** nearly all of the watch's value. Without it, 255 of the five-day watch's closes fail. With it, 32 do.
- **History hold:** the strongest single lever for a fast decision. It halves failures and costs quiet closes.
- **Exposure:** no value. See below.
- **Learned range:** no measurable value for stops.

**Retests add nothing we can measure for stops.** At about the same number of closes as v4 with the stop check, a rule with no retest and no wait, only a hold on inverters with three or more recent stops, kept 66 and let 54 fail, against 55 and 63.

## A good idea that did not work

We expected hours of normal running at the output where it first stopped to prove more than plain waiting. They did not. At a similar number of closes waiting did better, and shuffling the exposure delays between alerts gave the same failure share.

| Exposure setting | Closed | Quiet | Repeat | Nearest wait | Closed | Quiet | Repeat | Failure share, shuffled (95%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `learned+e600` | 88 | 45 | 43 | `learned+w1` | 91 | 49 | 42 | 48.9% real, 46.7 to 56.1 |
| `fixed0.05+e900` | 110 | 51 | 59 | `fixed0.05+w2` | 110 | 64 | 46 | 53.6% real, 46.4 to 56.1 |
| `E+e300` | 196 | 78 | 118 | `W2` | 174 | 82 | 92 | 60.2% real, 58.5 to 63.9 |
| `E+e600` | 153 | 70 | 83 | `W3` | 139 | 77 | 59 | 54.2% real, 52.5 to 60.2 |
| `E+e900` | 125 | 60 | 65 | `W4` | 122 | 76 | 46 | 52.0% real, 46.0 to 56.0 |

## Shadows and strings

| Method | Maryland: closed wrongly (348) | Maryland: caught (348) | Median days to catch | California strings: closed, truly back (23) | closed, still low (7) |
|---|---:|---:|---:|---:|---:|
| 5-day watch, stops only | 332 | 0 | – | 22 | 2 |
| 1-day watch for any 10% loss | 111 | 237 | 0.4 | 19 | 0 |
| 5-day watch for any 10% loss | 4 | 344 | 0.5 | 18 | 0 |
| Matching, no model | 0 | 280 | 1.0 | 19 | 0 |
| Four checks, fixed ±0.02 (added in review) | 0 | 302 | 1.9 | 19 | 0 |
| Four checks, fixed ±0.05 | 0 | 169 | 2.3 | 20 | 0 |
| Four checks, fixed ±0.15 | 0 | 11 | 2.3 | 5 | 0 |
| **Four checks, learned range (adopted)** | 0 | 333 | 1.0 | 20 | 0 |
| Same, model trained in California only | 0 | 333 | 0.9 | 19 | 0 |

"Caught" means a fair retest was low again. We added that measure after seeing the first results. The ±0.02 range was added in our own review as a harder rival. Against it the learned range catches 8.9 more per 100 (5.1 to 13.2) and about a day sooner. A simple five-day watch for any 10% loss caught more, 344 against 333 (3.2 more per 100, 0.9 to 5.9), but wrongly closed 4 where the retests closed none. Given only one day it wrongly closed 111, because a cloudy day shows nothing.

This is one building's shadow on one circuit. It is an example, not a rate.

## Do inverters stop together?

63% of 8,046 fresh stops began within 15 minutes of another inverter's. Moving each inverter's days at random gives 35%. Keeping each stop on its own day and moving it by 30 to 180 minutes gives 48%, never more than 50% in 300 tries. So part of the overlap is bad days, and part is stops that begin together. **The data cannot say why.**

In 6,005 of those stops DC voltage also read zero, and in 1,487 it did not. A zero can mean an open switch or a dead logger. The site's revenue meter is separate, and in 92% of 211 original stops long enough to test it agrees that power was lost. The method is rough: on running inverters it was wrong 20% of the time.

## Which alert first?

| Order (5-day watch, 105 closes, 32 failures) | 1 a week | 2 | 3 | 5 |
|---|---:|---:|---:|---:|
| Oldest first | 11 | 20 | 25 | 29 |
| 30-day flag | 14 | 19 | 25 | 28 |
| Episodes in 30 days | 15 | 21 | 26 | 29 |
| Episodes per 100 bright hours | 18 | 24 | 27 | 30 |
| Small learned model, unseen inverters | 17 | 23 | 26 | 29 |

A small learned model, tested on inverters it had not seen, did no better than stops per bright hour. It is not used.

## What is new here, and what is not

Comparing with neighbors, waiting, ignoring weak light, matching conditions and counting repeats are all ordinary practice. We do not claim to be first at any of them. What this study adds is a measured answer to when each kind of evidence works: time for stops, light for shadows, and what goes wrong on real data when they are swapped. We did not search the literature again for v5. See `BACKGROUND.md`.

More: `V5_METHODS.md`, `V5_VALIDATION.md`, `V5_LIMITATIONS.md`.
