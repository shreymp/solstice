# CloudProbe

A solar circuit falls behind its neighbors and an alert opens. A cloud arrives, everyone's output drops, and the circuit suddenly matches its neighbors again. The alert clears. Was the problem fixed, or did the cloud hide it?

CloudProbe checks whether a "recovered" reading could have shown the original loss at all. If not, it picks a later half hour that could, **before** looking at the circuit again. Then it shows the readings and says what the evidence supports. A person decides what to do.

It is a research prototype built on public recordings. It has not been used at a live site.

## Who made this

The code, analysis, documents and design here were built with **Claude Code, an AI coding agent**, working from a written plan. The protocol's "outside review" was also an AI model, not a person. [docs/AUTHORSHIP.md](docs/AUTHORSHIP.md) lists every tool and what the student team still has to do itself. [docs/BACKGROUND.md](docs/BACKGROUND.md) covers earlier work.

## Run it

You need Python 3.10 or newer. Nothing to install, no network, no account.

```bash
python3 serve.py
```

Open http://localhost:8765/. Files you load stay in the browser tab.

## Check it

Needs Node 20 or newer. No packages.

```bash
node --test tests/*.test.js
```

Recompute an exported record (add your CSV as a second argument if the record came from a file):

```bash
node tools/replay.mjs docs/example-case/record.json
```

`node tools/example.mjs` writes that example again and shows that changing later readings does not move the retest.

## v6: spot the defect (experimental)

One command replays six measured recordings, checks the app against the evaluator, and opens the page:

```bash
npm run demo:v6
```

One command rebuilds the v6 development benchmark, the reviewer's own files included, in a throwaway copy and compares it with the saved results:

```bash
npm run bench:v6
```

The first needs `uv sync`. The second also needs the raw data from "Rebuild the science" and `data/raw/v6/` (sources and checksums in `data/raw/v6/manifest.json`). Results, including the ones that went against us: [docs/V6_1_REPORT.md](docs/V6_1_REPORT.md). [docs/V6_1_MATRIX.md](docs/V6_1_MATRIX.md) lists every audit point, its fix and its test. It also says what is done, what is not, and what an outside audit made us correct on December 27, 2026. Before entering the challenge, read [docs/V6_1_SUBMISSION.md](docs/V6_1_SUBMISSION.md).

The short version: v6 found all 19 inferred string losses at one California farm with 22 false alarms. A properly built change detector did about as well, and the ordinary 10% alarm was about two hours faster but raised 1,462 false alarms. No trained model runs in the detector or the recovery watch. Nothing here is a blind test, a diagnosis or proof of a repair.

The original v6 build and its results are kept unchanged in `archive/v6.0/`, `results/v6/` and `app/data/v6/`. The corrected ones are in `results/v6_1/` and `app/data/v6_1/`.

## What is where

| Path | What it holds |
|---|---|
| `app/` | The whole app. Plain HTML, CSS and JavaScript. `src/lib/` has the decision logic, with no screen code |
| `science/` | Data preparation, training, scoring, exports. Python |
| `models/` | Trained models. `model_b_pooled` runs live in the app. `model_a_us_coarse` made the stored light estimates |
| `results/` | Scores and held-out predictions |
| `docs/` | Protocol, freeze log, findings, data register, model cards, guides, acceptance report |
| `tests/`, `tools/` | JavaScript checks and the record replay tool |

Start with [docs/FINDINGS.md](docs/FINDINGS.md) for results and [docs/ACCEPTANCE.md](docs/ACCEPTANCE.md) for what is and is not done.

## Rebuild the science

Needs [uv](https://docs.astral.sh/uv/), about 12 GB of disk and a network connection for the download. Every raw file has a recorded checksum.

```bash
uv sync
```

Then, from `science/`, in this order:

```text
../.venv/bin/python acquire.py nist 2107 9069 reunion 2105 9068    download
../.venv/bin/python acquire.py --verify                            compare checksums
../.venv/bin/python prep.py nist ca2107 reunion ga9069_dst         prepare tables
../.venv/bin/python model_a.py train | us | us_late                light model
../.venv/bin/python model_b.py build, then final                   expected-output model
../.venv/bin/python benchmark.py                                   retest policy, development sites
../.venv/bin/python sweep.py                                       sun-distance table (published numbers used rule version 2)
../.venv/bin/python heattrace.py ; trials.py ; events_minute.py  analyses
../.venv/bin/python events.py md_ground md_canopy ca_2107         five-minute event search
../.venv/bin/python score_external.py ga_9069                      the one Georgia score
../.venv/bin/python trips_external.py ga_9069                      the one Georgia decision test
../.venv/bin/python ablate.py ; manifest.py ; audit.py ; transitions.py ; pick_georgia.py ; shade_split.py
../.venv/bin/python fixed_range.py                                 learned against fixed range, about 20 minutes
../.venv/bin/python export_app.py cases|models|golden|samples|heat|evidence
```

Training Model B takes about 10 seconds on a 2024 laptop, and `ablate.py` confirms a refit matches the shipped file exactly. Scoring Georgia takes about 13 minutes. Peak memory in `ablate.py` was 3.3 GB. Rerunning a Georgia script repeats the published score. It does not make a second blind test. `results/case_candidates_ca.csv` came from a one-off query while picking cases; no script writes it.

## v5 recovery watch (experimental)

Open http://localhost:8765/#/v5. Start with `docs/V5_STUDY.md`. To rebuild the study, run these in order from the project folder. The sensitivity step takes about a minute and the rest take seconds. If `data/work/v4` is missing, first run `../.venv/bin/python v4_prepare.py ca_2107 ga_9069` from `science`. The last step checks that no earlier file changed.

```bash
cd science
../.venv/bin/python v5_audit.py
node ../tools/v5_benchmark.mjs ca_2107
node ../tools/v5_benchmark.mjs ga_9069
../.venv/bin/python v5_score.py
../.venv/bin/python v5_partial.py prepare
node ../tools/v5_partial.mjs
../.venv/bin/python v5_partial.py score
../.venv/bin/python v5_incidents.py
../.venv/bin/python v5_queue.py
../.venv/bin/python v5_sensitivity.py
node ../tools/v5_export.mjs
../.venv/bin/python v5_export.py
../.venv/bin/python v5_manifest.py
```

## Two newest pages (experimental)

**Thermal photo** (`#/thermal`). A small network trained on RaptorMaps InfraredSolarModules (MIT License, 20,000 photos of single modules) marks modules to inspect, and a fixed table joins that with the electrical evidence. Rebuild: unzip the dataset into `data/raw/thermal/x`, run `science/thermal_train.py` (its first lines give the command), then `node tools/thermal_check.mjs`. Not tested on whole-array photos or on paired electrical and thermal data.

**Performance trend** (`#/trend`). Follows each circuit against its neighbors for slow decline. Rebuild: `.venv/bin/python science/trend_export.py`, then `node tools/trend_check.mjs`. It gives no failure date, and it cannot see ageing that every circuit shares.
