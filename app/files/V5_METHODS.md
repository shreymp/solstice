# CloudProbe v5: methods

Definitions, settings and questions were written in `V5_PROTOCOL.md` before any v5 variant was scored (SHA-256 `b53f37542c0ca5a8…`, 2026-12-23T23:40:36+00:00). The same agent wrote the protocol, the code and the hash.

## Words

| Word | Meaning |
|---|---|
| Stop | Three five-minute readings in a row under 2% of rating while the median neighbor makes at least 30%. Dated at the end of the third |
| Seemed to clear | 30 minutes at half its neighbors' output or more. This can happen under cloud. The watch starts here |
| Clear return | 30 minutes at 80% of neighbors or more while they make at least 30% |
| Continuing outage | Low again before a clear return. Same episode |
| New stop | A stop after a clear return |
| Later repeat | A stop confirmed after the decision, within seven days |
| Quiet | No such stop, with at least 24 strong-light readings and 80% of them read |
| Unknown | Neither can be said. Never counted as quiet |

## The watch

`app/src/v5/engine.js` walks forward one reading at a time. At a decision it has read earlier readings and nothing else. It gives one of three answers:

- **Close:** ready for a person to close.
- **Hold:** keep open, with the reason.
- **Wait:** seven days passed without enough evidence.

Every method passes through the same gate:

1. A stop confirmed at or before the decision means hold. The watch does not restart by itself.
2. A clear return must be complete.
3. If the last reading was near zero, wait.
4. At least 80% of strong-light readings must be present.
5. A fair retest that reads low means hold, even after two passes.

## The adopted rule

| Original loss | Rule | Learned part |
|---|---|---|
| Full stop | Five days without a stop, then three normal readings | None |
| Partial loss | Two fair retests on two days (frozen policy version 3) | Model B's range, and Model A's light estimate where there is one |

The two rules were chosen under the protocol. **Joining them by loss type was decided after seeing the results.** It needs a new site.

## What the engine reuses

It calls the frozen selector and verdict (`app/src/lib/policy.js`, `decide.js`) and the v4 series code without changing them. With the stop check off it gives v4's closes exactly: 17 methods, 1,910 episodes, no differences.

## Settings that were tried

- **Plain watch:** 0 to 6 days.
- **Matching:** v4's 12 settings.
- **Four checks:** fixed ±0.05, ±0.10, ±0.15, ±0.20, and the learned range.
- **Added to a retest:** nothing, 1 to 3 more days, or 60 to 900 minutes of exposure on two or more days.
- **History hold:** 1, 3 or 5 returned stops in 30 days.

Each family's setting is the one with the most quiet closes on earlier data whose repeats stay within a budget. The budget is what v4's matcher with the stop check let through on the same earlier data.

**Exposure** counts five-minute readings after clearing when neighbors work as hard as in the first three readings of the original stop. Those times are picked from neighbors only. A reading earns credit if the inverter was read and made at least 80% of them.

## Reviewing in order

Stops per bright hour is the number of returned stops in 90 days, divided by hours when neighbors made at least 30% and the inverter was read, times 100. It sets priority. It is not a probability.

The learned model that lost was an L2 logistic regression on nine history features, with no inverter or site names. Its saved coefficients rebuild its scores exactly, which the script checks.

## Where things are

| File | Does |
|---|---|
| `science/v5_audit.py` | Repeats the v4 audit without v4's functions |
| `app/src/v5/engine.js`, `methods.js` | The watch and the methods, used by both app and study |
| `tools/v5_benchmark.mjs` | Runs them on every episode. Reads no outcome |
| `science/v5_score.py` | Finds stops again, labels, chooses settings, compares |
| `science/v5_partial.py`, `tools/v5_partial.mjs` | Maryland shadows, California strings |
| `science/v5_incidents.py` | Shared stops, voltage, revenue meter |
| `science/v5_queue.py` | Review order and the learned ranking |
| `science/v5_sensitivity.py` | Other definitions, wider yardstick, Georgia |
| `tools/v5_export.mjs`, `science/v5_export.py` | Files the app opens |
| `tools/v5_replay.mjs` | Rebuilds an exported v5 record |

## Where we departed from the protocol

`V5_PROTOCOL.md` was not edited after it was hashed. These are the differences.

| Change | Why | When |
|---|---|---|
| The adopted rule splits by loss type | The proposal failed question 1 for stops, and the stop watch failed on shadows | After seeing results |
| The review-order table shown in the study and app uses the five-day watch | It became the adopted rule. The bases named in the protocol are in `results/v5/queue.json` | After seeing results |
| "Caught" was added for shadows | Every retest method closed none, so closes alone could not separate them | After seeing results |
| More rivals on shadows: ±0.02, ±0.03, ±0.10, matching, a California-only model, a watch for any 10% loss | The first rivals were too weak | After seeing results |
| Comparison at equal close counts, and the watch without its stop check | Our own review asked for them | After seeing results |
| Same-day test for shared stops | The first test did not rule out bad days | After seeing results |

**The five-day watch was not a fresh discovery.** An exploratory run before the protocol had already shown about 73 quiet and 33 repeat for it on these same alerts. The protocol says so and names the watch as the control to beat. The wider yardstick uses the larger of the nearby median and the sixth-brightest other inverter.
