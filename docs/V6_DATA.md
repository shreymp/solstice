# v6 data, labels and physics checks

> **Superseded on December 27, 2026 by v6.1.** An outside audit found errors in the code and wording below. Corrected numbers: [V6_1_REPORT.md](V6_1_REPORT.md). This page is kept as it was written, so the change can be seen. The full original build is in `archive/v6.0/`.

Everything here is development data. Checksums, addresses and licences for every file are in `results/v6/data/provenance.json`. The new files are also in `data/raw/v6/manifest.json`.

Rebuild, in this order:

```
.venv/bin/python science/v6/data_register.py      # episodes.json, ca_day_status.parquet
.venv/bin/python science/v6/data_provenance.py    # provenance.json, manifest.json
.venv/bin/python science/v6/physics_tests.py      # physics.json, about 5 minutes
.venv/bin/python science/v6/heat_trace.py         # heat.json, about 10 minutes
.venv/bin/python -m unittest tests/v6/test_data.py
```

## Sources

| Source | Devices | Sampling, clock | Missing | Labels | Evidence | Licence |
|---|---|---|---|---|---|---|
| PVDAQ 2107, California | 24 inverters | 5 min, Los Angeles | 0.2% of daylight | 53 string losses, 24 restorations | inferred from daily DC current | CC BY 4.0 |
| NIST ground, Maryland | 7 circuits | 1 min to 5, UTC-5 | 0.8% | 9 string losses, 3 winter dips | inferred from the same power channel, so circular | NIST public data |
| NIST carport, Maryland | 7 circuits | 1 min to 5, UTC-5 | 0.3% | 348 shadow alerts | documented building shadow, one building, one circuit | NIST public data |
| La Réunion | 2 inverters | 1 s to 5 min, UTC+4 | light 2%, power 19%, of 08:00 to 17:00 | 23 timed shading trials | controlled by the experimenters | CC BY 4.0 |
| PVDAQ 9069, Georgia | 40 inverters | 5 min, New York | 6.6% | 2 stops, 24 cloud edges | counterexamples | CC BY 4.0 |
| UTFPR, Curitiba, Brazil | 2 strings of 8 modules | 1 Hz, no clock in the file | none marked | 32 electrical trials | controlled by the experimenters | Apache 2.0 |
| TECNALIA, Bilbao | 5 modules | alternates 10 and 5 min, Spanish wall time | curve data in 49% of rows | 5 damaged modules, no onset | case studies | CC BY 4.0 |

## The register

`episodes.json` holds `meta`, `episodes`, `masks` and `cases`. `unit` counts from zero, as in `stream()`. The inverter number people use is in the id.

**California.** The frozen helper finds 42 losses of one string in six, each after three healthy days. We added 11 longer runs at two or three strings lost. The 53 pieces make 45 outages.
- Loss records, `split`: 25 outages on 13 inverters end before the cut, and 19 outages on 14 inverters start after it. One crosses the gap and is purged.
- A restoration record ends after 14 days of follow-up, or sooner if the healthy run did. `healthy_until` holds the full run. 15 are in `fit`, 8 in `score`, 1 purged.
- `outage` is the independent event. `block` is the shared end date: the 24 restorations fall on 15 dates, because several inverters are often fixed on one day.
- No restoration date does not mean the loss went on. `ended_by` says what the next week looked like.
- `ca_day_status.parquet` has 41,005 healthy device-days, 1,575 loss days and 10,172 unknown. 4,351 days sit at the five-in-six level, more than the 42 runs hold, so many unknown days are probably real losses that failed the entry rule.

**Maryland ground.** Four circuits lost strings in 2018, in seven steps. Circuit 7 also lost one for two weeks in 2016 and two months in 2017, and came back both times. With four of seven circuits down, the neighbour median is wrong for the healthy ones: they read about 8% high. "String loss" is itself a weak inference here: circuit 1's three steps equal 1.4, 0.6 and 1.1 strings.

**UTFPR.** These points differ from the first draft of the contract.
- Four of the ten open circuits were on **string 1**. The file does not say so. String 1's current drops to about 1% while string 2 carries on. For string 2 those are stretches with a dead reference, listed in `masks`.
- Day 0 is night only, so nine daylight days have no trials.
- String 1 is a fair reference in strong sun. The power ratio on normal rows is 0.977 to 1.000 (5th to 95th percentile) at 800 to 1000 W/m². At 600 to 800 it sits near 0.95. At 200 to 400 it falls to 0.25, which looks like shade nobody labelled.
- Label edges are clean to a few seconds, except the first resistance trial (725945), where voltage and current drift for about ten minutes, cause not recorded. In several others the change lands 10 to 18 seconds after the label.
- Rows go missing overnight without a mark, so the index is a row count. The paper's schedule runs from 11:30 to 13:00, and trial starts match it to about a minute.
- The paper gives no resistance value. Our estimate is below.

**Cases.** Electrical: `utfpr:series_resistance:11`, control starting at 1328570, median light 936 W/m² in both. Recovery: `ca:inv13:2021-08-30`, restored 15 September 2021, control 31 July to 15 August 2021 with all 16 days healthy.

## Physics checks

Brackets are 95% intervals, resampling whole days, inverters or weeks.

| Question | Result | Based on |
|---|---|---|
| Does added resistance cost power as current squared? | **Not settled.** Exponent 3.0 [1.1, 4.3], or 1.7 [0.8, 3.2] without the drifting first trial. Current only ran from 7.8 to 8.8 A | 12 trials, 7 days, 1 string |
| How large was the resistance? | Roughly 3.3 ohms from voltage [3.1, 3.4] or 4.0 from power [3.9, 4.1]. The two disagree, and the true value is not published. Power fell 12.2% [11.9, 12.5] | same |
| Does a short remove one or two modules of voltage? | Two: 2.00 [1.98, 2.02]. Current unchanged | 10 trials, 5 days, 1 string |
| Does an open string carry no current? | Yes, 1.3% or less. Which string was opened is read from that same current | 10 trials, 2 strings |
| Is a lost string the same share at every output? | Yes: 16.2% to 16.8% from 10% output up to the inverter's limit, 18.1% [17.3, 18.6] below 10% | 42 losses, 18 inverters |
| Does a building shadow need direct light? | Yes. At equal total light and sun position the loss is 22.5 points larger in direct light [19.1, 26.3]. Where no shadow falls: -0.7 [-2.5, 1.4] | 1 circuit, 1 building, 566 days |
| Same at La Réunion? | Moving shadow: 9.0 points larger [4.2, 12.7]. With nothing covered the gap is not zero but -2.9 [-3.5, -2.4]. Sun position not matched. Covered modules: no overlap in light, so no answer | 10 trials, 1 inverter |
| Does leakage cost more in dim light? | One damaged module (Photowatt) keeps 0.79 of its bright output per light when dim [0.78, 0.81]. The other four keep 1.00 to 1.08. Nobody measured its leakage | 1 module |

The California size is fixed by how the label is defined (80 to 87% of the others). The flatness is the finding.

### How often does a loss that is still there go quiet?

Ordinary alarm: 15 minutes at least 10% under the neighbours while they make 20% or more. The denominator is every daylight reading inside a labelled loss.

| Site | Quiet share, all daylight | Quiet share, neighbours above 20% | Episodes that never fired |
|---|---|---|---|
| California strings | 29.8% [27.2, 33.5] of 159,271 | 7.1% [5.5, 9.5] | 0 of 42 |
| Maryland carport shadow | 70.1% [68.1, 72.2] of 11,004 | 18.6% [15.9, 21.2] | one shadow, many days |
| La Réunion trials | 17.2% [11.8, 21.7] of 1,479 | 3.0% [1.2, 5.5] | 0 of 22 |
| Maryland ground strings (circular) | 90.5% [89.6, 91.6] of 136,709 | 84.6% [83.2, 86.3] | 1 of 9 |

- In California most quiet time is dim light, when the alarm is not allowed to fire. Every one of the 42 losses set it off. The label almost guarantees that, since it only admits losses of 13 to 20% and the alarm needs 10%. So this site cannot show losses the ordinary alarm never sees, and says nothing about smaller ones.
- After it fires and goes quiet in good light, it nearly always fires again: 1,368 of 1,378 spells in California.
- A lost string at the Maryland ground array is one in fourteen, about 7%. That is under a 10% rule, so a more sensitive method has room. Part of the quiet share comes from the neighbour median sinking as other circuits fail, and the label is circular.
- UTFPR trials are more than 10% low throughout, but 30 of 32 end before 15 minutes are up. The alarm is censored there, not slow.

### Mechanisms we cannot test

| Mechanism | Why |
|---|---|
| Soiling | No soiling sensor, wash record or rain label. If all neighbours get dirty together, a neighbour comparison cannot see it |
| Degradation | No dated case. UTFPR's "degradation" label is a resistor |
| Bypass diode | No dated failure with module voltage. On voltage a UTFPR short looks the same |
| Cracked cells | Seen only by imaging. TECNALIA names cracked modules without an onset or a healthy twin |
| Inverter faults | No work orders or fault codes at California or Georgia |
| Labelled shunt loss | The TECNALIA change has no date and no visible step. DS226 mixes shunt with series |

## TECNALIA: series and shunt experiment unavailable

JaSolar3 should show a lasting drop of 8.9 points in bright fill factor (11.5% of output) with 400 milliohms in series. With 165 ohms across it, dim fill factor should drop 17.7 points (about 21% of output at 100 W/m²). Against the other four modules, the largest week-to-week steps are:

| | Fill factor | Output per light |
|---|---|---|
| Bright, above 600 W/m² | 0.5 points | 1.7% |
| Dim, 60 to 150 W/m² | 0.7 points | 3.2% |

No lasting change of the expected size appears, so there is no window to label. Single days do fall low in dim light (4 February 2025: 43% under usual). They do not persist. On 22 April 2025 one evening curve fell to a fill factor of 51, but the missing power grew with light, from about 4 W to 28 W. A 165 ohm leak would cost a steady 6 to 7 W, so shade is likelier. A change lasting only a few days could still be missed.

The file also has problems of its own. The healthy reference module is absent. The metadata says "JASolar" with no number. It puts the weather station in Bogotá and ends the record in November 2024, when it runs to July 2025. The light columns are the same copy in all five files. About 29% of rows (15,133 of 51,921 for JaSolar3) repeat the previous reading exactly, often all night with light still above zero. We drop them.

## HeatTrace: keep it out of decisions

- **Direction.** At equal light, temperature, sun angle and light trend, output per unit of light is 0.3 to 0.9% higher while warming. Five of seven circuits exclude zero. The sensors sit behind the panels and lag, which could explain it.
- **Not a signature of a circuit.** Against its neighbours the effect is -0.8 to +0.3%: three circuits negative, four unclear. With looser matching the sign flips. The strictest match keeps about 1,600 of 50,000 intervals.
- **Prediction.** Thermal history cuts the 2017 error by 1.6 to 5.5%, from about 1.5% of output to 1.45%. Circuit 2's interval includes zero.
- **Finding losses.** It adds 0.000 to 0.002 to a detection score (AUC) already between 0.949 and 0.982 on four circuits. On UTFPR, power alone already separates trials perfectly at strong light, so nothing can be added. Thermal history alone scores 0.55, near chance.
- **Damage.** Circuits that lost strings show no clear warming effect afterwards.
- **TECNALIA.** Only 59 to 163 matched intervals per module, too few to say anything.

The seven circuits share one sky and four temperature sensors. This is one site, not seven.

## Data we looked for and turned down

| Source | Decision |
|---|---|
| PV-Fault-DS226 v2, Cameroon (Zenodo 24610147) | Downloaded, not used for labels. It has real breakers and resistors, light and temperature. But both label files are rules applied to the same voltage, current and light, and the authors kept no timed record of what they did |
| GPVS-Faults (Mendeley n76t439f65) | No light or temperature column. Onset is only "halfway". The host also returned HTTP 403, so no file was checked |
| Leakage-aware benchmark (Zenodo 23646443) | Not opened. It contains series derived from six PVDAQ systems it does not name in the record, which could include our sealed sites. Its field faults are injected |
| Mendeley rhg57sfpgs | No description. The host returned an error page instead of the archive |
| Zenodo 16694220 | Not assessed. The record page did not return readable data |
| Simulated, image-only, monthly or arc-fault sets | Listed with reasons in `provenance.json` |

PVDAQ 1202 and 1203 stay sealed. UTFPR is still the only source we found with real, documented electrical faults, light, temperature and a healthy string alongside.
