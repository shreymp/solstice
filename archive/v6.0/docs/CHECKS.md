# Check log

Run December 23, 2026, on a Mac with Node and Python 3. Repeat the first four yourself.

| Check | How | Result |
|---|---|---|
| Automatic tests | `node --test tests/*.test.js` | 68 of 68 pass |
| Example record repeats | `node tools/replay.mjs docs/example-case/record.json` | Reproduced: Loss recurred |
| Raw files unchanged | `acquire.py --verify` in `science/` | 54 of 54 match |
| Model B refit equals the shipped file | `ablate.py` | Difference 0.0. Training 8 to 9 seconds on 1.2 M rows, peak memory 3.3 GB |
| Clean copy | Copied without `data/raw`, `data/work` or `.venv`, then `python3 serve.py` | Starts, pages load, 68 of 68 tests pass, example record repeats |
| Browser and Python agree | `tests/parity.test.js` | All eight cases, and both sides of the retest rule |

## What the tests cover

| Topic | Covered by |
|---|---|
| Readings behind the opening | 56%, 101%, 68% recomputed from the raw file by a separate reviewing agent |
| Units | Watts and megawatts mixed up, impossible ratings, thousands commas, decimal commas |
| Time zones | Offsets, daylight saving both ways, impossible times, dates that could be read two ways |
| Zero and missing | Blank stays blank, zero stays zero, a circuit off for the whole file is a loss and not a unit error |
| Poor files | Repeated and shuffled rows, a shifted clock, duplicate names, odd intervals, too few neighbors, a file that ends too soon |
| Status limits | An uploaded file never gets "Recovery supported". A healthy circuit is never called an ongoing loss |
| Blind choice | Replacing every later reading moves no retest, in built-in cases and in uploads. No chart axis is set by a hidden reading, in a built-in case or a file |
| Export | Records replay exactly at 1, 5 and 15 minutes, for both methods |

## Looked at in the browser

| Check | Result |
|---|---|
| All 11 presentation steps at 1440 × 900 | Correct screen, no console errors. Back and Reset return to the same state |
| 1280 × 720, 390 × 844, 360 × 740, 720 × 450 | Nothing cut off, no sideways scrolling |
| Contrast, target size, names, repeated ids | No failures. Details in [design/REVIEW.md](design/REVIEW.md) |
| Restart pressed during the reveal | Stays hidden |
| Changing a column's use after import | Circuit and neighbors stay correct |
| Privacy | No storage, no analytics, no outside addresses in the code. The page is blocked from contacting any other address |
| Network | Every one of 200 logged requests went to this computer. We did not unplug the network |
| Keyboard | The time slider, step buttons and presentation keys work, and focus is visible |
| Reduced motion | With the browser's answer to "reduce motion?" forced to yes, the reveal and the first presentation screen jump to their end state |
| Print | With the print styles applied to the screen, the record is a clean sheet without menus or buttons. No paper or PDF was made |
| A file from start to finish | Example loaded, opened, revealed, locked and recorded on the final code: Loss recurred, 86%, 102%, 85% |
| Export | The saved file holds the finding and both readings, and nothing is sent |

## Faults the reviews found, now fixed

| Fault | Why it mattered |
|---|---|
| A file without ratings was scaled by its highest reading, later ones included | Later readings could move the retest. Ratings are now required |
| No clearing time meant "Loss ongoing", even for a healthy circuit | A false finding. It now needs a loss still present at the end |
| Changing a column's use could make a circuit its own neighbor | Wrong comparison |
| Unreadable numbers were treated as missing | Silent loss of data |
| The app claimed no light sensor was used at the carport | False. Two total-light sensors correct for tilt. The text now says so |
| Georgia results were given as "of 1,184" | 587 of those never came back. Now shown against 597 |
| Falling coverage was blamed on an ageing range | Wrong. More inverters were off |
| The opening chart's percent was corrected for panel tilt but its neighbor kW line was not | 5.5 beside 11.5 kW does not make 56%. The line now has the same correction |
| "597 inverters came back" | There are 40 inverters. It is 597 alerts |
| Nothing said the opening needs one-minute readings | At five minutes it matches for one reading only. Now stated beside the case |
| In a one-minute file, the five-minute average holding the clearing moment also held later minutes | A later reading could count as evidence and move the retest. Found in round two. That average is now left out |
| A retest could be shown as starting before the alert cleared, with a negative wait | Display fault. The first step is now the first one after clearing |
| The record gave the wrong start for losses longer than two hours | It used the start of the chart |
| The stored brightness index for California and Georgia cases still included the tested inverter | The app said it did not. Re-exported without it. No retest or finding changed |
| Files stamped near half a minute lost readings | The clock's offset is now averaged in seconds. A first fix failed on badly jittered files, found by a rerun of the review and also corrected |
| A dead inverter drawing a little power was read as missing | Small negatives now count as zero |
| A 600-day loss froze the page for 29 seconds | Now about 1.2 |

## Known and left

- Checking a very large file (200,000 rows) takes about two seconds each time a setting changes.
- The file check looks at the whole file, later readings included. Its counts of missing readings, and warnings such as "never passes 2 kW" or "makes only 15% of what the others make", appear before you reveal anything and can hint at what comes later. The retest choice does not use them.

## The freeze log against the files today

All 11 fingerprints in the last entry, the one in force for the Georgia score, match the files on disk. Earlier entries differ for the protocol and some scripts because later parts replaced them before scoring, as each entry's label says. The frozen copies of protocol parts 1, 2b and 2c in `docs/` match their entries; the short-lived part 2 text was not kept. The app's own copy of the rule (`app/src/lib/policy.js`) is not in the log. On December 23 we changed it for speed only: it keeps a sorted summary instead of sorting again. The tests that compare it with the frozen Python rule still pass, and no built-in choice moved.
