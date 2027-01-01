# CloudProbe v6.1: corrected report

December 27, 2026. An outside audit, run with another AI (ChatGPT/Codex) and supplied by the user, reproduced every v6 test and result, and still found errors that mattered. This report replaces `V6_REPORT.md`, which is kept as it was. The whole first build is in `archive/v6.0/`.

**All of this is development data.** The same team made the methods, the rules and the scores, and had seen the outcomes before these corrections. Nothing here is a blind test, a diagnosis or proof of a repair.

## Answer in one minute

| Question | Answer | Status |
|---|---|---|
| Does it **detect** a lost string? | 19 of 19 at one California farm, 22 false alarms. A properly built change detector: 19 of 19 with 30. The ordinary 10% alarm is about two hours faster and has 1,462 | Works. **No advantage shown** over the fair rival, and no proof the two are equal |
| Can it **name** the change? | 27 of 28 scripted faults on one string in Brazil, after the readings settle. From ordinary power data: no | One plant, a case study |
| Can it say when a loss **shows**? | Partly. Over all readings the alarm was on in 73%. Inside its limits that ranges from 80% to 98%, depending on light and output. Under 10% and over 80% of rated output it is off by design | Description of one farm |
| Does it judge **recovery** better? | No. A copy with no trained model had the same three main counts, and differed on one unclear alert. A plain seven-day watch caught as many losses and recognized 17 returns against 18, but took 7 days instead of about 1 | Faster than waiting. Otherwise no advantage |
| Did a **trained model** help? | Nothing trained runs in the detector or the retest. The visibility forecast changed none of 12 later decisions, and could only have changed 7 of them | Decision benefit not shown |

## What changed, before and after

| Found by the audit | v6.0 | v6.1 | Effect on results |
|---|---|---|---|
| A full stop could "clear" with no evidence | Page said "cannot judge" while the file said "clear" five days later | One set of rules decides for page, print, export, replay and study. A stop watch needs a real stop and strong light read on five days | None of 420 study decisions changed. **No study case is a pure stop, so this rule has only made-up tests behind it** |
| Same case, 4 readings after clearing | "Did not reach normal before day 7" | "The readings end too soon" | |
| Later readings were visible before the lock | Recording F showed two days too many. C exported a rule's Sep 18 answer on Sep 16 | Nothing past the current moment is shown or saved. The last reveal is its own button. A second look is recorded as one | |
| A mark 248 s after a trial ended said "You saw it" | | "You marked it after the loss had ended" | Marks and alarms count only inside the event |
| One late reading rewrote history | 1,222 earlier states changed in recording A | None. The kind of data is declared, not guessed from the whole file | All 1,294,914 saved alarm rows are unchanged |
| "Abnormal" while the last reading was missing | Yes | No. The page dates the evidence and shows its gaps | |
| Visibility labels looked two readings ahead | Later period: ordinary alarm on in 40,106 of 57,878 readings, v5 rule in 37,359 | 38,234 and 35,067 on the same rows | The 19 of 19 is a different count and does not move |
| Map range "42% to 98%" | Mixed in readings the alarm never judges, and left out the zeros | 80% to 98% across the kinds of light and output inside its limits, 0% outside them, 73% over all readings. These are from the months the limits were set on. In the later period: 78.6% | **The counting changed. The alarm did not get better** |
| "The trained model changed no decision" | Only a table had been removed. The trained forecast was never tried | Tried, on the same alerts, watch and looks | 0 of 12 later decisions changed. In 5 of the 12 the decision came before any planned look, so only 7 could have changed. The true share could still be up to 26% of all alerts, or 41% of those a map could change |
| Seven-day watch "recognized 0 of 23 returns" | Our error. The study stopped it before its last check | 17 of 23 | Weakens v6's case. Found while fixing the audit's points |
| Blind runner accepted swapped inverters and counted zero healthy days as zero false alarms | Yes | Refused, or "cannot be scored". Missing numbers are blank, never zero | No real site was opened |
| Blind runner rescaled each inverter, the app does not | Only 4,054 of 5,134 alarm times would match | 5,134 of 5,134 | |
| Loss days with a gap inside | Counted as one run | Three missing days in a row end a run | Still 19 of 19, 22 false alarms |
| Benchmark ignored fields named "share" and "shade" | Yes | Every field compared. Files that are missing, extra or stale are errors | |
| Replay accepted 99 retests that never happened | Yes | Refused, with the reason | |
| Uploads: empty last day, readings moved by a minute or two, no days after the scan | Yes | Fixed | |

Recordings B and E used to say "shared outage" after seven days. They now say "cannot judge" at the clearing, because the readings before it showed neither a partial loss nor a clear full stop.

### Found by a second, fresh reviewer (also an AI, which built none of this)

| Found | Now | Effect on results |
|---|---|---|
| **A false "clear".** Output that kept dropping to zero for five days passed as recovered, because no 15 minutes in a row were zero | 15 minutes near zero in all, in a row or not, keeps the alert open. The limit for the neighbors is the detector's own 10% | None: 0 of 90,329 saved values in the 420-alert study changed |
| **The blind runner called a detector that saw nothing quiet.** With blank power it reported no false alarms | A healthy day counts only with an hour of readings the detector could use. Otherwise it is unknown, and with none the result is "cannot be scored" | No real site was opened. California is counted both ways in section 1 |
| The blind runner accepted a current file hours off, one person under two spellings, and a second try 2 km away | All refused | |
| The benchmark missed alarm times moved by 25 minutes | A move of a hundredth of a second is seen | Every saved time was checked again |
| One logger error row crashed the page | Readings over 1.5 times the rating are left blank, and the page says so | |
| Replay accepted a record that names a field twice | Refused | |
| Several sentences claimed more than the evidence | Corrected here, in the app and in the demo | |

The first full rebuild also found one stale file. A correction from the first audit removes one alarm of a trained model on the Brazil shade data, and that file had not been made again. No number in this report used it.

## 1. Detection

One missing string in six, dated from DC current, which no method reads. 14 inverters, 19 losses, 17,093 healthy inverter-days.

| Method | Found | Typical time from midnight | False alarms | Alarms to read |
|---|---|---|---|---|
| **v6, limits set on other inverters (the scored one)** | 19 of 19 | 10.7 h | 22 | 1,404, of which 901 on unclear days |
| **v6 exactly as shipped, limit set on all inverters' earlier data** | 19 of 19 | 10.75 h | 24 | 1,403, of which 899 on unclear days |
| Change detector capped at its own limit (the fair rival) | 19 of 19 | 10.6 h | 30 | 1,440 |
| Change detector as first planned | 19 of 19 | 35.2 h | 21 | 1,394 |
| Ordinary alarm, 10% for 15 minutes | 19 of 19 | 8.5 h | 1,462 | 3,510 |

- v6 minus the fair rival: 5 minutes slower, 95% range 10 minutes faster to 35 slower. Do not mix this with two other pairs: the shipped version minus the same rival is +10 minutes (−2.5 to +45), and minus the rival's one frozen setting (20 false alarms) it is +5 (−5 to +35).
- v6 and the first change detector match **each other** in false alarms (0.0013 and 0.0012 a day). Both missed the target of 0.01 by about eight times. At the loose target of 0.05 they do not match, so no winner is allowed there.
- **Gaps.** With a limit of 3, 5 or 8 missing days, or none, the count stays 19 of 19. With 2 it is 18 of 18, with 1 it is 17 of 17. 12 of the 497 loss days had no DC ratio.
- **Quiet or blind?** On 421 of the 17,093 healthy days the detector had under an hour of readings it could use, and on 227 of those none at all. The scored count includes them, which flatters every method's false alarm rate a little: 22 alarms in 16,672 judged days is 0.00132 a day, against 0.00129. We found this after scoring, so the table keeps the locked count. The blind runner leaves such days out.
- **441 or 497 loss days?** The protocol's text counted only losses of one string. Its own later addition also counts two runs with two strings lost, 56 days. Scoring used 497 loss and 3,434 unknown days. Healthy days are the same.
- **The peer spread guard** shows no benefit at 36 or 72 readings. The one-day "win" over the first change detector came from a weak rival, not from v6.
- After one alarm, 24 quiet hours follow. That delayed the first notice of two losses by 7 to 8 hours.

## 2. Naming the change

UTFPR, Brazil: 28 scripted trials, one string, seven days, strong sun. 26 of the 28 lasted less than 15 minutes.

| v6 rule | Flagged | Named | Typical time | False alarms in 69.11 hours of strong sun |
|---|---|---|---|---|
| Limit set on the other days | 28 of 28 | 27 | 94.5 s | 1 |
| The 8% in the app, set after seeing all days | 28 of 28 | 27 | 95.5 s | 0, **not held out** |

A name comes only after the readings settle, about three minutes after the alarm. The ordinary alarm needs 15 low minutes, so its 2 of 28 is a limit of the trials. It is not evidence of earlier warning. Trained classifiers flag as many. The simpler one did a little better than the rule: 28 named, in 89 s. On 28 trials that settles nothing, and the page keeps the rule because anyone can check it. **Ordinary power data cannot name damage**, and the app does not try.

## 3. When a loss shows

Four things stay apart: the alarm's condition is met now, a message was sent, a retest could show the loss, and somebody repaired it. Only the first is on this map.

- Later period, one string missing: v6 alarm on in 78.6% of readings (76.2 to 80.9), ordinary alarm 66.8% (64.0 to 69.3), v5 rule 61.1% (57.0 to 65.0).
- In that period the v6 alarm was on at **every** reading it judged. In the earlier months it was on at 99% of the readings it judged. So its map mostly shows how often the rule can judge, not how light affects a loss it can see. The 80% to 98% above includes readings inside the limits that it refused to judge, for example because the neighbors disagreed.
- **Trained forecast against a plain table:** a better error score for the ordinary alarm (0.0366 against 0.0479). On the 12 later alerts, no map, table and forecast all got 9 of 12 right with the same decisions, and no map moved a planned look before a decision. On 21 other losses a separate watch decided first, so they say nothing.
- One planned look found the continuing shadow in 89.66% of alerts, for v6 and v5 alike. Same sun position: 79.31%. Random: 18.30%.
- **Failed or not used:** picking windows to tell causes apart (10% against 12.5% at random), thermal history (adds 0.002 at most), PVPRO (not installed, never run).
- **No number possible:** maps for resistance, shorts, open circuits or shade, and matching with other seasons.

## 4. Recovery

| Method | Maryland losses kept open, of 348 | California, of 7 | Continuing losses wrongly closed | California returns recognized, of 23 | Typical wait |
|---|---|---|---|---|---|
| **v6 with no trained model (in the app)** | 348 | 7 | 0 | 18 | 0.9 days |
| v5 rule, brightness from neighbors | 336 | 7 | 0 | **20** | 0.9 days |
| Best fixed band | 342 | 7 | 0 | 18 | 0.9 days |
| Watch five days for a 10% loss | 344 | 7 | 4 | 18 | 5.0 days |
| Watch seven days for a 10% loss, then three normal readings | 348 | 7 | 0 | 17 | 7.0 days |
| Accept at the clearing | 0 | 0 | 355 | 23 | none |

**Read the 348 with care.** They are one shadow on one circuit over 92 weeks. The label means the loss was seen again within seven days, and v6 watches for that for seven days. 284 were held by that watch and 64 by a low retest. Without the watch the app's version holds 318 and the version with models 331. 86 cleared the same day, and in only 33 of those did an instrument see the direct sun go. The California returns are inferred from DC current. Nobody inspected anything.

Undecided cases and wrong closings are a person's work and a person's risk. We never timed anyone doing it, so there is no saving to claim.

## 5. Test at an untouched site: sealed

No independent outcome was downloaded, opened or scored. PVDAQ 1203 is out: two inverters. PVDAQ 1202 is only a candidate until documents give its reading step and strings per inverter. The runner was rehearsed on made-up data only. It allows one attempt per site, keeps a record even if it crashes, and tests detection only. It cannot validate recovery. It also cannot tell whether a named person is real, whether data were swapped under correct headers, or whether both files are off by the same half hour. People must check all three.

## 6. Notes on dated files we do not edit

- `V6_PROTOCOL.md` line 48 says 441 loss and 3,490 unknown days. Final scoring used 497 and 3,434. See section 1.
- `V6_CHALLENGE.md` line 5 lists the reviewer's commands. Also run `challenge_causal.py saved` before `challenge_paths.mjs`, then `challenge_rival_setting.py` and `challenge_rival_alarms.py`. Current outputs are in `results/v6_1/challenge/`. The first ones stay in `results/v6/challenge/`. Fifteen made-up scenarios there were out of date, and its made-up faults sat on a day too dark for anything to see them. They now sit on a bright day.
- `app/files/V5_IMPROVEMENT_PLAN.md` has five links that do not open from that folder. `V6_1_LEGACY_LINKS.md` gives the right targets.
- The visibility plan and the scoring lock each have one dated v6.1 amendment, both made after the scores were seen, and both say so.

## 7. Reproduce

```
npm run demo:v6      six recordings, app against evaluator and the fair rival, then the page
npm run bench:v6     rebuilds every v6.1 result, the reviewer's included, in a throwaway copy
npm test ; npm run test:py ; npm run test:v6
.venv/bin/python science/v6/eval_lock.py check
.venv/bin/python science/v6/manifest.py      proves the older files and the v6.0 results did not change
```

## 8. Still open, and what unblocks it

| Item | Blocker | To resume |
|---|---|---|
| Untouched site | An approval, a named keeper of the data, an operator's dated margins, 1202's reading step and strings | `tools/v6_blind_runner.py freeze --site NAME --facts site.json --margins margins.json`, then `score BUNDLE --data DIR --approval approval.json --custody custody.json` |
| Real evidence for the full stop watch | No study case is a pure full stop | Look for one in new, approved data. Do not loosen the rule to make cases |
| Novelty and national impact | Oslo study not opened. No operator, no repair records, no savings | `V6_1_SUBMISSION.md` |
| Student work, operator interview, blinded reviewers | People | `V6_1_SUBMISSION.md`, last section |
| Safari, Firefox, a real phone, a screen reader, paper | Not available here | Open the page and follow `V6_DEMO.md` |

**Unsupported on purpose:** cracks, shunt loss, soiling, ageing, repair confirmation, naming a fault from power alone, money saved, other sites, the country.
