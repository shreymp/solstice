"""Eligibility audit of the two sites we did not use: are their channels comparable? Writes results/site_audit.json. No model runs here."""
import json, pathlib
import numpy as np, pandas as pd
RAW = pathlib.Path(__file__).resolve().parents[1] / "data/raw"; out = {}


def spread(P, hours, name, tz):
    """Median output of each channel against the channel median, morning and afternoon, over sunny intervals."""
    m = P.median(axis=1); P = P[m > .25 * m.quantile(.98)]; r = P.div(P.median(axis=1), axis=0); h = P.index.hour
    a, b = r[(h >= hours[0]) & (h < hours[1])].median(), r[(h >= hours[2]) & (h < hours[3])].median()
    out[name] = dict(channels=P.shape[1], rows=len(P), first=str(P.index[0]), last=str(P.index[-1]), clock=tz, morning=[round(float(x), 2) for x in a], afternoon=[round(float(x), 2) for x in b],
                     largest_morning_to_afternoon_change=round(float((b / a - 1).abs().max()), 2), channels_changing_over_10pct=int(((b / a - 1).abs() > .10).sum()))
    print(name, out[name])


k = {}
for i in range(1, 12):
    d = pd.read_csv(RAW / f"2105/2105_inv{i:02d}_data.csv", parse_dates=[0], index_col=0)
    k[i] = d.iloc[:, 0][~d.index.duplicated()].resample("15min").mean()
E = pd.DataFrame(k); inc = E.diff(); cum = float((inc.stack() >= -1e-6).mean()); print("share of non-decreasing steps", round(cum, 3), E.describe().loc[["50%", "max"]].round(2).to_string())
P = (inc.where((inc >= 0) & (inc < 20)) * 4) if cum > .95 else E * 4
P = P / P.quantile(.98); spread(P.dropna(thresh=6), (8, 11, 14, 17), "2105 Hawaii", "as published")
d = pd.read_csv(RAW / "9068/9068_ac_power_data.csv", parse_dates=[0], index_col=0).iloc[:, :8]
spread(d / d.quantile(.98), (8, 11, 14, 17), "9068 Colorado", "as published"); out["9068 Colorado"]["negative_or_missing_share"] = round(float((d.isna() | (d < 0)).mean().mean()), 3)
(RAW.parents[1] / "results/site_audit.json").write_text(json.dumps(out, indent=1))
