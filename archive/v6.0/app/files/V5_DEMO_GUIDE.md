# CloudProbe v5: demo guide

About two minutes. Open http://localhost:8765/#/v5. Practice in your own words. Do not read this aloud.

| Time | Do | Point |
|---|---|---|
| 0:00 | Case "Back for 45 minutes". Ask: would you close it? Press their answer | They decide before seeing anything |
| 0:15 | The watch runs and stops at 2:00 PM | It stopped again 45 minutes later |
| 0:25 | Press Play | Two fair retests still pass. Version 4 would have closed it. A good test does not cancel a stop |
| 0:40 | Case "Passed twice, then stopped". Keep it open | The tests passed. Time caught it on day six. Point to the dashed squares: the neighbors were down too, so nothing was counted |
| 1:00 | Press "Scramble" | Later readings become random numbers. The retest times do not move, so the method cannot peek |
| 1:15 | Case "The one v5 got wrong" | Five days without a stop, then another. No rule here saw it coming. Ask what else a person could check: the event log |
| 1:35 | Case "The loss clouds hide" | A shadow, not a stop. Waiting would close it. A retest in direct sun catches it. This is where the learned range helps |
| 1:50 | "Does it work?" | Two kinds of loss need two kinds of proof. Our first idea failed its own test, and we say so |

## Likely questions

**What does the SI do?** It learned how far healthy neighbors drift apart. That lets a retest be fair on more days. It helped with shadows. It did not help with stops, so we do not use it there.

**Is a five-day wait really science?** At the California farm it had the lowest failure rate of the methods we compared on stops, and it fails on shadows. In Georgia it closed more alerts, but more of them failed than with version 4.

**How often is it wrong?** About 3 in 10 of its closes stopped again within a week.

**Was this a blind test?** No. We already knew the California outcomes. The next step is a site nobody has looked at.

**Who built it?** Say exactly what you did and what the AI agents did. See `AUTHORSHIP.md`.

## Before presenting

- Reload the page so every case starts fresh.
- Try it on the projector. Nobody has yet.
