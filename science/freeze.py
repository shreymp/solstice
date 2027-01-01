"""Append sha256 hashes of files to docs/freeze_log.json. Usage: freeze.py "<label>" file [...]"""
import datetime as dt, hashlib, json, pathlib, sys
R = pathlib.Path(__file__).resolve().parents[1]
L = R / "docs/freeze_log.json"
log = json.loads(L.read_text()) if L.exists() else []
log.append({"label": sys.argv[1], "utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "sha256": {f: hashlib.sha256((R / f).read_bytes()).hexdigest() for f in sys.argv[2:]}})
L.write_text(json.dumps(log, indent=1) + "\n")
print(log[-1])
