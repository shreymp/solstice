# CloudProbe — A Natural Experiment Engine for Solar Infrastructure

**Standalone coding brief for the Presidential SI Challenge, Trailblazer Track**

Start in an empty project with this document as the only handoff. Build the application, interface, data preparation, models, analysis, sample cases, tests and documentation from scratch. Standard open-source libraries and the public measurement sources below are welcome. The finished repository must stand on its own, with no dependencies on other projects, private directories, precomputed conclusions, previously trained models or existing app screens.

You own the architecture, design choices and implementation sequence. Deliver a working product and the evidence needed to judge it. Keep the core experience usable without an account, paid services, a GPU, a network connection during playback or new monitoring hardware.

## What the coding agent must deliver

**The release is a multi-site application with a reproducible SI training pipeline.** A single-location replay, a collection of static charts or a rules-only prototype cannot count as the completed build.

| Outcome | Required evidence |
| --- | --- |
| Geographic coverage | Independently verified case data from at least three U.S. installations in three different states, including at least two outside Maryland. If Maryland is unavailable, use three other states. Show at least one counterexample and one inconclusive case across the collection. |
| SI training | Fit and evaluate two new models from primary measurements. One estimates sunlight composition. The other learns expected electrical performance and uncertainty across sites. Deliver actual trained artifacts and reproducible training code. |
| Unseen-site evaluation | At least one U.S. installation with compatible measurements is completely unseen during training and tuning. Show its results alongside the simplest credible alternatives. |
| Useful decisions | Demonstrate how the learned estimates affect retest selection, including a case where the system should withhold judgment. Keep repair claims gated by independent outcomes. |
| Honest scope | If a required source, training run or external test is blocked, deliver the working subset and mark the exact requirement incomplete. Do not substitute mock scores, different sites from the same campus or a simulation for any measured-data requirement. |

## 1. The product

**Could a solar panel look healthy while a defect is still there?**

Imagine a solar farm operator receives an underperformance alert. Thirty minutes later, the affected circuit is producing as much as its neighbors again. A cloud passed overhead. Did the circuit recover, or did its neighbors simply lose more power?

Build a read-only investigation tool that lets an operator decide whether a cleared alert deserves another look. The important question is whether the original problem would have been **visible under the conditions that followed**. A person retains authority over the maintenance decision.

The larger research question is whether artificial intelligence can use naturally occurring changes in sunlight and temperature to extract diagnostic information that ordinarily requires specialized equipment or deliberate testing.

Three capabilities belong in the product.

1. **CloudProbe** finds useful changes in sunlight from comparable circuits’ power histories.
2. **HeatTrace** asks whether the same equipment behaves differently while warming and cooling at comparable temperatures and light levels.
3. **SI-driven experimental selection** chooses observations that help distinguish competing physical explanations. It should explain what makes a comparison useful and when there is too little evidence.

The first release focuses on recovery verification. Root-cause diagnosis, equipment control, dispatch, automatic ticket closure and safety certification are outside scope. A circuit-level measurement supports a circuit-level observation. Avoid conclusions about individual modules without module-level evidence.

## 2. The experience that must work first

The first screen is an investigation. Within ten seconds a visitor should understand the decision. Within one minute they should be able to reveal a surprising result and explain it in their own words.

### The opening scene

Open a real, clearly labeled historical case, paused at the point of apparent recovery. A possible headline is **“Would you close this alert?”** Show the suspect circuit’s output relative to its neighbors alongside its actual power. If the first rises while the second falls, make that tension obvious. Give the user one prominent action, **“Reveal what happened next.”**

One candidate for the opening is the NIST Canopy array in Maryland, Circuit 1, March 9, 2018, around 16:09–16:21, fixed UTC−05. Try a pause at 16:15 and a six-minute reveal. This is a search lead. Rank candidates across all eligible U.S. sites for clarity of the physical observation and quality of evidence. Independently establish what happened from original readings. Confirm time convention, site, channel mapping and normalization. The data determine the numbers, wording and conclusion.

If that interval is unavailable or fails verification, find another recorded case using a documented search across a defined sample. Disclose the selection rule, how many intervals were eligible and how often the pattern occurred. Show a counterexample. If measured data are unavailable, keep a clearly labeled simulation available for interaction development and mark the real-data demonstration incomplete.

**Required behavior**

- Align the relative-output, actual-power and sunlight traces on one time axis. Use direct labels, clear units and a shared cursor. Display a measured sunlight channel only when present. Distinguish any inferred quantity visually and in text.
- Before the reveal, conceal future values from the chart, table, tooltips, accessible descriptions, status text and export. Keep axis limits stable through the reveal without signaling the result.
- After the reveal, explain in plain language which reading changed, why the ratio changed and what remains unknown. A reversal alone cannot establish a fault or repair.
- Support pause, step by minute, scrub, reveal and restart. Preserve the user's place when they open an explanation. Provide a keyboard-accessible table backed by the same observations.
- Include another measured case with a different outcome and a case where the available evidence is too weak. Let users return to the opening scene in one action.

### A national case collection

Provide a compact site switcher and a **Compare sites** view accessible directly from the investigation. Make the geography useful. Show state, installation type, local time, sampling interval, measured channels, available analyses and whether the site was used for training, tuning or independent testing. For slower measurements, show an event spanning enough native samples and retain the actual time axis.

Let the audience compare two measured sites side by side, including one outside Maryland. Align by elapsed time around each event, preserve local timestamps, and show each system against its own peers. Allow switching between the simple method and SI on the same case. Make any difference in selected interval, wait time, uncertainty or outcome visible. Never imply that two remote sites shared a cloud or provide each other’s real-time reference.

Include a plain-language **How we trained it** view with links to the actual split manifest, sample counts, input features, withheld information, model version and per-site results. A judge should be able to ask “Did it work somewhere it had never seen?” and see the answer in two interactions.

## 3. Make the design exceptional

Use both **[Impeccable](https://github.com/pbakaus/impeccable)** (`impeccable`) and **[UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill)** (`ui-ux-pro-max`). Resolve the skills in the build environment or obtain their official distributions. Read and apply their current instructions during design and again when reviewing the rendered application.

| Design responsibility | Required outcome |
| --- | --- |
| Impeccable | Explore two materially different opening compositions. Choose the one that makes the decision clearest. Refine art direction, visual hierarchy, copy, motion and the final details using a rendered-screen critique. |
| UI UX Pro Max | Establish coherent typography, spacing, color, interaction states, accessible charts and responsive behavior. Inspect every essential workflow on desktop and narrow screens. |
| Both | Document the chosen direction and specific before-and-after improvements. If a skill cannot be loaded, continue the build, name the exact limitation and leave that review incomplete. |

### Art direction

Aim for a precise scientific instrument with the clarity of an editorial data graphic. Give the interface one visual signature that grows out of the science. For example, a single time cursor crossing all three traces could make the apparent recovery legible in one glance. Let the observations supply the drama.

- Lead with a generous chart and a short, confident question. Keep site, time and measurement context quiet but legible. Place explanations next to the values they explain. Make methods easy to inspect without crowding the opening.
- Consider warm paper, deep ink, solar amber and a cooler comparison color. Pair an expressive heading style with readable body text and tabular figures. Use a consistent icon family and locally available fonts. Color must never carry meaning by itself.
- Design the blank, loading, invalid, selected, revealed, missing-data and export states as carefully as the primary view. Maintain orientation through changes of state. Every visible control must do real work.
- Avoid a generic dashboard of equal-sized cards, a marketing splash screen, glowing gradients, excessive badges, stock AI artwork, fake activity, unexplained confidence meters and decorative charts. Remove any element that competes with the operator’s decision.
- The decision, chart and primary action should be visible together at 1440×900 and 1280×720. At 390×844 and 360 px wide, prioritize readable evidence, stacked synchronized plots and touch targets around 44 px. Avoid horizontal page overflow.
- Target WCAG 2.2 AA. Include keyboard-only operation, visible focus, meaningful screen-reader announcements, reduced motion, contrast, 200% zoom and an equivalent to every hover or drag action.

## 4. Investigation and decision outputs

### Analyze an authorized CSV

An operator can open a file, confirm mappings and units, inspect quality, choose one suspect circuit and comparable peers, select an alert window, find a retest and export the finding. Supply a downloadable template, a valid example and a deliberately flawed example. Handle a second file without mixing case state.

Require timestamps with a known zone, circuit identifiers, power with declared units and a known cadence. Support synchronized one-minute and five-minute series. Support fifteen-minute observations for slower analyses and retain sub-minute variation where available. Obtain trusted capacities or a documented reference period for scaling. Accept optional module and ambient temperatures, irradiance, wind, voltage, current and solar geometry. Show which fields influenced the outcome.

Identify missing intervals, duplicate timestamps, incompatible channels, unit mistakes, time shifts, near-zero output and weak references. Flag clipping, curtailment and common disturbances when the data support those checks. Explain what cannot be checked. Never silently replace gaps with zeros or connect missing intervals with a fabricated trace.

### Select a fair retest before revealing the result

Use the alert interval to characterize the original deficit. For later intervals, let only eligible peer and environmental features determine when to look. Freeze the choice, method, thresholds, exclusions and timestamps before showing subsequent target readings. Reserve independent scoring instruments and labels for evaluation. A missing target at the chosen time is a documented outcome, never a reason to quietly choose a better-looking interval.

Show why the chosen interval qualified, why an alternative failed, how long the analyst waited and which conditions were missing. Distinguish a retrospective search from what a chronological system could have known at that instant.

| Displayed outcome | Necessary evidence | Next action |
| --- | --- | --- |
| **Loss recurred** | A comparable test shows a sustained deficit outside the declared normal range. | Keep the case open and review the readings. |
| **Recovery unverified** | Relative performance improved but the available conditions cannot reliably expose the original loss. | Identify the missing condition and recommend a retest. |
| **Data insufficient** | Missing history, unreliable references or data quality prevent a fair comparison. | Explain the specific limitation and how to resolve it. |
| **Recovery supported** | Evaluation mode only. The deficit stays absent in repeated independent retests shown capable of exposing it. | Present for human review. Never certify a repair. |

A persistent loss that never cleared should be shown as ongoing, with no invented recovery episode. The normal operator experience must never automatically declare equipment repaired, silence alarms or delay required safety procedures.

### Leave an auditable record

Include a print-ready case summary and machine-readable export. Record the anonymized case ID, source, time zone, units, target and peer definitions, reference period, comparison times, selection rationale, quality flags, thresholds, method version, finding, limitations and next action. An independent reviewer with the same input must be able to reproduce the outcome. Keep private uploads in the session, allow complete reset and send no data or analytics off device.

## 5. Build the evidence independently

Start from primary data. For each source record the persistent link, release, retrieval date, file identifiers, checksum, license, units, clock convention, channel dictionary, filters and transformations. Keep raw files immutable and produce compact, attributable case data for offline use. Where redistribution is restricted, provide retrieval and preparation instructions. Do not train on labels that are unavailable at decision time.

| Primary source | Purpose and limitations |
| --- | --- |
| [NIST campus photovoltaic measurements](https://doi.org/10.18434/M3S67G) and [data documentation](https://nvlpubs.nist.gov/nistpubs/jres/122/jres.122.040.pdf) | Reconstruct circuit power, reference irradiance and environmental histories. Verify coverage and comparability. Observed reversals are illustrative and carry no repair label. |
| [Université de La Réunion, release 3](https://doi.org/10.5281/zenodo.7828879) and [experiment description](https://doi.org/10.1016/j.dib.2022.108723) | Evaluate inferred sunlight composition with independently measured light. Study controlled shading separately. Object presence alone does not prove shadow contact at a given minute. |
| [TECNALIA photovoltaic failure dataset](https://zenodo.org/records/18306410) | Investigate whether known electrical abnormalities can become hard to observe. Reserve full current–voltage measurements for corroboration. A few modules cannot establish generalization. |
| [PVDAQ](https://doi.org/10.25984/1846021) | Examine transfer to additional U.S. installations where compatible measurements exist. Verify data quality and equipment layout independently. |

### U.S. acquisition and site assignments

Use the [OpenEI PVDAQ inventory](https://github.com/openEDI/documentation/blob/main/pvdaq.md), [DOE’s data release](https://www.energy.gov/cmei/systems/american-made-solar-data-bounty-prize) and [site comparison, slide 19](https://www.energy.gov/sites/default/files/2024-05/Data_Tools_Webina..._Comms_Final.pdf#page=19) to locate candidate systems. These are planning assignments, not verified ingestion results. Confirm the channels and effective cadence from the files before committing a site to an experiment.

| Installation | Reported cadence | Initial role | Qualification question |
| --- | --- | --- | --- |
| NIST, Maryland, Canopy and Ground | One-minute averages | Development and short cloud events | Are the subarray channels synchronized and scaled consistently? Treat both arrays as one campus for geographic validation. |
| PVDAQ 2107, California, fixed ground mount | 5 and 15 minutes | Second development site and slower retests | Are there separate, comparable power channels and sufficient overlapping data? |
| PVDAQ 9069, Georgia, fixed tilt | 5 minutes | Preferred untouched external test for the fixed-array model | Can we construct the same features and verify independent target power without fitting on the test site? |
| PVDAQ 9068, Colorado, single-axis tracking | 5 minutes | Test behavior on a different mounting type | Can tracker states and orientations be aligned? If unsupported, report rejection or use a dedicated tracker model. |
| PVDAQ 2105, Hawaii, multiple rooftops | 5 and 15 minutes | Test peer selection and abstention under mixed orientations | Are any circuits comparable? A correct refusal is useful evidence but cannot count as a fully scored site. |
| PVDAQ 7333, California, utility-scale tracking | 10 seconds | Optional rapid-transition experiment and aggregation study | Are selected channels accessible without retrieving the entire archive? Compare native, one-minute and five-minute results on the same intervals. |

**Minimum viable geography.** Aim first for Maryland, California and Georgia. Reserve the external site by metadata alone before looking at its performance. If it fails data eligibility, log the reason, use the predeclared next compatible site from a different state, and retain the failure in the coverage report. If additional sites are needed, screen other PVDAQ entries. Keep searching until the coverage goal is met or a concrete access or data-quality blocker remains. Never replace a site because its model score is disappointing.

**Eligibility audit.** Deliver a site register showing accepted and rejected sources, deployment type, periods, native and usable cadence, units, sensor coverage, orientation and inverter grouping, overlap, missingness and exclusion reasons. Include counts of valid days, independent episodes and circuits. Inspect metadata and a small permitted sample before downloading large archives. Count physical sites rather than array IDs, and keep any shared equipment or campus in the same split.

**Resolution rules.** Train a common five-minute model on compatible sites as the first cross-site experiment. Aggregate faster measurements with documented coverage and interval boundaries. Preserve native one-minute data for the rapid demonstration. Use a separate fifteen-minute analysis for slower records. Never upsample a slow feed to invent a cloud passage. For example, a 15-minute window at five-minute cadence contains just three samples. It cannot meet a 12-sample threshold. Use elapsed-time windows with sufficient genuine readings and report latency in minutes.

**Case selection.** Before final evaluation, specify a reproducible event search, such as a drop and rebound in unaffected peer output bracketed by adequate light. Include all eligible events in scoring. Choose a readable example, a miss and a weak comparison after scoring. Publish how many events were screened and keep selected demo clips out of tuning. The national view must show what was actually measured and which sites could not support the analysis.

## 6. Train the SI models from scratch

The main scientific question is whether a later observation would have exposed a continuing loss. Train two measurable intermediate models, then evaluate whether their combined evidence improves the operator’s decision. This avoids manufacturing a “repaired” label from the same power readings the system is trying to interpret.

### Model A — What kind of sunlight is reaching the array?

**Required training run.** Fit a regression model using time-aligned La Réunion measurements with independently measured diffuse and global light on the same tilted plane. Verify sensor geometry and timestamps. The target is the fraction of total light from the direct beam, `q = 1 − diffuse tilted irradiance / global tilted irradiance`. Exclude unreliable low-light intervals, bad sensor flags and impossible values, retaining counts and reasons. Never substitute global horizontal irradiance for the tilted quantity.

**Inputs at prediction time.** Use only an eligible reference circuit’s normalized power, trailing changes, ranges and variability over windows such as 1, 5 and 15 minutes, and solar geometry where available. Preserve within-minute features only if the raw cadence supports them. Exclude the suspect circuit’s later output, intervention labels, independent scoring instruments and future samples. Supply a separately trained coarse-feature version if that resolution will be supported.

**Comparisons.** Fit a boosted-tree regressor. Compare it with a solar-angle and normalized-power lookup, regularized regression and a simple recent-variability rule. Evaluate the value of fast measurements by removing them. Fit on eligible non-intervention periods and reserve the labeled obstruction periods for a separate mechanism check.

**Evidence.** Report mean absolute error in percentage points, bias, large errors and coverage by season and brightness. Also ask whether the model selects informative transitions better than the largest peer power swing at equal daily and fixed review budgets. Assess the chosen times against independent sensor readings only after selection. Report missed opportunities as well as hits.

**Scope.** This model learns light composition. A good score on one roof establishes no U.S. transfer. Test its predictions against equivalent independent light measurements wherever available. If such measurements are absent, disable unsupported light claims there and use Model B or reference matching. Do not call a peer-power dip a verified change in direct-light fraction.

### Model B — How much output would be expected under these conditions?

**Required multi-site training run.** On eligible development sites, learn to predict one circuit’s normalized power from other comparable circuits and the environment. Rotate the target among eligible circuits. Exclude it from peer summaries. The observed target power is the training label, hidden at prediction time. Independently verified healthy periods support an expected-healthy interpretation. Otherwise call the output a typical-performance estimate and document possible contamination by undetected losses.

**Features.** Start with contemporaneous peer median and spread, recent ramps and variability, solar position, known mounting type, cadence and available non-target environmental observations. Scale by trusted capacity or a separately documented past reference. Exclude site and equipment identifiers, future readings, post-service facts and target-derived statistics from the portable model. Use Model A estimates only where the light model is supported and produces out-of-sample predictions. Keep a variant that works without Model A.

**Training examples.** For each eligible timestamp and target, retain the timestamp, site, peer group, hardware context and split ID for audit. Store the predictor matrix separately from the target and scoring-only channels. Balance contributions by site and weather episode so a high-frequency utility plant cannot dominate the fit. Fit scalers, imputers, feature selection and model parameters using training data only. Never learn a site's normalization from its future.

**Models and controls.** Compare a robust peer median, time-of-day matching, peer-power and recent-variability matching, regularized regression and a gradient-boosted model. Fit a central estimate and uncertainty bounds, for example using quantile regression calibrated on a separate chronological block. Compare a pooled model with a site-specific model trained only on permitted past data.

**Output.** Show expected and observed power, uncertainty, coverage and the relative shortfall `1 − observed / expected` when the denominator is reliable. Separately show raw kW and the dimensionless peer ratio. Never divide by near-zero expected output. Evaluate normalized absolute error, bias, interval coverage and interval width for each site. An extremely wide interval cannot earn a good result merely by covering every observation.

**HeatTrace experiment.** Where module temperatures exist, test whether trailing temperature, heating or cooling direction, wind and lag improve held-out prediction beyond electrical inputs. Compare warming and cooling intervals matched for brightness and temperature. Report overlap, counts and errors. Keep suspect temperature out of the blind selection stage. If the thermal data are sparse or offer no gain, report that and disable unsupported conclusions. A thermal difference alone cannot diagnose a cracked cell.

### Retest decision — Would we have seen the original loss?

Use the alert period to establish the magnitude and context of the shortfall. Build a transparent policy that first checks signal quality and comparability, then evaluates whether the model’s uncertainty is small enough to distinguish a loss of that size. Select the first sufficiently informative window chronologically. Commit the times before revealing the suspect’s readings. Distinguish the opportunity to detect a loss from proof that it is gone.

For example, if a 20% deficit triggered the alert, compare a typical-output range with the output expected under a continuing 20% reduction. Overlap suggests a weak test. Treat the constant reduction as a **sensitivity scenario**. Shading, resistance and thermal effects may change with conditions. Test these separately where physical interventions allow. If credible explanations remain hidden, keep recovery unverified.

**Conditional third model.** Only train a defect-visibility classifier when independently known persistent episodes cover multiple devices and conditions with adequate positive and negative examples. Its label asks whether a frozen detection rule exposed the documented continuing condition in a given interval. Estimate this from pre-reveal features. Compare empirical frequencies, logistic regression and calibrated boosted trees. Report calibration, Brier score, sensitivity and specificity by defect and site. Do not pool incompatible defects to inflate the sample. When labels are insufficient, ship the transparent policy and state that no validated defect probability is available.

## 7. Validate, package and serve the models

### What the models may see

| Evaluation | Allowed information | What must stay hidden |
| --- | --- | --- |
| Future dates at known sites | Earlier development periods and approved reference history | Later whole days, overlapping windows, future service information |
| First use at an unseen site | Frozen model, published metadata, device capacities and available peer observations | All target-site fitting, local target calibration and test labels |
| Local calibration study | A predefined earlier block at the new site for scale or uncertainty calibration | Subsequent evaluation period. Report separately from first-use results. |
| Retest selection | Original alert, allowed peers, available environmental inputs and frozen models | Later target readings, withheld sensors, fault or repair labels and outcomes |

**Partition before fitting.** Group by physical site first. Within development sites use chronological train, tuning, calibration and final-test periods. A starting allocation is 60%, 15%, 10% and 15% of eligible days. Adjust for seasons and independent-event counts before inspecting results. Keep all circuits sharing a weather event together. Purge samples whose feature history, event or follow-up window overlaps another split. Reserve the external site for one frozen evaluation. Changing the model after viewing those results turns that site into development data.

**Separate transfer claims.** Publish a matrix with one row per installation and columns for measured light labels, expected-power prediction, thermal comparison, independent defect labels and verified repair outcomes. Indicate which tasks each site can support. Multi-state performance prediction does not establish multi-state sunlight accuracy or recovery verification. An unseen-site score must identify the exact task tested.

**Training budget.** Start with a reproducible CPU pipeline using Python, columnar data and scikit-learn or equivalent. Read only needed channels and date ranges. Use deterministic seeds, bounded tuning and early stopping on development data. Record runtime, peak memory, sample counts and versions. Use the available 48 GB machines efficiently. Spend GPU credits only if a more complex model has a clear hypothesis and the same evaluation protocol. Keep fitting separate from the static demo.

**Decision benchmark.** Compare immediate acceptance after clearing, fixed waiting, a bright-light rule, simple matching, Model B alone and the combined method where supported. Use identical episodes, eligibility rules, review budgets and observation horizons. Start with a seven-day horizon, peer power within 10% of the original level, similar sun position and two independent qualifying days for experimental recovery support. For one-minute inputs, try 12 valid samples in a 15-minute block. Adapt minimum durations to coarser measurements. Freeze thresholds before final evaluation and include sensitivity results.

**Measure real benefit.** On independently labeled episodes report false reassurance among continuing faults, time to recognize restored cases, proportion left unresolved, coverage, review burden and sample counts. Compare methods at matched coverage and similar delay. Report each site, an unweighted average across sites, and the weakest site. Use paired uncertainty estimates grouped by independent episodes or days. With few sites, describe site-specific findings and avoid national performance estimates. Keep simulations, timed obstructions, electrical interventions and verified field repairs separate.

**Promotion rule.** A trained artifact is mandatory. Production use depends on evidence. Freeze the minimum useful improvement and acceptable delay and coverage limits before scoring. Prefer the simpler method when the gain is uncertain, a new installation falls outside training support, or gains come from avoiding decisions. Without repair labels, report only intermediate accuracy and experimental decisions. No model may certify repairs.

### Deliverable artifacts

- **Data and splits.** A machine-readable manifest of each site, input version, sensor map, date range, counts, exclusions, train/tune/calibration/test assignments, held-out sites and transformation settings.
- **Training and evaluation.** Documented commands to prepare data, train both models from scratch, reproduce baselines, score untouched cases and export the demo. Include pinned dependencies, seeds, configuration, run logs and failure reports.
- **Trained artifacts.** A versioned model for each required task, matching preprocessing, input names and units, calibration parameters, supported cadences and sites, model cards, and reference examples to check inference parity. Save new versions for changed weights or feature definitions.
- **Evidence and UI.** A per-site score table, prediction files with timestamps and split IDs, successes and misses, feature-removal comparisons, simple-rule results and a record of which method the app actually uses. Show “stored prediction,” “model inference,” “simple rule” or “unsupported” accurately for each case.
- **Offline operation.** Package compact scored examples for the presentation. For compatible new CSVs, provide a real inference path with identical preprocessing, or an explicit baseline-only mode. Validate exported predictions against the training implementation within a declared numerical tolerance. Unsupported data must never silently receive model scores.

## 8. Presentation mode

Provide a deterministic, manually controlled route with advance, back, pause and reset. Use the product’s real components and data. Include a concise presenter guide and a clear distinction between the illustrative opening and observed evidence.

| Time | Story |
| --- | --- |
| 0–25 s | The hypothetical 30-minute alert. Ask whether the operator should close it. |
| 25–50 s | Present the measured case. Pause at the apparent recovery and reveal what happened next. |
| 50–95 s | Explain the natural experiment, sunlight, thermal history and the role of SI. |
| 95–155 s | Choose a retest while hiding the later target values. Reveal the evidence and explain the operator’s options. |
| 155–210 s | Switch to a different U.S. state. Show an unseen-site result next to a simple baseline, including a miss or an abstention. Distinguish measured light accuracy from repair evidence. |
| 210–235 s | Return to the operator. Explain the potential for software distribution at compatible sites and the need to validate across installations. |

Connect the demonstration to maintaining existing U.S. generation and reducing unnecessary work. Do not claim savings, prevented outages or nationwide effectiveness without supporting measurements.

## 9. Acceptance and handoff

- [ ] **Independent build.** A clean checkout contains source, locked dependencies, build instructions, a production build or reproducible build command, offline case assets and one documented launch command. A fresh environment needs no sibling projects, private paths, user-specific configuration or undocumented cache.
- [ ] **Multi-site proof.** At least three distinct U.S. states contribute real cases and per-site scores. At least one compatible U.S. site is untouched by training and tuning. The site switcher, comparison view and independent test results work without a network connection.
- [ ] **Trained SI.** Both required models were fitted from source data. Deliver weights or fitted trees, preprocessing, model cards, held-out predictions, baseline comparisons, uncertainties and an explicit decision on where each model is suitable. Any conditional classifier has an independent label audit.
- [ ] **Usable application.** The opening, site and case switching, file intake, comparison, reveal, thermal analysis where supported, export, presentation and reset all work. Nothing essential depends on a placeholder.
- [ ] **Reproducible science.** Include the primary-source manifest, preparation and training code, data splits, thresholds, evaluation results, model limits and an example case report. Demonstrate that changes to later target readings and withheld scoring labels leave retest selection unchanged.
- [ ] **Design review.** Deliver the two concepts, final decision, concrete critique and refinements from both required skills, screenshots of the opening, reveal, import, decision and narrow layout, and accessibility findings. Distinguish agent critique from actual user feedback.
- [ ] **Verification.** Provide runnable checks and a result log covering the observations behind the opening, units, time zones, zero versus missing values, low-quality inputs, status restrictions, reproducible exports, privacy, keyboard flow, responsive layout and offline operation.
- [ ] **Handoff.** Supply the operator and presenter guides. Separate completed, tested, untested and research-only functionality. List unresolved risks and which evidence would settle them.

**Testing environment.** Use a verified cloud browser for all testing, including evaluation runs in an approved cloud notebook or browser-accessible compute environment. Leave local browsers untouched. Use public or synthetic fixtures for cloud checks. Never transmit a private operator export. If cloud testing is unavailable, finish the implementation and test materials, document what could not run and leave those checks unverified.

**The final test for the experience** is whether a new viewer can explain why a circuit might appear to recover while producing less electricity, inspect the evidence and say what observation would change the decision.
