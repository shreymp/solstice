# Five broken links in the app's copy of the v5 plan

`app/files/V5_IMPROVEMENT_PLAN.md` is an exact copy of `docs/V5_IMPROVEMENT_PLAN.md`. Its links were written for the `docs` folder. From `app/files`, the five links that start with `../` lead nowhere. Both files are frozen v5 history, so the text stays as it is and this note gives the targets. The copy in `docs` works.

| Line | Link as written | Where it leads from `app/files` | Right target from `app/files` |
|---|---|---|---|
| 11 | `../science/v4_analyze.py#L71` | `app/science/...`, does not exist | [science/v4_analyze.py, line 71](../science/v4_analyze.py#L71) is `../../science/v4_analyze.py#L71` |
| 11 | `../app/src/lib/decide.js` | `app/app/src/...`, does not exist | [app/src/lib/decide.js](../app/src/lib/decide.js) is `../src/lib/decide.js` |
| 35 | `../science/v4_episodes.py` | `app/science/...`, does not exist | [science/v4_episodes.py](../science/v4_episodes.py) is `../../science/v4_episodes.py` |
| 58 | `../science/v4_analyze.py#L187` | `app/science/...`, does not exist | [science/v4_analyze.py, line 187](../science/v4_analyze.py#L187) is `../../science/v4_analyze.py#L187` |
| 76 | `../results/v4/decisions_ca_2107.json` | `app/results/...`, does not exist | [results/v4/decisions_ca_2107.json](../results/v4/decisions_ca_2107.json) is `../../results/v4/decisions_ca_2107.json` |

The links to `V4_SITE_PROTOCOL.md` (lines 69 and 72) and `V4_USER_TEST_CHECKLIST.md` (line 83) work in both places.

The app serves only the `app` folder. On the page, the four targets outside it (`science` and `results`) cannot open even with the right path. Open them in the project folder.
