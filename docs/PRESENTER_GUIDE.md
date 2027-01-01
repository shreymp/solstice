# Presenter guide

Four minutes, 11 steps. Open the app, choose **Present**, talk over the first screen, and press Next. The clock starts with your first Next. Or press **Start clock** when you begin speaking. Next is the right arrow or Page Down (most clickers send that). Back undoes a step exactly. Reset returns to step 1 and hides everything again.

The words below are a plan, not a script. Say it your own way.

| At | Screen | What to point at | What to say |
|---|---|---|---|
| 0:00 | An alert clears by itself | The moving cursor | America's large solar farms made a third more power last year than the year before. Someone decides which alerts there are really over. Here a circuit makes about half of what its neighbors make. A cloud comes. The neighbors drop, and now they match. A rule that watches only the ratio closes the case. These numbers are made up. The next ones are not |
| 0:25 | March 9, 2018, paused at 4:15 PM | 101%, and the power that fell | A real carport in Maryland. 56%, then 101%. Would you close it? Let them answer |
| 0:35 | What happened next | 68% and the sunlight line | A building shades this circuit, so it had already lost its direct sun. The cloud took it from everyone. When the sun came back, so did the loss |
| 0:50 | A cloudy moment that week | The dotted light line, then the "would hide" marks | SI is the federal term for AI, and this is its job here. Few sites measure direct sunlight, so we trained a model to estimate it from power and the sun's position. It had to learn from a light instrument at that site first. When it says there is little direct sun, a shadow could hide. So a good reading here means nothing |
| 1:20 | HeatTrace | The number changing sign | We asked if heat was the clue. It looked like it, until we compared fairly. So we left it out |
| 1:35 | The retest, chosen blind | Pins 1 and 2, four rows | Four written checks ask: would four different problems all show here? First yes is Saturday, 3:30 PM |
| 2:00 | Can it peek? | "Same choice" | We replaced every later reading with random numbers. The choice did not move |
| 2:10 | Show the readings | "Loss recurred", 70% | Now we look. Still low. Keep it open |
| 2:35 | Georgia | The top bars, then 40 and 33 | A farm it never trained on. One try, rules written first. Our second model's picture of normal had a 23% lower error penalty than the best simple method. On decisions, 597 alerts there cleared. Closing at once was wrong 244 times. We were wrong 40 times. A simple rule was wrong 33 times, but closed fewer |
| 3:05 | One it got wrong | "But then" and "Stopped again" | Two good days, then it stopped again. Random faults can beat any two checks |
| 3:30 | The record | 56%, 101%, 70% | An operator gets a reason and a time, and still decides. For stops and missing strings it needs only power readings a site already has. For shadows it also needs a light sensor to learn from. Any U.S. site with four matching circuits could try it, but each new site has to test it first |

Ends at 3:55.

## Say these exactly right

- The opening case is a **building's shadow**, not a broken part.
- Georgia tested the **healthy range and the retest decisions**. It did **not** test the sunlight model. Georgia has no light instrument.
- "Never seen" means Georgia was not used for training. It does not mean live use.
- A simple rule, same sun and same power, did about as well at avoiding false all-clears: 33 wrong against 40.
- **If asked "why SI?"** In Maryland, the same retest rule was wrong on 65% of shadow alerts with brightness alone, 3% with a real light instrument, and 2% with our sunlight model. The model stood in for an instrument. A simple rule with no model at all was wrong on 1%, so do not say SI was needed to avoid mistakes here. The other model, the learned range, describes normal output better, but a fixed range did about as well inside the rule. Say both.
- Recognizing more real recoveries (202 against 149) is a lead we noticed afterward.
- No claims about dollars or energy saved. We have no evidence for that.

## Likely questions

**What did you train?** Two sets of decision trees, from raw public data. One learns what range is normal. One estimates how much light comes straight from the sun.

**Why not a bigger model?** The job is 9 numbers in, 3 out, and it has to run in a browser with no network.

**Is it better than waiting a day?** In Georgia, waiting 24 hours was wrong 208 times.

**How many alerts does it leave open?** 942 of 1,184 in Georgia. 587 of those had not come back at all. It left 355 that had come back open, and 160 of those were fine. A correct close took about three days.

**Is the retest rule learned?** No. The four checks are written by hand. The range they use is learned.

**Did Georgia test clouds?** No. It tested inverters that stop and restart. The cloud evidence is one shaded circuit in Maryland: 57 cloud "recoveries" in four years. The sun came back within an hour in 16. The loss came back in 14 of those and partly in the other 2.

**Does the range get worse over the years?** No. More inverters were off in later years. Leaving those out, coverage is 85% in 2016 and 86% in 2023.

**Would a real system fall for March 9?** Only one that reads every minute. Averaged to five minutes, it matches for one reading. For a case at five-minute readings, open **The inverter that restarted**: a stopped California inverter ran for 15 minutes under cloud, then stopped again.

**How often is it wrong when it closes?** In Georgia, 40 of 242 closes (17%). In California, 256 of 401 (64%), because stops there come and go.

**Can it find the fault?** No, and it does not try.

**Would it work on my roof?** Only with at least four circuits facing the same way.

## Before you go on

1. Start the server and open the page while you still have time. It works with Wi-Fi off.
2. Browser at 100% zoom, full screen.
3. Click through all 11 steps once, then press **Reset**.
4. If something breaks, press **Exit** and choose **Present** again.
