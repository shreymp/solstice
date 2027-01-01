# Example case: the cloud and the carport

Made by `node tools/example.mjs`. Check it with `node tools/replay.mjs docs/example-case/record.json`.

**Question.** On March 9, 2018 circuit 1 of NIST's carport array made 56% of what its neighbors made. At 4:15 PM it matched them. Was it fixed?

**Finding: Loss recurred.** At a retest able to show the original loss, the circuit was low again.

| | |
|---|---|
| During the alert | 56% of neighbors |
| When it seemed to clear | 101%, while its own power fell from 5.5 to 4.2 kW |
| Retest times chosen | Sat, Mar 10, 3:30 PM; Sun, Mar 11, 3:30 PM; Fri, Mar 16, 3:35 PM |
| First retest, share of rated power | circuit 40.5%, 34.6%, 29.7%, 25.8%, 22.5%, 19.8%. Healthy at least 45.1%, 40.5%, 39.7%, 38.0%, 36.3%, 35.1% |
| Next | Keep the case open. First check for known shade at this hour, then the inverter or combiner event log. |

**What it does not show.** Nothing here was broken or repaired. A nearby building shades this circuit on winter afternoons.

## The choice does not use later readings

2109 later readings of this circuit were replaced and the times chosen again.

| Later readings | Times chosen | What the retest then finds |
|---|---|---|
| As recorded | Sat, Mar 10, 3:30 PM; Sun, Mar 11, 3:30 PM; Fri, Mar 16, 3:35 PM | recurred |
| Every later reading set to zero | Sat, Mar 10, 3:30 PM; Sun, Mar 11, 3:30 PM; Fri, Mar 16, 3:35 PM | recurred |
| Every later reading set to match the neighbors exactly | Sat, Mar 10, 3:30 PM; Sun, Mar 11, 3:30 PM; Fri, Mar 16, 3:35 PM | unverified |
| Every later reading blank | Sat, Mar 10, 3:30 PM; Sun, Mar 11, 3:30 PM; Fri, Mar 16, 3:35 PM | unverified |

Changing the case's label, notes and evaluation flag instead gives the same times: yes. The rule takes no label as input. The finding changes when the readings change, as it should. The times do not.
