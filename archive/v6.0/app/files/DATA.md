# Data register

All measurements are public. Every file, address, size, retrieval date and SHA-256 is in `data/raw_manifest.json` (54 files). Dates, counts and splits are in `results/split_manifest.json`.

## Used

| Site | Type | Cadence | Period and size | Role | License |
|---|---|---|---|---|---|
| NIST Ground Array, Gaithersburg, Maryland | Ground mount, 20° fixed, 7 circuits (DC) | 1 minute, averaged to 5 | 2015 to 2018, 1,461 days, 1.35 M daytime circuit readings | Model B train, tune, calibrate, test. Model A 2015-16 train, 2017 calibrate, 2018 test. HeatTrace | NIST public data, doi.org/10.18434/M3S67G |
| NIST Canopy Array, same campus | Carport, panels tilted east and west, 7 circuits (DC) | 1 minute, averaged to 5 | 2015 to 2018, 1,461 days, 1.36 M | Never trains Model B. Retest policy: 2017-18 development, 2015-16 one confirmation run | as above |
| NIST weather station 2 | Beam and diffuse light instruments | 1 minute | 2015 to 2018 | Answer key for Model A | as above |
| PVDAQ 2107, Arbuckle, California | Ground mount, fixed, 24 inverters (AC) | 5 minutes | Nov 2017 to Nov 2023, 2,192 days, 7.0 M | Model B and retest policy development | CC BY 4.0 |
| **PVDAQ 9069, Social Circle, Georgia** | Ground mount, 20° fixed, 40 inverters (AC) | 5 minutes | Feb 2016 to Nov 2023, 2,675 days, 14.3 M | **Held out. One frozen score** | CC BY 4.0 |
| University of La Réunion (outside the U.S.) | Two rooftop inverters, tilted total and diffuse sensors, timed shading trials | 1 second, averaged to 1 and 5 minutes | Oct 2021 to Jan 2023 | Model A train, tune, calibrate, test. Shading trials kept out of all fitting | CC BY 4.0, doi.org/10.5281/zenodo.7828879 |

Three U.S. states. La Réunion and NIST weather data never count toward that total.

## Turned down

| Source | Why |
|---|---|
| PVDAQ 2105, Maui, Hawaii | Eleven inverters on roofs that face different ways. Four of 11 shift by more than 10% against the rest between morning and afternoon, one by 23%. Its light channel is stamped in UTC and looks satellite-modeled. No fair neighbors, no independent light |
| PVDAQ 9068, Kersey, Colorado | Two inverters on moving trackers. The eight power channels agree to two decimals because they are parts of the same two machines |
| PVDAQ 7333, California | Optional in the plan. Not downloaded: same state as an accepted site and trackers, so it adds neither a state nor a fair fixed-tilt test |
| TECNALIA fault data | Individual modules on a tracer, not circuits running side by side |
| NIST Roof Array | Downloaded, not used. Same campus as two accepted arrays, so it would not add independent evidence |

`results/site_audit.json` holds the Hawaii and Colorado checks.

## What each site can support

| | Light type measured | Expected output | Warming and cooling | Known faults | Confirmed repairs |
|---|---|---|---|---|---|
| Maryland ground | yes | trained, tested | yes | four string losses, inferred from readings | none |
| Maryland carport | yes | never trained on | no panel temperature | building shadow, documented by NIST | none |
| California | no | trained, tested | no | string losses, inferred, seen on a separate DC current channel | none |
| Georgia | no | tested once | no | whole-inverter stops, inferred | none |
| La Réunion | yes | not used | no | timed shading trials | trials with a known end |

No site has service records. Nothing here can show that a repair happened.

## Preparation choices that matter

- **Clocks.** All math is in UTC. NIST is fixed standard time (checked against the sun, center of day within minutes). Georgia's file turned out to be wall-clock time: a fixed-offset reading was 55 minutes off from March to October. The rule for that case was written before the check, and the file was reread as America/New_York.
- **Scaling.** NIST circuits have different sizes. We scale by the string counts in NIST TN 1896 (they add to the published 86 and 96). Georgia's published strings per inverter disagree with its channel count, so capacity follows channels, which match the published module total to 0.1%.
- **Tilt.** The carport's circuits face different ways. We correct each with the site's own east and west light sensors and NIST's layout figure.
- **Missing is never zero.** Missing readings stay missing through every step. A five-minute average needs four real minutes.
- **Neighbors.** Up to eight circuits nearest by number, target excluded.
- **California and Georgia have no light split.** The app shows a brightness index there (neighbor output against a clear sky) and names it that. Its scale is one constant per site, the 95th percentile over the whole record, so a live system would need to set it from past data.
- **Splits** are whole days in date order with 7-day gaps: 60% train, 15% tune, 10% calibrate, 15% test.
