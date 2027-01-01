# CloudProbe v6: exercises for the team

**No student has done these yet.** Do them yourselves, write down who and when, and use your own words in the entry. Setup: `uv sync`, then start `.venv/bin/python` from the project folder with `import sys; sys.path.insert(0, "science/v6"); from common import *`.

## 1. Find a real fault by hand (30 minutes)

`r = utfpr_raw()` is a small solar plant in Brazil, one row per second. Two strings of eight panels stand side by side. Researchers put faults on them on purpose.

1. Take the middle value (median) of `vdc1`, `vdc2`, `idc1`, `idc2` for rows 1328600 to 1329100, when nothing was wrong.
2. Do the same for rows 1330840 to 1331300.
3. Divide string 2 by string 1: voltage, current, then both multiplied.

We got power ratios of 0.993 and 0.870. Which changed more, voltage or current? What kind of fault does that?

## 2. Name two more (15 minutes)

Same steps for rows 1332930 to 1333400, then 1331720 to 1332200. One is a short across two panels and one is an unplugged string. Say which, and how you know, before you look at `r.f_nv`.

## 3. See the answer key a different way (20 minutes)

`d = pd.read_parquet("results/v6/data/ca_day_status.parquet")` has one row per California inverter per day. For device 12, look at August 26 to September 18, 2021. The ratio drops from about 1.01 to 0.84. An inverter there has six strings. What fraction is five of six?

This key comes from **current**. The detector is only shown **power**. Why does that matter?

## 4. Beat us (45 minutes)

Write your own one-line rule for exercise 1's fault. Try it on every hour with `f_nv == 0` and light above 600. How many false alarms? Our simple rule and both of our trained models found all 28 faults. If a simple rule does as well, which would you use, and why?

## 5. Argue with us (30 minutes)

Pick one, half a page:

- All 28 faults were on one string at one plant. How many independent faults is that?
- The ordinary alarm waits 15 minutes. Most trials ended after 10. Is it fair to say we beat it?
- What would convince you that this works at a site nobody has looked at?

## 6. Explain it without notes (10 minutes)

Tell someone outside the team why a shadow loss disappears on a cloudy day but a missing string does not. Write down their first question.

| Exercise | Who | Date | What you found |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |
| 6 | | | |
