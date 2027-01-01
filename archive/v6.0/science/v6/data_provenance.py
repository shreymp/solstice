"""v6 provenance: checksums for the new raw files, then one table for every source. Runs after data_register.py.

usage: .venv/bin/python science/v6/data_provenance.py   -> data/raw/v6/manifest.json, results/v6/data/provenance.json
"""
import hashlib, json
import numpy as np, pandas as pd
import common as C
from data import load
from physics_tests import tecnalia

GH = "https://raw.githubusercontent.com/clayton-h-costa/pv_fault_dataset/HEAD/"; ZP = "https://zenodo.org/records/18326501"; ZD = "https://zenodo.org/api/records/24610147/files/"
NEW = {**{f"utfpr/{f}": (GH + f, "Apache-2.0 (LICENSE file in the repository)", "git blob hash equal to the repository listing on 2026-12-26") for f in ("README.md", "LICENSE", "dataset_amb.mat", "dataset_elec.mat")},
       "tecnalia_poster/poster.pdf": (ZP, "CC-BY-4.0", "MD5 equal to the Zenodo record"),
       **{f"ds226/{f}": (ZD + f + "/content", "CC-BY-4.0", "MD5 equal to the Zenodo record") for f in ("README.md", "df_ia_raw_acquisition.csv", "PV_Diagnostic_Final_Labels.csv", "PV_Reconstructed_Labels.csv")}}
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

REJECTED = [
    dict(name="PV-Fault-DS226 v2 (Zenodo 24610147, CC BY 4.0, Douala, 2 modules, 12 sessions, 226,175 readings)", decision="downloaded, not used for labels", reason="Both label files are rules applied to the same voltage, current and light a detector would read. The authors kept no timed record of when a breaker or potentiometer was moved, and merged series and shunt resistance into one class. Scoring on it would only test whether we can copy their thresholds. Current is capped at 7.75 A and module temperature at 45 C"),
    dict(name="GPVS-Faults (Mendeley n76t439f65, CC BY 4.0)", decision="rejected", reason="No irradiance and no temperature column in the published column list, one file per scenario sampled every 10 microseconds, onset only 'halfway' and set by hand. It cannot feed a stream with light, neighbours or days. Download from the original host also failed: HTTP 403 with a web page instead of the file, so nothing in the files was checked"),
    dict(name="Leakage-aware benchmark (Zenodo 23646443, MIT)", decision="not opened", reason="Its 20 MB package holds derived 15 minute series from six PVDAQ systems. PVDAQ time series are not approved, and the record does not say which six, so it could contain our sealed sites 1202 or 1203. Its faults on field data are injected, not real, and it does not redistribute the laboratory sets"),
    dict(name="Mendeley rhg57sfpgs 'solar panel fault diagnosis dataset (raw data)' (CC BY 4.0)", decision="rejected", reason="No description at all, and the download returned HTTP error page instead of the 3.9 MB archive"),
    dict(name="Zenodo 20407864 (series and shunt degradation)", decision="rejected", reason="Simulink simulation, and the record lists no files"),
    dict(name="Zenodo 23114394 (PV array fault dataset)", decision="rejected", reason="Real shading is La Reunion again; soiling and hot spots are injected formulas"),
    dict(name="Zenodo 16694220 (fault isolation with an LSTM)", decision="not assessed", reason="The record could not be read: the API answered with something that is not JSON ('Expecting value: line 1 column 1')"),
    dict(name="Zenodo 20690711, Mendeley 3fr92f4xy9", decision="rejected", reason="simulated curves"),
    dict(name="Zenodo 14804124 (DC arc faults)", decision="rejected", reason="2.2 GB, over the size limit, and arcs lasting milliseconds are a different problem"),
    dict(name="Zenodo 11518306 (three Spanish plants, potential-induced degradation)", decision="rejected", reason="monthly energy only"),
    dict(name="Zenodo 18316614, 18316847, 18316996, 18317131 (INES-CEA, Colombia, EURAC, ATAMOS)", decision="rejected", reason="operating data whose descriptions name no faults"),
    dict(name="image sets (Zenodo 20860870, 16420123, 17404247, Mendeley 5ssmfpgrpc)", decision="rejected", reason="thermal or photo images, no time series"),
    dict(name="PVDAQ 1202 and 1203", decision="sealed", reason="project approval needed; metadata only")]


def miss(key):
    P, env, s, day, d = load(key); up = env["el"] > 5; return dict(devices=int(P.shape[1]), first=str(day[0]), last=str(day[-1]), days=int(len(set(day))), missing_share_daylight=round(float(np.mean(~np.isfinite(P.to_numpy(float)[up]))), 5))


def main():
    m = {k: dict(url=u, license=l, bytes=(C.RAW / k).stat().st_size, sha256=sha(C.RAW / k), checked=c, retrieved="2026-12-26") for k, (u, l, c) in NEW.items()}
    extra = {str(p.relative_to(C.RAW)) for p in C.RAW.rglob("*") if p.is_file() and p.name not in ("manifest.json", ".DS_Store")} - set(m); assert not extra, f"raw files with no source: {extra}"
    C.save(C.RAW / "manifest.json", m); old = json.loads((C.ROOT / "data/raw_manifest.json").read_text()); E = pd.DataFrame(json.loads((C.OUT / "data/episodes.json").read_text())["episodes"])
    files = lambda pre, src: {k: dict(sha256=v["sha256"], url=v["url"], license=v["license"]) for k, v in src.items() if k.startswith(pre)}; count = lambda s: E[E.source == s].groupby(["type", "evidence"]).size().rename("n").reset_index().to_dict("records")
    splits = lambda s: E[E.source == s].split.value_counts().to_dict()
    S = {"ca_2107": dict(name="PVDAQ 2107, Arbuckle, California", **miss("ca_2107"), units="AC kW over 37.2 kW of panels; DC V, DC A", time_zone="America/Los_Angeles, stored in UTC", sampling="5 minutes", files=files("2107/", old), split_rule="devices unit % 4; fit before 2021-06-01, score from 2021-06-15; a loss that crosses the gap is purged"),
         "md_ground": dict(name="NIST ground array, Maryland", **miss("md_ground"), units="DC kW over rated kW; W/m2; C", time_zone="UTC-5 all year", sampling="1 minute, averaged to 5", files=files("nist/Ground", old), split_rule="development; heat models fit 2015-16, checked 2017"),
         "md_canopy": dict(name="NIST carport array, Maryland", **miss("md_canopy"), units="DC kW over rated kW; W/m2", time_zone="UTC-5 all year", sampling="1 minute, averaged to 5", files={**files("nist/Canopy", old), **files("nist/WS_2", old)}, split_rule="development; shadow mapped on odd days, tested on even days"),
         "re_reunion": dict(name="University of La Reunion", devices=2, units="W, V, A, W/m2, C", time_zone="UTC+4", sampling="1 second, averaged to 1 and 5 minutes", files=files("reunion/", old), split_rule="development"),
         "ga_9069": dict(name="PVDAQ 9069, Georgia", **miss("ga_9069"), units="AC kW over rated kW", time_zone="America/New_York wall time, stored in UTC", sampling="5 minutes", files=files("9069/", old), split_rule="development, counterexamples only")}
    r = C.utfpr_raw(); f = C.utfpr(1); up = f.index[f.light > 50]; rows = f.groupby("day").size() * 10
    S["utfpr"] = dict(name="UTFPR rooftop plant, Curitiba, Brazil (Lazzaretti et al., Sensors 2020, 20(17), 4688)", devices=2, strings="2 strings of 8 x C6SU-330P, 5 kW inverter", rows=len(r), days_with_daylight=int(f.loc[up].day.nunique()), missing_share=float(r.isna().to_numpy().mean()), units="V, A, W/m2, C", time_zone="none in the file. The paper gives a trial schedule: 11:30 resistance, 11:45 open, 12:05 short, 12:25 resistance, 12:40 open, 13:00 short, local time", sampling="1 Hz (paper)", files=files("utfpr/", m), split_rule="leave one whole day out",
                      row_count_per_day={int(k): int(v) for k, v in rows.iloc[1:-1].items()}, clock_warning="rows are dropped without a mark, so index differences across nights are not elapsed time. On the days that follow the published schedule, trial starts match it to within about a minute over 90 minutes, so inside a trial session a row is close to a second")
    a = E[(E.source == "utfpr") & E.split.isin(["day12", "day13", "day14", "day16"])]; S["utfpr"]["trial_start_minutes_after_first"] = {k: [round((x - g.start.min()) / 60, 1) for x in g.start] for k, g in a.groupby("split")}
    z = pd.read_parquet(C.ROOT / "data/work/re_reunion_1min.parquet"); z = z[z.index.tz_convert("Etc/GMT-4").hour.isin(range(8, 17))]; full = 540 * z.index.tz_convert("Etc/GMT-4").normalize().nunique(); S["re_reunion"]["missing_share_08_to_17_local"] = {c: round(1 - float(z[c].notna().sum()) / full, 4) for c in ("p1", "p2", "gti", "dti")}
    T = tecnalia(); S["tecnalia"] = dict(name="TECNALIA modules, Bilbao (Zenodo 18306410)", devices=5, units="V, A, W, W/m2, C; the column 'Voc(A)' is volts", time_zone="not stated. Solar noon falls near 13:24 in winter and 14:15 in summer, which fits Spanish wall time", sampling="timestamps alternate 10 and 5 minutes (minutes 0, 10, 15, 25, 30 ...); the record says 5", first="2024-11-01", last="2025-07-30", files={**files("tecnalia/", old), **files("tecnalia_poster/", m)}, split_rule="case studies only", frozen_rows={m: d.attrs["frozen"] for m, d in T.items()}, missing_module_temperature={m: round(float((pd.read_csv(C.WORK / f"tecnalia/data_{m}/data_{m}.csv", sep=";")["Temp. Mod (°C)"] == -9999).mean()), 4) for m in T}, iv_curve_columns="Isc, Voc, FF present in 49% of rows: adjudication only",
                         metadata_problems=["archive holds 5 of the 7 modules; the healthy reference JASolar1 and JASolar2 are missing", "the metadata table says JASolar with no number, so it cannot say which of three equal modules a file belongs to", "weather station placed at 4.61, -74.08 (Bogota) although the modules are in Bilbao", "metadata gives 2024-11-30 as the last day, the data run to 2025-07-30", "no date for the 400 mohm or 165 ohm change", "-9999 stands for missing temperature", "the file repeats its last reading exactly, often all night, with irradiance frozen or interpolated above zero"])
    for k, v in S.items(): v["episodes"], v["episode_splits"] = count(k), splits(k)
    C.save(C.OUT / "data/provenance.json", dict(built_by="science/v6/data_provenance.py", sources=S, rejected=REJECTED)); return S


if __name__ == "__main__":
    for k, v in main().items(): print(k, {q: v[q] for q in v if q not in ("files",)})
