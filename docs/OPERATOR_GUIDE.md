# Operator guide

CloudProbe answers one question: **a low circuit now matches its neighbors, so is that recovery real or could the weather be hiding the loss?** It does not name faults, confirm repairs or touch your alarms.

## Check a file

1. Open **Check your file** and choose a CSV: one row per time, one column per circuit, at least four circuits that face the same way. **Template** gives you the layout.
2. Confirm what each column is, the power unit, the time zone, the site's position, and each circuit's rated power. CloudProbe suggests, you confirm.
3. Read the checks. Anything marked as a stop must be fixed first. Yellow notes are worth reading. The last group lists what your file cannot tell us.
4. Choose the circuit and the time the alert began. **Open this case** opens the same three steps the built-in cases use.
5. In **The retest**, look at the chosen half hour, then press **Lock the time, show the readings**.
6. **The record** has the finding, the reasons and the limits. Print it or export the data.

Works with readings every 1, 5 or 15 minutes. At 15 minutes only the simple rule is available.

## What the findings mean

| Finding | Meaning | What to do |
|---|---|---|
| Loss recurred | A fair reading was low again | Keep the case open, look at the readings |
| Loss ongoing | It never cleared | Keep the case open |
| Recovery unverified | No fair reading yet, or fair readings are good but a person has not decided | Keep open until a fair retest is possible, or decide |
| Data insufficient | No clear loss, or key readings missing | Fix what is named, run it again |
| Recovery supported | Only in the built-in historical cases. Two fair readings on two days were normal | Still a person's call |

Your own files never get "Recovery supported". Two good retests there read "Recovery unverified" with the reason, because we have no way to confirm the outcome.

## When not to trust it

- The fault comes and goes at random. In Georgia 40 of the 242 alerts it closed stopped again within a week.
- Your file has no total and diffuse light columns. A shadow may be missed.
- Neighbors face different ways, or are down too.
- The site is large and clouds are broken. One circuit can lose light before its neighbors.

## What waiting costs

In the Georgia test a correct close took about three days (median 74 hours). 355 of the 597 stops that came back stayed open for a person, and 160 of those were in fact fine. If that is too many open cases for you, the tool is too cautious for your site.

## Files from a live site

If your file ends soon after the alert cleared, there may be no fair half hour in it yet. Keep the case open and load a newer file later.

## Privacy

Your file is read inside the browser tab. The server only runs on your computer, and the page is blocked from contacting any other address. **Clear everything** or closing the tab clears it. Exports go to your downloads and hold readings from the retest, your column names and site position, so treat them like the original.

## Reproduce a record

```bash
node tools/replay.mjs record.json original.csv
```
