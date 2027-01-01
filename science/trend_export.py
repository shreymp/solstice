"""Daily output and voltage of the 24 California circuits, for the performance trend page.
Reads data/work/v6/detect/ca_*.parquet (five-minute rows). Writes app/data/trend/circuits.json. Run: .venv/bin/python science/trend_export.py
"""
import json
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]; TZ = "America/Los_Angeles"; LEAST = 24     # two hours of usable readings make a day

def main():
    D = [pd.read_parquet(f, columns=["y", "ref", "v"]) for f in sorted((ROOT / "data/work/v6/detect").glob("ca_*.parquet"))]
    V = np.column_stack([d.v.where(d.v > 50) for d in D]); day = D[0].index.tz_convert(TZ).strftime("%Y-%m-%d")
    assert all(d.index.equals(D[0].index) for d in D)
    days = pd.date_range(day.min(), day.max()).strftime("%Y-%m-%d"); out = []
    for i, d in enumerate(D):
        lit = d.ref.between(0.2, 0.8)                                                    # bright enough to compare, not clipped
        rest = pd.Series(np.nanmedian(np.where(lit.to_numpy()[:, None], np.delete(V, i, 1), 0), axis=1), index=d.index)
        def daily(x):
            g = x[lit].groupby(day[lit]); return g.median().where(g.count() >= LEAST).reindex(days).round(3)
        r, v = daily(d.y / d.ref), daily(pd.Series(V[:, i], index=d.index) / rest)
        out.append({"name": f"Circuit {i + 1}", "r": [None if np.isnan(x) else x for x in r], "v": [None if np.isnan(x) else x for x in v]})
    p = ROOT / "app/data/trend/circuits.json"; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"site": "California 2107", "start": days[0], "circuits": out}, separators=(",", ":")))
    print(days[0], days[-1], p.stat().st_size, [round(float(np.nanmedian([x or np.nan for x in c["r"]])), 2) for c in out])

if __name__ == "__main__": main()
