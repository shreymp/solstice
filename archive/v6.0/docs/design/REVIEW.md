# Design review

Every critique here came from an AI agent, using the Impeccable and UI UX Pro Max design skills or a separate reviewing agent. **No user has tested the app.** That is still to do.

## Two openings, same data

Both were drawn with the real March 9, 2018 readings and looked at in a browser before any app code was written ([explore.html](explore.html)).

| | A. The strip | B. The split |
|---|---|---|
| Picture | [opening-A-strip.jpg](opening-A-strip.jpg) | [opening-B-split.jpg](opening-B-split.jpg) |
| Idea | The question sits inside the hidden future | A panel on the left holds the question and two big numbers |
| Good | The traces get the full width. The eye meets the question exactly where knowledge ends | Quick to scan. The two numbers tell the story alone |
| Weak | The two key readings had to be read off the axis | Left third is mostly empty. The numbers sit away from the moment they describe. It looks like any dashboard |

**Chosen: A.** B's best part, the two large readings, moved onto A's cursor. So one line carries the time, the ratio and the power, and everything to its right is hidden. That line became the signature used on every time chart.

## What changed after critique

| Before | After | Raised by |
|---|---|---|
| Two time markers competed: a slider thumb and the cursor, a few pixels apart | One cursor. Drag the chart itself. The slider stays for keyboards and screen readers and lights up the cursor | Design reviewer |
| Big readings collided with lines and with the "same as neighbors" label | Each reading looks for the spot that covers the least. The label is now part of the chart's unit | Design reviewer |
| Three static drawings opened the presentation | One made-up 30-minute alert on the real chart, with the cursor traveling through it | Design reviewer |
| Week chart names sat on top of the data | Names have their own column. Retest pins have their own row | Design reviewer |
| In the case we got wrong, the miss was at the bottom of the panel | It is the first thing under the finding, and marked on the chart | Design reviewer |
| The record opened with an ID and a version | It opens with 56%, 101%, 70% | Design reviewer |
| HeatTrace used the "this circuit" and "neighbors" colors for warming and cooling | Ink, solid and dashed, labeled on the line | Design reviewer |
| "Wrong 40 times out of 1,184" | 597 came back, 242 closed, 40 wrong, beside the simple rule's 33 | Competition and usefulness reviewers |
| "SI: four explanations" | "SI range, four checks", with SI defined right below | Competition reviewer |
| "Read the meter" | "Lock the time, show the readings" | Usefulness reviewer |
| Heading zeros were thin | Headings use proportional figures | Own inspection |

## What we avoided on purpose

Card grids, gradients, glass, glowing dark dashboards, status badges, icon tiles and stock solar photos. Rules for this are in [DESIGN.md](../../DESIGN.md).

## Accessibility checks

| Check | Result |
|---|---|
| Sideways scrolling at 390 px, 8 screens | None |
| Text contrast, 8 screens, by script | No failures against WCAG 2.2 AA |
| Tap targets outside running text | 40 px or more, most 44 |
| Unnamed controls, repeated ids | None |
| 200% zoom equivalent (720 × 450) | Fits, nothing cut off |
| Keyboard | Whole route works. Focus ring is 3 px. Arrow keys move the cursor |
| Reduced motion | Reveal and presentation jump instead of moving |
| Same data without the chart | Every chart has a table or a sentence, and hidden values are missing from those too |

These were done by script and by looking at screens. Nobody has tested with a real screen reader or with people who use one.

## Screens

[1 opening](screens/1-opening.jpg), [2 reveal](screens/2-reveal.jpg), [3 decision](screens/3-decision.jpg), [4 import](screens/4-import-flawed.jpg), [5 opening, phone](screens/5-opening-390.jpg), [6 retest, phone](screens/6-retest-390.jpg), [7 evidence](screens/7-evidence.jpg), [8 HeatTrace](screens/8-heattrace.jpg), [9 retest, small laptop](screens/9-retest-1280x720.jpg)

## Round two, after the pre-mortem

| Problem | Change |
|---|---|
| 5.5 beside 11.5 kW did not look like 56% | The neighbor line is now on this circuit's tilt too, so 5.5 beside 10.0 does |
| Day names touched at 1280 wide | Short dates when columns are narrow |
| Judges could not see what the SI added | A new section in "How we trained it", with a three-bar chart and the result that hurts beside it |
| No national context on screen | One sentence with its source on the first presentation screen |
