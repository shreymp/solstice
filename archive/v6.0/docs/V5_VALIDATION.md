# CloudProbe v5: validation

## The v4 numbers hold up

An independent script matched all seven: 434 alerts, 157 closes, 55 quiet, 102 repeat, and repeats split 17 before the close only, 22 both, 63 after only. Two inverters (6 and 7) hold 41 of the 63. Another inverter was also stopped in 44 of 63.

It also found problems in v4:

- **The waiting baseline was treated unfairly.** 169 of the 316 "repeats" charged to "wait 24 hours" had already happened before it closed. A waiting person would have seen them.
- **The yardstick can fail.** Stops are judged against the eight nearest inverters. When most of those stop too, the stop is not counted: 4,074 confirmations were missed this way.
- **Three coefficient names were on the wrong numbers** in v4's ranking export. No score changed.
- **22 inverters, not 24,** have alerts in the 434.

## Order of time

Folds keep whole outage clusters together with gaps of at least 14 days. Settings come from earlier data only. In folds A and B the learned range had already trained on this farm, so those are not fair tests of it.

| Fold | Method | Setting chosen on earlier data | Quiet | Later repeat |
|---|---:|---:|---:|---:|
| A (204 alerts) | Plain watch | `W5` | 34 | 25 |
| A (204 alerts) | Matching, no model | `match5_0.2+w2` | 31 | 36 |
| A (204 alerts) | Four checks, fixed range | `fixed0.2+w2` | 32 | 41 |
| A (204 alerts) | Four checks, learned range | `learned+w1` | 25 | 38 |
| A (204 alerts) | Exposure alone | `E+e900` | 29 | 54 |
| A (204 alerts) | Proposed v5 | `fixed0.15+e60#h5` | 29 | 44 |
| B (373 alerts) | Plain watch | `W5` | 59 | 43 |
| B (373 alerts) | Matching, no model | `match5_0.2+w2` | 47 | 43 |
| B (373 alerts) | Four checks, fixed range | `fixed0.2+w2` | 46 | 37 |
| B (373 alerts) | Four checks, learned range | `learned+w1` | 35 | 40 |
| B (373 alerts) | Exposure alone | `E+e900` | 38 | 47 |
| B (373 alerts) | Proposed v5 | `fixed0.15+e60#h5` | 48 | 28 |
| C (434 alerts) | Plain watch | `W5` | 73 | 32 |
| C (434 alerts) | Matching, no model | `match5_0.2+w2` | 62 | 47 |
| C (434 alerts) | Four checks, fixed range | `fixed0.15+w2` | 67 | 46 |
| C (434 alerts) | Four checks, learned range | `learned+w1` | 49 | 42 |
| C (434 alerts) | Exposure alone | `E+e900` | 60 | 65 |
| C (434 alerts) | Proposed v5 | `fixed0.15+e60#h5` | 63 | 39 |

**Unseen inverters.** Settings chosen on three quarters of the inverters, scored on the rest, four times over:

| Method | Quiet | Later repeat |
|---|---:|---:|
| Plain watch | 73 | 32 |
| Exposure alone | 60 | 65 |
| Matching, no model | 62 | 47 |
| Four checks, fixed range | 67 | 46 |
| Four checks, learned range | 49 | 42 |
| Proposed v5 | 63 | 39 |

**Over time:**

| Period | Alerts | 5-day watch quiet / repeat | Proposed v5 quiet / repeat |
|---|---:|---:|---:|
| 2022 H1 | 131 | 21 / 15 | 19 / 22 |
| 2022 H2 | 186 | 26 / 10 | 18 / 13 |
| 2023 H1 | 38 | 14 / 5 | 16 / 2 |
| 2023 H2 | 79 | 12 / 2 | 10 / 2 |

## Equal work

Each method beside the watch with the nearest number of closes. The count picks the pair, never the outcome. Names: `W5` is a five-day watch, `#h3` holds inverters with three or more recent stops.

| Method | Closed | Quiet | Repeat | Watch with nearest close count | Closed | Quiet | Repeat | Failure share gap, points (95%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v4 app + stop check | 118 | 55 | 63 | `W0#h3` | 120 | 66 | 54 | 8.4 (−16.8 to 22.0) |
| v4 matcher + stop check | 55 | 26 | 29 | `W0#h1` | 52 | 34 | 18 | 18.1 (−21.0 to 38.5) |
| v4 fixed range + stop check | 169 | 74 | 95 | `W0#h5` | 168 | 80 | 88 | 3.8 (−6.4 to 10.2) |
| Matching, no model | 109 | 62 | 47 | `W2#h5` | 109 | 65 | 44 | 2.8 (−4.4 to 11.1) |
| Four checks, fixed range | 113 | 67 | 46 | `W2#h5` | 109 | 65 | 44 | 0.3 (−9.5 to 8.6) |
| Exposure alone | 125 | 60 | 65 | `W1#h5` | 125 | 70 | 55 | 8.0 (−4.4 to 16.0) |
| Proposed v5 | 102 | 63 | 39 | `W5` | 105 | 73 | 32 | 7.8 (−3.3 to 18.1) |

**As tickets.** Later stops join a ticket that is still open, so one bad inverter is not counted many times:

| Method | Tickets | Closed | Back within 7 days | Still open at the end | Ticket-days open |
|---|---:|---:|---:|---:|---:|
| Close at clearing | 366 | 361 | 263 | 5 | 1424 |
| v4 app + stop check | 127 | 118 | 63 | 9 | 5414 |
| Plain watch | 112 | 105 | 32 | 7 | 2809 |
| Exposure alone | 134 | 125 | 65 | 9 | 5026 |
| Matching, no model | 119 | 109 | 47 | 10 | 4003 |
| Four checks, fixed range | 121 | 113 | 46 | 8 | 3909 |
| Proposed v5 | 112 | 102 | 39 | 10 | 3451 |

## Does it depend on a few inverters?

Quiet / later repeat:

| Cohort | 5-day watch | v4-style fixed range, 2 extra days | Proposed v5 |
|---|---:|---:|---:|
| without inverter 6 | 68 / 28 | 62 / 37 | 59 / 30 |
| without inverter 7 | 67 / 27 | 62 / 36 | 61 / 31 |
| without both | 62 / 23 | 57 / 27 | 57 / 22 |

Leaving out each inverter in turn, proposed v5 minus the watch stays between −2.8 and −1.7 quiet closes per 100. The first proposal never catches up.

## Does it depend on the definitions?

Settings were not chosen again.

| Definition | Alerts | 5-day watch: quiet / repeat | v4 + stop check: quiet / repeat | Proposed v5: quiet / repeat |
|---|---:|---:|---:|---:|
| as defined | 434 | 73 / 32 | 55 / 63 | 63 / 39 |
| stop level 5% | 458 | 74 / 35 | 56 / 68 | 63 / 39 |
| peers at 20% | 505 | 78 / 40 | 52 / 77 | 70 / 39 |
| peers at 40% | 358 | 68 / 34 | 59 / 61 | 56 / 28 |
| stop of 30 minutes | 231 | 45 / 22 | 35 / 45 | 43 / 26 |
| return at 90% | 431 | 74 / 35 | 56 / 68 | 60 / 38 |
| follow-up of 100 strong readings | 434 | 73 / 32 | 55 / 63 | 63 / 39 |
| site-wide reference (check and label) | 434 | 56 / 29 | 40 / 66 | 50 / 36 |
| Georgia, exploratory, nothing tuned | 1129 | 386 / 94 | 235 / 44 | 291 / 61 |

With the wider yardstick the order of methods stays the same. It finds a hidden stop after 9 of the watch's 73 quiet closes, and before 11.

**Georgia disagrees in part.** Against v4 with the stop check the watch gave +13.4 quiet closes per 100 alerts (10.5 to 16.4) but also +4.4 repeats (0.7 to 8.4). The watch closed more there (386 quiet), but 20% of its closes failed, against 16% for v4 and 12% for matching. Georgia shaped earlier ideas, so it is exploratory.

## What our own review changed

We attacked our own results before writing them up.

| Doubt | What we did | What changed |
|---|---|---|
| The five-day watch looks good because it waits | Counted repeats by day 14 for everyone | Watch 40, v4 with check 74. It still leads |
| "No stop check" removed three parts at once | Ran it with only the check removed | The check's effect in the proposal fell from 86 repeats to 9 |
| The learned range beat a weak rival | Tried ±0.02 and ±0.03 | Its lead on shadows shrank from 47 points to 8.9 |
| The model had seen Maryland | Reran a California-only model | Same 333 caught |
| Stops cluster on hot or bright days | Moved stops within their own day | Chance rose from 35% to 48%. The real share is 63% |
| Zeros might be a logging fault | Checked the revenue meter | Mostly real losses, with a rough method |
| A story in the app said nothing had gone wrong | Looked at the readings | Wrong. Most neighbors were down on May 19. The app now shows it |

These were done by the same agent that built v5. They are not outside review.

## Tests

`npm test` runs the JavaScript tests and `npm run test:py` the Python ones. The v5 tests cover:

- stops before, between and after passing retests, and at the exact decision and seven-day edges
- a long outage as one stop, missing readings and missing neighbors
- both daylight-saving changes
- no look-ahead: later readings replaced with blanks, zeros and random numbers
- simple methods running with no model file
- history, incident groups and equal review counts
- the same decision in the browser files and the evaluator
- records that replay, and edits that are caught
- every v5 page
- every file that existed before v5, by fingerprint
