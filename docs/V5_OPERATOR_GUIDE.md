# CloudProbe v5: operator guide

**Experimental.** v5 reads recorded data. It does not connect to equipment, close tickets or change alarms. Follow your site's safety procedures and event logs first.

## Start

From the project folder run `python3 serve.py`, then open http://localhost:8765/#/v5.

## Read one alert

1. **Has output recovered?** Yes means 30 minutes of normal output in strong light. It says nothing about tomorrow.
2. **Has it held up when it is hard?** Hours of normal running while neighbors worked as hard as when the alert began. Longer is reassuring, but in our study it did not predict the future better than plain waiting.
3. **Is this part of a pattern?** Stops in the last 30 days, and other inverters that stopped within 15 minutes.

On the chart:

| Mark | Meaning |
|---|---|
| Orange cross | Full stop |
| Dashed square | Down while most neighbors were down too. Not counted, because the yardstick had failed. Look at it yourself |
| Circle with a check | Fair retest, normal |
| Orange circle | Fair retest, low |
| Shaded area | Not reached yet |

## What to do

| It says | Do this |
|---|---|
| Ready for a person to close | Read the history. If it has stopped several times this month, read the event log before closing |
| Stopped again during the watch | Keep it open. Open the event log at the times in the ledger, before anyone resets the inverter |
| Low again at a fair retest | Look for shade at that hour, then check the strings |
| Not tested, no clear return, or too many gaps | Keep it open. Missing evidence is not good news |
| Several inverters stopped together | Look for what they share before treating them one by one |

If you go against the recommendation, the page asks why and puts your reason in the record.

## Monday's queue

A real morning from 2022. Pick an order and how many tickets you have time for. Striped tickets wait and stay open. "Stops per bright hour" is the default because it found the most later failures when there was time for one review a week.

## Records

"Export the record" saves a file on your computer with the evidence up to the time you reached, the recommendation and your decision. To check one:

```bash
node tools/v5_replay.mjs record.json
```

## Do not use it to

- confirm a repair
- name a cause
- decide anything about safety
- judge your own site's data. The v5 pages open built-in cases only. "Check your file" still uses the frozen version 3 rule
