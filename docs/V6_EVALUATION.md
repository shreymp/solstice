# CloudProbe v6: evaluation

> **Superseded on December 27, 2026 by v6.1.** An outside audit found errors in the code and wording below. Corrected numbers: [V6_1_REPORT.md](V6_1_REPORT.md). This page is kept as it was written, so the change can be seen. The full original build is in `archive/v6.0/`.

Development data only. The same team wrote the rules, the methods and the scoring code, and already knew parts of the outcomes. Nothing here is a blind test. Rules: `docs/V6_PROTOCOL.md`, hashed in `results/v6/eval/protocol_lock.json`. Every number: `results/v6/eval/scores.json` and `audit.json`.

## The short answer

**Changed after an independent review (`docs/V6_CHALLENGE.md`).** The one planned win below did not survive. The rival's running sum could climb to 20, far past its own alarm limit, so after a long loss it kept ringing past the return and could not flag any of the 19 losses on day one. Capped at its limit and tuned on data before June 2021, a change detector finds 19 of 19 in 10.6 hours with 30 false alarms. v6 minus that: **+0.1 hours (−0.2 to +0.6). A tie.** This was tried after the scores were known, so it can weaken the claim and it does.

| Question | Verdict | Is it the learned part? |
|---|---|---|
| **Primary 1**, one string lost, California. Set for 0.01 false alarms per inverter-day, **reached 0.0013 (v6 rule) and 0.0012 (change detector)** | **Planned comparison won, no general advantage.** 19 of 19 found by both. The rule is 1.02 days sooner (95% interval 0.98 to 1.07) than one change detector, and tied with a better built one | **No.** The winner is a running median with a threshold. No classifier beats it under the locked success rule |
| Primary 1 at 0.05 | **Not matched.** Real rates were 0.026 and 0.012, too far apart to compare | - |
| **Primary 2**, recovery | **Success rule not met: no advantage shown.** Maryland: 348 of 348 continuing shadows held, against 342 for the best fixed band. California: 18 of 23 restored cases closed, against 20 for v5 | **No.** v6 with every model removed gives the same counts, so that version ships |

**What learning added in v6: no advantage under the locked rules in either primary.** At the strict setting the logistic model raised 16 false alarms against the rule's 22 (difference 0.00035 a day, 0.00006 to 0.00064), and was about an hour slower. The useful parts are simple: a six-hour median, a loss watch, and looking again at the same sun position.

**One reading of the protocol goes the other way.** Its matching line says "if it differs by more than a factor of 1.5". My locked code compares the two methods with each other: matched. If it meant reached against intended, both missed 0.01 by a factor of 8 and Primary 1 would be "not matched". **The lead who wrote that line reads it the second way. So the report claims no win.**

## 1. Detection, California

19 losses of one string in six, on 14 inverters, June 2021 to November 2023. 17,093 healthy inverter-days. The label comes from DC current, which no method reads. Thresholds come from other inverters before June 2021.

| Method | False alarms (per inverter-year) | Found in 7 days | Median time to alarm | Alarms to review |
|---|---|---|---|---|
| Conventional: 10% low for 15 minutes | 1,462 (31.2) | 19 | 8.5 h | 3,510 |
| Daily energy 10% low | 467 (10.0) | 19 | 24.1 h | 2,324 |
| Same as conventional, ignoring full stops | 674 (14.4) | 19 | 8.5 h | 2,013 |
| Change detector, strict | 21 (0.45) | 19 | 35.2 h | 1,394 |
| Change detector, loose | 199 (4.2) | 19 | 9.8 h | 1,642 |
| **v6 rule** | **22 (0.47)** | 19 | **10.7 h** | 1,404 |
| Logistic | 16 (0.34) | 19 | 11.7 h | 1,383 |
| Boosted, loose | 445 (9.5) | 19 | 8.5 h | 1,838 |

Times run from midnight of the first labelled day, so about 6 hours of each are night. 19 of 19 has an exact 95% interval of 82% to 100%, or from 77% if each of the 14 inverters counts once. In 5 of the 19 the loss began during the day before the labelled one. Counted from the drop itself, the gap to the planned rival is still about a day.

**The curves in words.** Every method finds all 19 once it is allowed enough false alarms, so detected share separates nothing. The rule and the change detector both reach 19 at about 0.0013 false alarms per inverter-day. Below that the rule falls to 15 at 0.0009 and 10 at 0.0005. The best plain threshold (16%) still needs 36 times more false alarms to get there. The difference between methods is hours and false alarms, not losses found.

**No lead time.** The conventional alarm fired in all 19 losses and was 2.3 hours *earlier* than the rule at the median. v6 gives far fewer false alarms, not an earlier warning.

**Checks that weaken the win**

- The rule chose its window from five options on early data. The change detector had one setting. After seeing the result I gave the rival five settings too. At 0.0016 false alarms the rule is still ahead, by 1.08 days (0.03 to 3.30). At 0.0036 the rival's gap is 1.7 hours. This check came later, so it can weaken the claim and not strengthen it.
- **901 of the rule's 1,404 alarms fall on days outside the labelled losses that were not clearly healthy.** On 795 of them the DC ratio was 0.80 to 0.87, about one string low, so most may well be right. 52 were lower, 44 between, 10 had no reading. Precision is 96% if those are left out and 34% if all are false. Both are true statements about different questions.
- At the looser setting the rule itself broke down: tuned for 0.05, it gave 0.081. The shipped version gave 0.122. **Ship only the strict setting.**
- The shipped settings used all 24 inverters before June 2021. On later dates: 19 of 19, 24 false alarms, 10.8 h. New dates, not new inverters.
- One farm, one inverter type, one kind of loss of one size.

**Rerun.** Agent 2's score code was edited after my first run. I scored California again with the final code: all 5,672 saved values are identical.

**Independent recompute.** I wrote the conventional alarm and the change detector again from the protocol text. All 10,874 and all 5,410 alarms matched agent 2's times.

**Weakest device.** Inverter 20: 5 of the rule's 22 false alarms.

### With parts removed

| Removed or changed | False alarms per inverter-day | Median time | Change |
|---|---|---|---|
| v6 rule | 0.0013 | 10.7 h | |
| Model C: logistic instead of a rule | 0.0009 | 11.7 h | no advantage |
| Model C: boosted instead of a rule | 0.0021 | 9.6 h | not matched |
| Boosted plus Model B's expected range | 0.0016 | 9.7 h | no advantage |
| Neighbour-spread guard (recent variability) removed | 0.0022 | 9.3 h | slightly more false alarms |
| Full stops not excluded | 0.0039 | found only 7 of 19 | matters at this strict setting. At the loose one it found 19 at 0.016, fewer false alarms than with the exclusion (0.084) |
| Model A, thermal history | - | - | California has no measured direct light or module temperature. Not tested |

The spread-guard and full-stop rows use a fixed 3-hour window. Unchanged, that version gives 0.0016 and 9.3 h.

In fairness to learning: at the loose setting the boosted model stayed under its target (0.026) where the rule did not (0.081). The rates are too far apart to call either one better, and the strict setting makes the question moot.

## 2. Electrical trials, UTFPR

One plant, one worked-on string, 28 scripted trials in strong sun, each about 10 minutes. **A case study.**

| Method | Found | Median | Named right | False alarms in 69 strong-light hours |
|---|---|---|---|---|
| Conventional, 10% for 15 minutes | 2 of 28 | - | - | 0 |
| **Power share, limit from the other days** | **28** | 94.5 s | 27 | 1 |
| Power share, 8% (ships). Limit set after seeing healthy readings reach 6.2%, so **not held out** | 28 | 95.5 s | 27 | 0 |
| Logistic | 28 | 89 s | 28 | 1 |
| Boosted | 28 | 95.5 s | 27 | 1 |
| Voltage share, 4%, not held out | 28 | 91.5 s | 28 | 15 |
| Voltage or current, limit from the other days | 17 | 89 s | 16 | 0 |
| My baseline with no second string | 2 | 106.5 s | 2 | 0 |

- On equal terms (limits from other days) the power rule ties both classifiers: 28 found, 1 false alarm each. The simpler method ships.
- Agent 2's card counts both strings: 32 trials and 130 hours. There the held-out false alarms are 5, 10 and 7. Same data, other denominator.
- The conventional alarm needs 15 minutes and the trials last about 10, so its 2 of 28 is a limit of the trials. Do not quote it as a win.
- "Named right" compares three scripted faults. It is not a diagnosis. Shade gives the same readings (La Réunion).
- When the *reference* string was the faulty one, no method blamed the wrong string (4 of 4).

## 3. Recovery

| Method | Maryland, shadow continues (348): held / wrongly closed | California, restored (23): closed, median wait | California, continuing (7): held |
|---|---|---|---|
| Close at clearing | 0 / 348 | 23, at once | 1 (2 closed) |
| Bright-light check | 2 / 309 | 20, 0.9 d | 7 |
| Same sun and power | 280 / 0 | 19, 0.9 d | 7 |
| Five-day loss watch | 344 / 4 | 18, 5.0 d | 7 |
| Seven-day loss watch | 348 / 0 | 0 | 7 |
| Fixed ±0.005, neighbour brightness | 342 / 0 | 18, 0.9 d | 7 |
| v5 learned range | 333 / 0 | **20**, 0.9 d | 7 |
| **v6** | **348 / 0** | 18, 0.9 d | 7 |
| **v6, no models at all** | **348 / 0** | 18, 0.9 d | 7 |

- **Maryland.** v6 holds 1.7 points more than the best fixed band (0.5 to 3.2, weeks resampled) and 4.3 more than v5 (2.0 to 6.9). 0 of 348 wrongly closed has an exact upper limit of 3.9% if each of the 92 weeks counts once (1.1% only if all 348 were independent, which they are not). It is one building, so it sets no limit elsewhere.
- **California.** v6 closes 8.7 points fewer restored cases than v5 (-19 to 0): 2 cases, `ca:3:2021-06-05` and `ca:22:2019-12-16`. Against the five-day watch it closes the same number, 4.0 days sooner (3.8 to 4.1).
- **The protocol's rule** says a method wins only if it is no worse on California's restored cases. v6 closed 2 fewer, so that is not shown and the verdict is "no advantage shown". The gains above are descriptive.
- **The 348 is close to circular.** Those alerts are labelled "continuing" *because* a 10% loss came back within 7 days. v6 added a watch for a 10% loss over 7 days. Without that watch it holds 331, which is no better than v5. The version that ships, with no models, holds 318 without it. A plain seven-day watch also holds 348, but closes 0 of the 23 real returns.
- 7 continuing string cases on 6 inverters cannot separate any two sensible methods.

### With parts removed

| Removed | Maryland held of 348 | California closed of 23 |
|---|---|---|
| Nothing | 348 | 18 |
| Model A | 348 | 18 |
| Model B (fixed ±0.02) | 348 | 18 |
| Model D | 348 | 18 |
| All models | 348 | 18 |
| Loss watch | 331 | 19 |
| **Same-sun selection** | **245, and 100 wrongly closed** | 17 |

Selection is the part that matters most. It is geometry and a neighbour comparison. It is not learned.

## 4. Do v5's claims hold up?

I reran v5 from raw decisions in a throwaway copy. All 5,880 saved decisions came out identical.

| Earlier claim | Reproduced? | What I found |
|---|---|---|
| 348 continuing alerts, one circuit, one building | Yes | 92 weeks, 1 circuit, 1 building |
| 86 cleared the same day | Yes | Of these, 51 are the sun moving, **33 are a real lost beam seen by the pyrheliometer**, 2 cleared with the beam still there |
| 252 cleared before 9 the next morning | **Not quite** | 253. 262 cleared on a later day in all |
| v5 holds 333, closes 0 wrongly | Yes | Exact |
| The learned range beats fixed bands | **No** | In Maryland it holds 2.3 points *fewer* than ±0.005 (0.8 to 4.3) and 2.0 fewer than ±0.01. It beats only ±0.02 and wider. In California, 20 of 23 against 18 to 20 is not separable |
| "Fixed bands" are a no-model control | **No** | They skip Model B but still used Model A's light, and the alert list was built with Model B. A truly model-free rerun gives the same order |
| California brightness used future data | **True, and harmless** | Rebuilt from past neighbours only: 30 of 30 cases gave the same action at the same time |
| v5 closes 20 of 23 restored strings | Yes | The bright-light check also closes 20 |
| The app sends each case the right way | **No** | 5 of 30 California cases go down the full-stop path because of one stop of a few minutes on the repair day. Same final answer, 4.2 days later at the median |
| Every "all inverters at zero" event is an outage | **No** | 235 events. In 102 the revenue meter shows the plant was running, so the logger failed. In 66 nobody can tell. The app should abstain when half the site reads zero |

## 5. Counterexamples to keep

- Two restored strings that v5 closes: v6 holds one (`ca:22:2019-12-16`, loss seen again) and abstains on the other (`ca:3:2021-06-05`, neighbours dark or missing too long).
- Three of the four restored cases v6 held were still low that morning (agent 3's check). The label starts at midnight, so the hold was right when made, but v6 does not reopen it.
- Below 0.001 false alarms per inverter-day the rule misses 4 of 19.
- With full stops left in, the same rule misses 12 of 19 at the strict setting.
- Agent 2's card: on 107 of 165 early false-alarm days the inverter's own power really was over 7% low. Some "false" alarms may be real losses the label cannot see.

## 6. Prior work, opened and read

| Source | What it does | What it means here |
|---|---|---|
| [PVPRO, Li and others 2023](https://escholarship.org/uc/item/6bc933j2), [code](https://github.com/duramat/pvpro) | Fits a single-diode model to operating voltage, current, light and module temperature, over windows of data | The proper electrical baseline |
| [RdTools](https://rdtools.readthedocs.io/en/stable/) | Degradation, soiling, availability. Separates logger gaps from outages | Our "logger or outage" question is already a known one |
| [PVAnalytics](https://pvanalytics.readthedocs.io/en/stable/), [pvlib](https://pvlib-python.readthedocs.io/en/stable/reference/index.html) (index only) | Data quality, clipping, shading flags; solar models | No alarm or closing logic found on the pages read |
| [Leloux and others 2014, Performance to Peers](https://arxiv.org/abs/1410.6946) | Compares neighbouring plants to find faults | Neighbour comparison is old |
| [Riley and Johnson, Sandia](https://www.osti.gov/servlets/purl/1060445) | Expected against measured power, with a neural network. Short windows and weak light give more false alarms | The window trade-off in section 1 is known |
| [Spataru and others 2015](https://www.osti.gov/biblio/1401369) | Names module faults from light and dark I-V curves | Naming faults normally needs curves, which we lack |
| [HSE, Better alarm handling](https://www.hse.gov.uk/pubns/chis6.pdf) | How many alarms a person can handle, standing alarms, deadbands on repeating alarms | Controlling repeats and standing alarms is standard practice |

We claim no novelty. An alarm that stays open until something proves recovery looks like ordinary latching. **I did not manage to open a source on latching itself** (the ISA article on automation.com returned 403).

**PVPRO was not run.** Version 0.2.1 is not installed and new packages were not allowed. A trial of about 10 minutes at one light level also cannot pin down a single-diode model's parameters. TECNALIA was not tried: it has I-V summaries, not an operating stream. My compact stand-in (voltage from module temperature and light, current from light) found 2 of 28, because its limit was set at the worst healthy reading. It is a weak rival, and **"better than PVPRO" has not been tested**.

## 7. An independent site

No site passes every rule (`docs/V6_SITE_SCREEN.md`). PVDAQ 1203 is out: it has 2 inverters. PVDAQ 1202 is a possible small second site with 6. Both stay unopened.

`tools/v6_blind_runner.py` is ready and rehearsed on made-up data. It refuses to score without an unchanged bundle, an approval that names a person and a date, and an unused marker. It checks the column count, time zone, 5-minute step and length from the header and time column first, so a wrong file costs nothing. The marker goes *before* any reading is opened, so a later crash still uses up the only attempt. It needs 2 to 9 strings per inverter, because the rule cannot see a loss under 9.8%. It checks that a name looks like a name. It cannot check that the person agreed. **No bundle has been frozen, and margins, witness and approval are blank.** It covers detection only. Its main rival is now the capped change detector from the review, so beating the weak one no longer counts as a win. It runs on one setting (allowance 0.06, limit 3.78), both numbers chosen together on all 24 inverters before June 2021 by `science/v6/challenge_rival_setting.py`. In California after June 2021 that setting gives 20 false alarms, 19 of 19 and 10.7 hours: v6 is 0.1 hours slower (95% range 0.1 faster to 0.6 slower), so still a tie. With the reviewer's four fold settings the same code gives the review's 30 false alarms, 19 of 19 and 10.6 hours.

## 8. What cannot be claimed

1. That AI or learning improved detection or recovery in v6, or that v6 beats change detection.
2. That v6 finds losses other methods miss, or finds them before the conventional alarm.
3. "100% of continuing shadows caught" without saying the label and the watch are nearly the same test.
4. "96% precision" without the 901 alarms on unlabelled days.
5. That v6 is better than v5 everywhere. It closes 2 fewer restored strings.
6. Anything about cracks, repairs, cost, other sites or the country.
7. That this was blind, independent or witnessed.
8. That v6 beats PVPRO.

## Rerun

```
.venv/bin/python science/v6/eval_audit.py prepare && node tools/v6_repro.mjs && .venv/bin/python science/v6/eval_audit.py score
.venv/bin/python science/v6/eval_score.py california at005 tuned shipped utfpr recovery
.venv/bin/python -m unittest tests/v6/test_eval.py
.venv/bin/python tools/v6_blind_runner.py --dry-run
```

**After the lock.** Lock 5 was added after the first scores, because agent 1 changed the end date of restorations in `episodes.json`. Putting the old values back gives the old hash exactly. No score reads that field, so nothing moved.

`eval_score.py` was **not** hashed in the lock, and I extended it after the first scores: the 0.05 comparison the lock had already chosen, the tuned rival, the shipped detector, and six- and seven-day loss watches. `eval_metrics.py`, which holds every rule for counting and deciding, is hashed and unchanged since lock 4.
