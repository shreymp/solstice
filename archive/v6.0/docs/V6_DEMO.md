# v6 demo: spot the defect

Start: `python3 serve.py`, then open `http://localhost:8765/#/v6`. It works offline.
Rebuild the data: `.venv/bin/python science/v6/cases_export.py`, then `node tools/v6_export.mjs`.
Check an exported record: `node tools/v6_replay.mjs record.json [your.csv]`.

## Three minutes, screen by screen

| Time | Screen | Do | Say |
|---|---|---|---|
| 0:00 | Recording A | Press Play. Let a volunteer press “Something is wrong now”. | “This is a real string in Brazil. You see only what has happened so far.” |
| 0:30 | Recording A, answer | Point at the four clocks. | “The experimenters added a resistance at minute 10:01. v6 flagged it 99 seconds later. The ordinary alarm needs 15 minutes and the trial lasted under ten, so we claim no lead.” |
| 0:50 | Recording A, explanations | Move the slider to about minute 17. | “It ranks added resistance first, shade second, and always lists unknown. Right after the alarm it said it was too soon to name.” |
| 1:10 | Recording C | Drag to Aug 31, then answer. | “A California inverter lost about a sixth of its current. The ordinary alarm was first here, 2 hours 20 minutes before v6.” |
| 1:30 | Plan a retest | Lock, scramble, reveal both. | “It looked fixed on Sep 15. We choose the next checks without this inverter’s later readings. Live, each time is known only as its half hour ends, because the rule waits for the neighbors. Changing the hidden readings does not move the times. No trained model is used. In the study v5 recognized 20 of 23 returns and this rule 18, so it is stricter, not better.” |
| 2:05 | When it shows | Point at a hatched cell. | “The v6 alarm was on in 42% to 98% of readings with the same loss, depending on light and output. The switch shows the ordinary alarm. Hatched means not enough data, so no number. This is not a chance of repair.” |
| 2:25 | Recording E | Answer, then read v6's line. | “This one is our mistake. v6 used old readings and raised a false alarm on a healthy inverter.” |
| 2:40 | Does it work? | Read the headline and the two answers. | “No. v6 was a day sooner than the change detector we planned to test against. Then a reviewer built that rival properly, and it was a tie. On recovery v6 only tied a copy with no trained model.” |

If someone asks about repair: CloudProbe never certifies a repair, closes a ticket or tells anyone how to work on equipment.

## The six recordings, and the rule that chose each

The rules are in `science/v6/cases_export.py`, and the script applies them. No dated record proves they were fixed before anyone saw v6's alarms, so treat the recordings as examples, not evidence.

| Recording | What it is | Rule |
|---|---|---|
| A | UTFPR, added resistance | First resistance trial on the last day with all three trial types |
| B | California inverter 13, healthy | Control for C, 30 days earlier. The ordinary alarm is false here |
| C | California inverter 13, lost string from Aug 30, 2021 | First loss from June 15, 2021 that lasted 14 days and has a return date |
| D | UTFPR, nothing done | Control for A, same day, closest sunlight |
| E | California inverter 9, v6 false alarm on Jul 26, 2021 | First loss v6 missed. It missed none of the 19, so the rule takes its first false alarm |
| F | California inverter 9, lost string from Jul 11, 2021 | First loss with no confirmed return date. Nobody can say who was right after the last labelled day |

The names are neutral, so the list does not give the controls away. The opening line is set for a case and its control together, for the same reason.
“Can you spot the defect before the alarm?” is earned by C and F, where the ordinary alarm fired after a labelled start. B, its control, shows the same line although B has no labelled start. A different line would tell the viewer which one is healthy. The rest ask “Would this loss be visible right now?”

## Measured, inferred, unsupported

**Measured**
- AC power in California. DC current, voltage and sunlight in Brazil.
- The start and end of each Brazil trial, to the second.
- How often the v6 alarm and the ordinary alarm were on in each light and output cell, with counts.

**Inferred**
- California losses and returns. They come from DC current, a separate channel. The start is known to the day. No one inspected the inverters.
- California brightness. It is estimated from the neighbors.
- Expected output and its normal range.
- The ranking of explanations. The scores order the evidence. They are not probabilities.

**Unsupported**
- That any repair was made or worked.
- What part failed.
- Naming an electrical fault outside 10-second readings from two strings.
- Weak light in Brazil. Every trial was in strong sun.
- A lead time where one alarm never fired.
- Results at other sites, money saved, or a national figure.

## What was tested in the browser

In-app browser, December 26, 2026: 1280 by 900 and 390 by 844. Scan, retest, map, your file with both samples, results, and the error page for a missing file. The map and results were checked again at both sizes after the last change, the retest at 1280 only. Export was clicked, and the record it made was rebuilt in Node with the same digest. No file was saved to disk. One scan was answered with the keyboard only.
The print layout was checked by applying the print rules on screen. No paper or PDF was made.
Not tested: Safari, Firefox, a real phone, a screen reader, the system file picker, and the reduced motion setting in a live browser. Unit tests cover Play with reduced motion on.
