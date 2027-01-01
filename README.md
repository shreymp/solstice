# Solstice

### Finding the clean energy we're losing.

![A school roof with four rows of solar panels. Row 3 fades to red and its output drops, while the other three keep producing.](docs/story/hidden-row.gif)

It's a sunny day, and the solar panels on the roof are working. Three of the rows are, anyway.

Row 3 has nearly stopped. From the ground, nothing looks wrong. If one of six matching rows goes quiet, the system can still deliver about 83% of its expected power, and a passing cloud is enough to explain away the rest.

**Solstice finds the row that's falling behind, then works out when to look again to see whether the problem is really gone.**

---

## Small losses add up

![A map of the United States made of solar cells, with a dark patch in the middle. Text reads: 2,960,000,000 kWh of clean electricity, if just 1% were lost.](docs/story/one-percent.jpg)

Large solar plants in the United States made [296 billion kilowatt-hours](https://www.eia.gov/todayinenergy/detail.php?id=67367) of electricity in 2025. Lose just one percent of that, and nearly three billion kilowatt-hours have to come from somewhere else.

The one percent is only an example of scale. But the everyday problem behind it is real: someone has to decide which alarms deserve a visit. Close a case too soon, and a fault can go unnoticed for months. Chase every dip, and there's no time left for the real faults.

## Then the alarm clears

![A parking canopy in Maryland. As the afternoon passes, a building's shadow slides over one of three solar circuits and its output drops.](docs/story/shadow.gif)

At a solar parking canopy in Maryland, a building's shadow crosses one circuit late in the day. Its output drops and an alarm goes off.

Then a cloud passes, or the shadow moves on. The circuit matches its neighbors again and the alarm clears.

Was it fixed? Or did the problem just become impossible to see?

On a chart, **a hidden loss and a finished repair can look exactly the same.** That's the problem Solstice was built around.

## The idea: choose the moment, then look

![A chart of one recorded day. The affected circuit's readings are hidden. Solstice picks 3:30 to 4:00 PM, locks it, then reveals that the circuit is still below its neighbors.](docs/story/retest.gif)

The obvious question is, *"Does this circuit look normal now?"* Solstice asks a different one first: ***"If the problem were still there, would we be able to see it right now?"***

1. **Hide the readings.** Solstice sets aside the affected circuit's data.
2. **Lock in a time.** Using the sun's position, estimated brightness and the neighboring circuits, it picks a half hour when a continuing loss should show. The loss has to be visible under four different explanations of what went wrong.
3. **Look.** If the dip is back, the case stays open. If output is normal when a loss should have shown, that's real evidence of recovery.

Because the time is chosen before anyone sees the answer, the software can't go hunting for a moment that proves it right.

> **What's new here.** Comparing a circuit with its neighbors isn't new, and neither is being wary of an alarm that clears. What we didn't find in the papers and manuals we reviewed was this combination: test whether a loss *would* be visible under several explanations, commit to a time, and only then look. Our search was short and didn't cover patents.

### Did the timing matter?

![Bars showing how often one 30-minute check found a continuing loss. Brightest sunlight 0.9%, random observation 18.3%, Solstice 89.7%.](docs/story/timing-results.jpg)

Across 348 alerts from that one Maryland shadow, each method got a single half hour to look:

| When to look | Found the loss |
|---|---:|
| When the sunlight is brightest | 0.9% |
| At a random time | 18.3% |
| When the sun and neighboring output match the original alarm | 79.3% |
| **When Solstice says to** | **89.7%** |

Against the strongest alternative, Solstice cut missed losses roughly in half, from 20.7% to 10.3%. The time spent looking was the same. Only the moment changed.

---

## What Solstice does

### Spots the circuit that's falling behind

Clouds dim every row together. A fault usually doesn't. Solstice compares each circuit with its neighbors at the same moment and flags a shortfall that lasts.

On records from a California solar farm, it found all 19 losses we could identify, with 24 false alarms. A basic "10% low for 15 minutes" alarm also found all 19, about two hours sooner, but raised 1,462 false alarms. A carefully tuned change detector did about as well as Solstice.

### Sees heat patterns with a neural network

![Two solar panels shown in infrared. One has a single hot spot, the other a whole warm section.](docs/story/heat-patterns.gif)

Production data can point to a row. An infrared photo can point to a panel. Solstice divides the photo into panels, and a trained neural network marks the ones with unusual heat.

![The neural network result. A simple hot-spot rule caught 376 abnormal panels with 7 false alarms. Solstice caught 711 with 16.](docs/story/thermal-network.jpg)

On 3,001 photos it had never seen, a simple hot-spot rule caught 376 of 1,501 abnormal panels. With the network added, Solstice caught **711, or 335 more**, for nine extra false alarms. That still leaves about half unmarked at this strict setting, so a normal photo never closes a case.

### Catches the slow fade

![Fifteen small charts of circuit histories, 13 marked caught and 2 marked missed. Text reads: 13 of 15 declines detected.](docs/story/slow-decline.jpg)

Some losses never set off an alarm. They creep in month by month. Solstice tracks each circuit against its neighbors over the years and separates gradual decline from sudden breaks.

When we added a simulated 2% yearly decline to 15 real circuit histories, it caught 13. It flags a decline. It doesn't predict when a panel will fail.

### Suggests what went wrong, when the data allow it

With separate voltage and current readings, Solstice can tell apart an open circuit, a shorted panel and added resistance. In 28 controlled faults at a research plant in Brazil, it flagged all 28 and named 27 correctly. With power readings alone, it says the cause is unknown.

### Leaves the decision to people

Solstice shows its evidence and can say "cannot judge." It never controls equipment, certifies a repair or closes a case. Production files and photos stay in your browser.

---

## Where it could go

Solstice is meant for any site that already records at least four comparable circuits separately, from a school roof or a warehouse to a solar farm. **Checking production needs no new sensors.** The records may already be there.

- **A school district** could decide which of its campuses' alarms deserve a visit this week.
- **A maintenance crew** could run the same check after a repair to see whether production came back.
- **A solar farm** could find the circuits that are quietly slipping before the loss grows.

![Two proposed tools: a carbon emissions calculator and a nationwide solar impact simulator.](docs/story/whats-next.jpg)

Two tools come next. Neither is built yet. A **carbon calculator** would estimate the emissions avoided by an earlier repair, and a **national simulator** would show what better upkeep could mean across the country.

## What we still have to prove

Solstice is a research prototype. It has not run at a live site.

- The timing result comes from one shadow at one site. We had already seen the electrical data while building the method, so it needs a blind test somewhere new.
- The neural network reads the infrared photos. The electrical alarm and the retest use fixed rules, because trained models didn't improve those decisions in our tests.
- One known bug can give a false all-clear when output keeps dipping partway. It has to be fixed before any real use.
- We haven't measured electricity, money or emissions saved.

![A map of the United States made of glowing solar cells. Text reads: Symbolic: the project's goal, not a measured recovery.](docs/story/goal.jpg)

**The panels are already up there. Solstice is about getting everything we can from them.**

---

Want to try it or check the results? See **[RUNNING.md](RUNNING.md)**. For the full evidence, read the [results report](docs/V6_1_REPORT.md).

<sub>Created by Shrey Patel. Images are from the project's animation; 3D scenes are illustrations. Data: U.S. Energy Information Administration, NIST, U.S. Department of Energy PVDAQ, UTFPR and Raptor Maps.</sub>
