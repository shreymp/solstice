# CloudProbe v5: exercises for the team

**No student has done these yet.** Write down who did each one, when, and what they found. Your own words count more than matching our numbers.

## 1. Follow one alert by hand (30 minutes)

Open `app/data/v5/cases/march.json`. `y` is the inverter, `P` holds its neighbors, `t0` is the first time in Unix seconds, and each step is 300 seconds.

1. Find the reading at `now`.
2. Find the next three readings in a row under 0.02 while the middle neighbor is above 0.30.
3. What time is that in California? Compare with the app.

## 2. Rebuild one number (45 minutes)

Without our scripts, count how many of the 434 alerts the five-day watch closed, and how many stopped again. Start from `results/v5/decisions_ca_2107.json` (method `W5`) and `results/v4/episodes_labeled_ca.csv` (`block` is `test`). We got 105 and 32.

## 3. Break something (30 minutes)

Copy the project first. In the copy, change `stopRun` from 3 to 2 in `app/src/v5/engine.js` and run `node --test tests/v5.test.js`. Which tests fail? Why does each one care?

## 4. Argue with us (30 minutes)

Pick one and write half a page:

- Is a five-day watch better than version 4, or only slower?
- Should inverters 6 and 7 count as much as they do?
- What would change your mind about the learned range?

## 5. Explain it without notes (10 minutes)

Tell someone outside the team why a cloud can hide a shadow and why a good test cannot rule out a random stop. Write down their first question.

## Notes

| Exercise | Who | Date | What you found |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |
