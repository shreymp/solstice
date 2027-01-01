# CloudProbe v6: screening independent sites

Rules written 2026-12-27T01:51Z, before any listing or metadata file was opened in v6. Metadata only: no time series is opened for any candidate. The team already knew from earlier versions that 1202 is in New Jersey and 1203 in Delaware.

## Rules fixed before looking

**A. Circuit comparison** (does the detector or the recovery watch work at another site?). All must be yes from metadata, documents or file listings:

| # | Rule |
|---|---|
| A1 | 4 or more like devices, each reported separately. 12 or more to be the main site |
| A2 | Same tilt and azimuth within 5 degrees, or orientation stated per device |
| A3 | Power every 15 minutes or finer |
| A4 | 15 months or more: 12 of history, then a scored period |
| A5 | Losses are shown by something other than the power being judged: a log, work orders, or a DC channel kept back for labels |
| A6 | Time zone stated, or checkable from the metadata |
| A7 | Public, free, with a license that allows reuse |
| A8 | Never used by this project |

**B. Module experiment** (can electrical readings tell one defect from another?):

| # | Rule |
|---|---|
| B1 | A documented defect or controlled change, with start and end times |
| B2 | A healthy reference recorded at the same time |
| B3 | Current and voltage at maximum power, not only full I-V curves |
| B4 | Irradiance and module temperature |
| B5 | 3 or more separate items per defect type, or it is a case study |
| B6 | Free, licensed, never used here |

"Unknown" counts as no until someone answers it. A5 is the rule most public sites fail.

---

## Results

Checked 2026-12-26. I read 1,860 PVDAQ metadata files (13 more would not download) and the pages of the other candidates. No time series was opened. For 1202 and 1203 only file names and sizes were listed. Links and rule-by-rule answers are in `results/v6/eval/site_screen.json`.

**No site passes every rule.** PVDAQ 1202 could be a small second site if two blanks are filled. 1203 is out.

### Circuit comparison

| Site | What the metadata says | Decision | Why |
|---|---|---|---|
| PVDAQ 1202, 6 Executive Campus | 6 string inverters (SMA SB8000W), 51.84 kW, one roof plane (tilt 10, azimuth 230), 2010-12-29 to 2020-07-26, 40 channels: AC power, DC power, DC current, DC voltage and temperature per inverter, plus plane-of-array light and a meter | **conditional** | The only one of the two reserved sites that could be used. A secondary site at most. Two blanks must be closed from documents first: reading step and strings per inverter |
| PVDAQ 1203, EJ DeSeta | 2 central inverters (100 kW each), 197 kW, 23 channels, error codes, no DC current channel. QA: wrong mounting config, under 10% daytime values | **rejected** | 2 devices: a neighbour comparison needs 4 |
| PVDAQ 1199, Hunt Valley | 7 inverters, tilt 20, 10.2 years, DC current per inverter, no plane-of-array light | **reserve** | Same contributor and channel layout as 1202. Could be pooled with it |
| PVDAQ 1200, BWI Hilton | 6 inverters, tilt 10, 9.8 years, DC current per inverter, about 17,000 rows per channel a year | **reserve** | As 1199, with more gaps |
| PVDAQ 1204, The Wharf | 9 inverters, tilt 5, 7.1 years, DC current per inverter | **rejected** | Failed the archive's own quality check |
| PVDAQ 1368, Heritage Park | 6 inverters, 7.2 years, DC current per inverter, no tilt or azimuth given | **rejected** | Orientation is blank |
| PVDAQ 1369, Police Station | 9 inverters, 7.2 years. QA: wrong mounting config identified | **rejected** | Orientation is blank and flagged wrong |
| PVDAQ 7333 and 7334, Shine On | 205 MW on trackers, over 4,000 channels | **rejected** | Trackers, and it failed the archive's quality check |
| PVDAQ New Orleans homes, PVDB and pvoutput groups | Homes with 4 channels; module-level units without location or tilt, 3 years or less; pvoutput entries with 2 channels | **rejected** | No comparable neighbours, no orientation, or no separate channel for labels |
| PVDAQ 2107, 9068, 9069, 2105 and NIST 4901 to 4903 | - | **rejected** | Already used by this project |
| Zenodo 11518305 and 11518306, PID plants | Monthly production and string open-circuit voltage | **rejected** | Monthly |
| Mendeley 9fdvyjrf67 | 8 string inverters, 30 minute readings, April to June 2025, status codes | **rejected** | 30 minutes, 3 months |

### Module experiment

| Site | What the page says | Decision | Why |
|---|---|---|---|
| Mendeley g6m3pbh5kw, PPGEN-SILVA2020 | One string of 6 panels: each shaded in part or whole, or shorted, plus arcs. V, I, light, air temperature. 100 ms bursts over 21 days | **case study only** | No module temperature and no parallel reference. Next choice if a second electrical case is wanted |
| Mendeley r259wjxhhx | Simulated current-voltage curves | **rejected** | Not measurements |
| UTFPR, La Réunion, TECNALIA | - | **rejected** | Already used by this project |

### What 1202 could and could not show

- **Could:** whether the frozen rule's false alarm rate holds on another owner's roof in another climate.
- **Could not:** a clear win. With 6 inverters, at least 3 must differ in the same direction before the interval can exclude zero. California's 0.33 losses per inverter-year would give about 17 losses in 8.6 scored years, if the gaps allow it and strings fail as often there.
- **Fill in first, from documents:** the reading step (the runner refuses anything but 5 minutes) and strings per inverter (it sets the label, and must be 2 to 9, because the shipped rule cannot see a loss under 9.8%). The archive's page states CC BY 4.0 "unless otherwise noted" (https://data.openei.org/submissions/4568).
- **Label weakness:** DC current comes from the same inverter as the power being judged. A logger fault can hit both.
- 1202, 1199 and 1200 carry the same contributor name (Distributed Sun) and the same channel layout, so together they are still one kind of site.

### What to ask for instead

One operator with 12 or more like inverters, 5 minute AC power, string or DC current, and **dated work orders**. No public PVDAQ metadata file mentions work orders. That is the evidence no open site here can give.
