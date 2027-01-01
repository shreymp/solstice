"""Site constants. Everything here comes from published metadata, with the source noted."""
MODULE_NU_U235F2 = 0.235  # kW, NIST TN 1896 Table 2-1
STRING_KW = 12 * MODULE_NU_U235F2

GA_CHANNELS = [85, 86, 85, 86, 85, 86, 86, 85, 86, 85, 85, 86, 85, 86, 88, 83, 85, 86, 85, 86, 85, 86, 85, 86, 86, 85, 84, 84, 84, 86,
               84, 84, 84, 84, 84, 85, 85, 86, 86, 85]

SITES = {
    # NIST TN 1896 (Dougherty & Boyd 2017): Table 2-1 geometry, Fig D-1/D-2 string counts per combiner box.
    "md_ground": dict(name="NIST Ground Array", state="MD", campus="nist", lat=39.1319, lon=-77.2141, tilt=20, azimuth=180,
                      mount="ground, fixed", utc_offset=-5, kind="DC circuit",
                      capacity_kw=[14 * STRING_KW] * 6 + [12 * STRING_KW], dcac=271 / 260),
    # east_share: fraction of each circuit's strings on east-tilted modules, counted from Fig D-1 (outer canopies tilt
    # inward, middle canopies are gabled). A least-squares fit of clear-sky power on NIST's own east- and west-plane
    # pyranometers gives the same ordering, within about 0.1 for every circuit.
    "md_canopy": dict(name="NIST Canopy Array", state="MD", campus="nist", lat=39.1385, lon=-77.2155, tilt=5, azimuth=None,
                      mount="carport, fixed", utc_offset=-5, kind="DC circuit",
                      capacity_kw=[n * STRING_KW for n in (10, 14, 14, 14, 12, 12, 10)],
                      east_share=[1, .43, .29, .57, .50, .75, 0], dcac=243 / 260),
    # PVDAQ 2107 metadata: 24 ABB TRIO-27.6, 120 x Hyundai 310 W each, 25 deg tilt, 180 deg azimuth, clock PST8PDT.
    "ca_2107": dict(name="Farm Solar Array", state="CA", campus="2107", lat=38.996306, lon=-122.134111, tilt=25, azimuth=180,
                    mount="ground, fixed", tz="America/Los_Angeles", kind="AC inverter",
                    capacity_kw=[37.2] * 24, dcac=37.2 / 27.6),
    # PVDAQ 9069 metadata: 20 deg tilt, 180 deg azimuth. Capacity = DC string channels x 2 x 19 modules x 0.299 kW, the rule
    # written in PROTOCOL Part 1 before any reading was opened. 825 kW AC per inverter.
    "ga_9069": dict(name="Simon Solar Farm", state="GA", campus="9069", lat=33.6762, lon=-83.676, tilt=20, azimuth=180,
                    mount="ground, fixed", utc_offset=-5, kind="AC inverter", capacity_kw=[c * 2 * 19 * 0.299 for c in GA_CHANNELS],
                    dcac=1.17),
    # Zenodo 7828879 description: 26 deg tilt, 4 kW plant (two inverters). Azimuth is not published; see docs/DATA.md.
    "re_reunion": dict(name="University of La Reunion", state="Reunion (FR)", campus="reunion", lat=-20.90126, lon=55.48422,
                       tilt=26, azimuth=0, mount="roof, fixed", utc_offset=4, kind="AC inverter", capacity_kw=[None, None], dcac=None),
}
