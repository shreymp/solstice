"""Download primary measurements into data/raw (immutable) and record provenance.

usage: python science/acquire.py <group> [...] | --verify     groups: see SOURCES
Raw files are never edited. Each finished file gets an entry in data/raw_manifest.json
with its URL, size, sha256 and retrieval date.
"""
import datetime as dt, hashlib, json, pathlib, sys, time, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "data" / "raw_manifest.json"
OEDI = "https://oedi-data-lake.s3.amazonaws.com/pvdaq/2023-solar-data-prize/"
ZEN = "https://zenodo.org/api/records/"
CC_BY = "CC-BY-4.0"


def oedi(site, names):
    return [(f"{site}/{n.split('/')[-1]}", OEDI + urllib.parse.quote(f"{site}_OEDI/{n}"), CC_BY) for n in names]


SOURCES = {
    "reunion": [(f"reunion/{f}", f"{ZEN}7828879/files/{f}/content", CC_BY) for f in (
        "dt2_electrical_production_inverter_1_with_faults.csv", "dt3_electrical_production_inverter_2.csv",
        "00_metadata_variable.jpg", "dt1_solar_and_meteorological_measurement.csv")],
    "tecnalia": [("tecnalia/TECNALIA.rar", f"{ZEN}18306410/files/TECNALIA.rar/content", CC_BY)],
    "ca2107": oedi(2107, ["metadata/2107_system_metadata.json", "data/2107_irradiance_data.csv",
                          "data/2107_environment_data.csv", "data/2107_meter_15m_data.csv",
                          "data/2107_electrical_data.csv"]),
    "hi2105": oedi(2105, ["metadata/2105_system_metadata.json", "data/2105_irradiance_data.csv",
                          "data/2105_environment_1_data.csv", "data/2105_environment_2_data.csv", "data/2105_meter_data.csv"]
                   + [f"data/2105_inv{i:02d}_data.csv" for i in range(1, 12)]),
    "co9068": oedi(9068, ["metadata/9068_system_metadata.json", "data/9068_ac_power_data.csv",
                          "data/9068_irradiance_data.csv", "data/9068_dc_combiner_data.csv"]),
    # External site. Only fetched after docs/PROTOCOL.md is committed.
    "ga9069": oedi(9069, ["metadata/9069_system_metadata.json", "data/9069_irradiance_data.csv",
                          "data/9069_electrical_ac.csv", "data/9069_environment_data.csv"]),
}
NIST = [(loc, "1-min-avg", y) for loc in ("Canopy", "Ground", "Roof", "WS_1", "WS_2") for y in (2015, 2016, 2017, 2018)]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 22):
            h.update(b)
    return h.hexdigest()


def record(rel, url, licence, extra=None):
    m = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    p = RAW / rel
    m[rel] = {"url": url, "license": licence, "bytes": p.stat().st_size, "sha256": sha256(p),
              "retrieved": dt.date.today().isoformat(), **(extra or {})}
    MANIFEST.write_text(json.dumps(m, indent=1, sort_keys=True) + "\n")
    print("ok", rel, p.stat().st_size, flush=True)


def fetch(rel, url, headers=None):
    p = RAW / rel
    if p.exists():
        return False
    p.parent.mkdir(parents=True, exist_ok=True)
    part = p.with_suffix(p.suffix + ".part")
    for attempt in range(6):
        have = part.stat().st_size if part.exists() else 0
        h = dict(headers or {}, **({"Range": f"bytes={have}-"} if have else {}))
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=90) as r:
                want = int(r.headers.get("Content-Length", 0)) + (have if r.status == 206 else 0)
                with open(part, "ab" if r.status == 206 else "wb") as f:
                    while b := r.read(1 << 20):
                        f.write(b)
            if want and part.stat().st_size != want:
                raise OSError(f"short read {part.stat().st_size}/{want}")
            part.rename(p)
            return True
        except OSError as e:
            print("retry", rel, attempt, type(e).__name__, str(e)[:120], flush=True)
            time.sleep(5 * (attempt + 1))
    raise SystemExit(f"failed: {rel}")


def nist():
    """Same request the public portal's Bulk Download button makes. The portal's short-lived
    download token is used only for the file it returns and is never logged or stored."""
    import socketio
    for loc, ds, year in NIST:
        rel = f"nist/{loc}_1min_{year}.zip"
        if (RAW / rel).exists():
            continue
        got = {}
        s = socketio.Client()
        s.on("bulk boxfile", lambda d: got.update(d or {}))
        for attempt in range(6):
            try:
                s.connect("https://pvdata.nist.gov", transports=["websocket"])
                break
            except socketio.exceptions.ConnectionError:
                time.sleep(5 * (attempt + 1))
        s.emit("get bulk boxfile", {"date": f"{year}-07-01T17:00:00.000Z", "location": loc, "dataset": ds, "view": ""})
        for _ in range(60):
            if got:
                break
            time.sleep(0.5)
        s.disconnect()
        if not got.get("boxfile"):
            print("no archive offered", loc, year, {k: v for k, v in got.items() if k != "token"}, flush=True)
            continue
        fid = str(got["boxfile"])
        hdr = {"Authorization": "Bearer " + got["token"]}
        q = f"https://api.box.com/2.0/files/{urllib.parse.quote(fid)}?fields=download_url,name,sha1"
        with urllib.request.urlopen(urllib.request.Request(q, headers=hdr), timeout=60) as r:
            meta = json.load(r)
        if fetch(rel, meta["download_url"]):
            record(rel, "https://doi.org/10.18434/M3S67G", "NIST public data",
                   {"portal_file_name": meta.get("name"), "box_file_id": fid, "publisher_sha1": meta.get("sha1")})


if __name__ == "__main__":
    if sys.argv[1:] == ["--verify"]:
        want = json.loads(MANIFEST.read_text()); bad = [k for k, v in want.items() if not (RAW / k).exists() or sha256(RAW / k) != v["sha256"]]
        print(f"{len(want) - len(bad)} of {len(want)} raw files match their recorded checksum", *bad, sep="\n  "); sys.exit(bool(bad))
    for g in sys.argv[1:]:
        if g == "nist":
            nist()
        else:
            for rel, url, lic in SOURCES[g]:
                if fetch(rel, url):
                    record(rel, url, lic)
