# Why it matters, and what came before

Sources read on December 23, 2026. Check each one yourself before citing it in the entry.

## National relevance

- U.S. utility-scale solar made 296,000 GWh in 2025, 34% more than in 2024. Wind and utility-scale solar together made 17% of U.S. electricity. [EIA, March 2026](https://www.eia.gov/todayinenergy/detail.php?id=67367)
- NREL studied more than 2,200 U.S. systems with 24,000 inverter data channels. Median monthly availability was 99.1%, and larger systems tended to have lower availability. [Springer and others, 2024](https://www.osti.gov/biblio/2499492)
- In an earlier NREL set of 1,128 systems, one in ten had availability of 95% or less. [Deline and others, 2024](https://www.osti.gov/biblio/2320238)

These show that inverter outages are studied nationally and are uneven. **They do not show how many alerts are closed too early.** We found no published figure for that. Our own count (118 cloud "recoveries" at one Maryland array in four years, 57 of them on the shaded circuit) describes that array only.

## What already existed

| Idea | Earlier work | What we add |
|---|---|---|
| Judge a system by its neighbors, with no light sensor | "Performance to Peers", [Leloux and others, 2014](https://arxiv.org/abs/1410.6946) | We take this as given. Our baseline is a peer method |
| Low light can hide faults | [Zhao and others, 2011](https://ece.northeastern.edu/groups/power/lehman/Publications/Pub2011/2011_9_Zhao.pdf) describe small fault currents at low light | We ask it about recovery: could this good reading have shown the loss? |
| Mute alarms in low light | For example [US patent 11,736,062](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11736062) | Muting stops false alarms. It does not say when a cleared alarm has been fairly checked |
| Hold or latch an alarm that clears itself | Standard alarm practice, summarized in an [NIH bulletin](https://orf.od.nih.gov/TechnicalResources/Documents/Technical%20Bulletins/22TB/Alarm%20Management%20%20May%202022%20Technical%20Bulletin_508%20.pdf) | A fixed delay does not know whether conditions can show the loss. In Georgia, waiting 24 hours was still wrong 208 times |

**What we think is new:** choosing the next fair moment to check a recovered circuit, by testing whether four different continuing problems would show, and fixing that moment before reading the circuit. We searched for this and did not find it. That was a short web search, not a full literature or patent review, so say "we did not find" and never "first".

## Data and tools to cite

NIST Campus Photovoltaic Arrays (doi.org/10.18434/M3S67G) and NIST TN 1896. PVDAQ sites 2107 and 9069, 2023 Solar Data Prize, Open Energy Data Initiative (CC BY 4.0). University of La Réunion data (doi.org/10.5281/zenodo.7828879, CC BY 4.0). Python, NumPy, pandas, SciPy, scikit-learn, PyArrow. Besley and Public Sans typefaces (SIL Open Font License).

**This software, its analysis and these documents were built with Claude Code, an AI coding agent.** The team must say so, following the challenge's rules on original work.
