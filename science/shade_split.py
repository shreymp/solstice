"""What kind of false all-clear is the Maryland test made of? Splits the 348 immediate closes by how they cleared. Explanatory, written after scoring."""
import json
import numpy as np, pandas as pd
import benchmark as B
t = B.shade("model, Maryland 2017-18", 2, years=(2015, 2016)); t = t[t.kind == "persistent"]
P, env, s, day, d = B.load("md_canopy")
m = pd.Series(np.nanmedian(P.to_numpy(float)[:, B.peers_of(0, P.shape[1])], axis=1), P.index)
at = pd.to_datetime(t["immediate acceptance"], utc=True); a = pd.to_datetime(t["start"], utc=True); L = lambda x: x.dt.tz_convert("Etc/GMT+5")
r = m.reindex(at - B.STEP).to_numpy() / m.reindex(a - B.STEP).to_numpy(); same = (L(at).dt.date == L(a).dt.date).to_numpy()
out = {"alerts": len(t), "closed_at_once": int(at.notna().sum()), "same_day": int(same.sum()), "same_day_neighbors_below_60pct_of_alert_level": int((same & (r < .6)).sum()), "later_day": int((~same & at.notna().to_numpy()).sum()), "later_day_before_9am": int((~same & (L(at).dt.hour < 9).to_numpy()).sum())}
print(out); (B.ROOT / "results/shade_split.json").write_text(json.dumps(out, indent=1))
