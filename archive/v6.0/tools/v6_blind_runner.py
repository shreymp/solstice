"""One-shot blind test of the shipped v6 detector at a site nobody here has opened. It covers detection only, not recovery.

  v6_blind_runner.py freeze --site NAME --facts site.json    write a dated bundle, its hash and an UNSCORED marker. The lead runs this.
  v6_blind_runner.py score BUNDLE_DIR --approval FILE --data DIR    scores ONCE. A crash still uses up the attempt, and is kept.
  v6_blind_runner.py --dry-run                               the whole path on made-up data, in a folder marked REHEARSAL.

`score` refuses without (a) an unchanged bundle whose code files are also unchanged, (b) an approval naming a person and a date, tied to this
bundle's hash, (c) the UNSCORED marker. It cannot know whether the named person is real or agreed: a human must check that.
DIR holds power.csv and dc_current.csv: first column time with UTC offset, then one column per inverter, same order as capacity_kw in site.json.
"""
import argparse, datetime as dt, hashlib, json, os, pathlib, platform, re, sys, traceback, warnings
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "science/v6"))
from common import peers_of, save                             # noqa: E402  save() refuses any path outside v6
from detect_rules import STOP, rule_scores, saturating_cusum, seconds                          # noqa: E402
from features import sun                                      # noqa: E402
from labels import ca_episodes                                # noqa: E402
import eval_metrics as M                                      # noqa: E402

warnings.filterwarnings("ignore"); HOME = ROOT / "results/v6/eval"; SPEC = "app/data/v6/detector.json"
CODE = [SPEC, "tools/v6_blind_runner.py", "science/v6/detect_features.py", "science/v6/detect_rules.py", "science/v6/eval_metrics.py", "science/v6/common.py", "science/labels.py", "science/features.py", "science/solar.py", "app/src/v6/lib/detect.js", "docs/V6_PROTOCOL.md"]
FACTS = ("lat", "lon", "tilt", "azimuth", "tz", "capacity_kw", "strings_per_inverter")
NOT_A_PERSON = {"claude", "codex", "gpt", "chatgpt", "gemini", "ai", "agent", "bot", "assistant", "lead", "team", "operator", "witness", "tbd", "todo", "none", "null", "name", "person", "someone", "example", "placeholder", "anonymous", "unknown", "doe", "test", "xxx"}
sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
now = lambda: dt.datetime.now(dt.timezone.utc)


class Refused(SystemExit):
    def __init__(self, why): super().__init__(f"REFUSED: {why}")


def least_inverters(n):
    """Smallest number of inverters that must all differ one way before a whole-inverter resample excludes zero."""
    return next((d for d in range(1, n + 1) if (1 - d / n) ** n < .025), None)


def capped_cusum(f, slack, limit):
    """The fair rival. Same readings and same sum as detect_rules' change detector, but the sum stops at the alarm limit, so it falls silent once a loss ends. See docs/V6_CHALLENGE.md, finding 1."""
    y, ref = f.y.to_numpy(float), f.ref.to_numpy(float); short = 1 - y / np.where(ref > 0, ref, np.nan); k = np.isfinite(short) & (ref >= .1) & (y > STOP * ref)
    return seconds(f.index)[k], saturating_cusum(short[k], slack, limit)


def bundle(site, facts, kind="FINAL", history_days=365):
    spec, fit = json.loads((ROOT / SPEC).read_text()), json.loads((ROOT / "results/v6/detect/rules_ca_fit.json").read_text()); fair = json.loads((ROOT / "results/v6/challenge/rival_setting.json").read_text()); p = spec["neighbour"]["points"]["fa0.01"]; n = len(facts["capacity_kw"]); need = least_inverters(n)
    return dict(kind=kind, frozen_utc=now().isoformat(timespec="seconds"), site=site, facts=facts,
        primary="At this site, does the shipped rule detect more labelled lost strings within 7 days than a change detector whose sum is capped at its own limit, or detect them sooner, at matched false alarms per healthy inverter-day?",
        success="Rates within a factor of 1.5, and the paired 95% interval (whole inverters) excludes zero for the detected share at 7 days, or for the median delay with the share no lower. Anything else is 'no advantage shown' or 'not matched'.",
        secondary=["False alarms per healthy inverter-day beside the operator's limit", "The conventional alarm: 10% under neighbours for 15 minutes", "The change detector first planned for v6, whose sum could climb to 20. Beating only this one is not a win"],
        methods=dict(capped_cusum=dict(score="capped_cusum", slack=fair["slack"], threshold=fair["limit"], from_="results/v6/challenge/rival_setting.json: " + fair["chosen_on"]), shipped=dict(score=f"median{p['window']}", threshold=p["threshold"], from_="app/data/v6/detector.json, fa0.01"), cusum=dict(score="cusum", threshold=float(np.median(list(fit["cusum"]["fa0.01"]["thresholds"].values()))), from_="median of the four California fold thresholds, fit period, slack 0.05"), conventional=dict(score="fixed", threshold=.10, from_="fixed by definition")),
        weights="The shipped rule has no trained weights. Its window and threshold are above. Models A and B are not used.",
        data_rules=dict(step_s=300, history_days=history_days, scale="Each inverter's power over its rating, divided by its median share of its neighbours in the history period. A loss that lasts the whole history period is therefore invisible.",
            label="Daily median of the inverter's DC current over the median of all inverters, while that median is 15% to 85% of its own 99.5th percentile. A lost string is 8 or more days within -0.033 and +0.037 of (S-1)/S after 3 healthy days, as in California (S = 6). The detector never reads DC current."),
        sample=dict(inverters=n, inverters_that_must_differ_one_way=need, expected_losses="California had 19 losses in 24 inverters over 2.4 years: 0.33 per inverter-year. Another site can differ a lot.", warning=f"With {n} inverters, at least {need} must differ in one direction before the interval can exclude zero. In California both methods found 19 of 19 and tied on delay (0.1 hours apart), so no win is expected. What this test can settle is whether the false alarm rate holds at a second site."),
        margins=dict(most_false_alarms_per_inverter_year=None, fewest_days_sooner_that_matter=None, given_by=None, given_on=None, note="Only an operator's own answers go here, before freezing. Blank margins make the result exploratory."),
        witness=dict(name=None, holds_copy_since=None), code={f: sha(ROOT / f) for f in CODE}, python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__)


def freeze(site, facts, home=HOME / "blind", margins=None, **kw):
    miss = [k for k in FACTS if facts.get(k) in (None, "", [])]
    if miss: raise Refused(f"site facts missing: {', '.join(miss)}. Unknown is not a value: find them in documents, not in the outcomes.")
    if not 2 <= facts["strings_per_inverter"] <= 9: raise Refused("one lost string must exceed the shipped 9.8% limit: 2 to 9 strings per inverter")
    if len(facts["capacity_kw"]) < 4: raise Refused("fewer than 4 inverters: no neighbours to compare with")
    B = bundle(site, facts, **kw); B["margins"].update(margins or {}); d = pathlib.Path(home) / f"{now():%Y-%m-%d}_{re.sub(r'[^A-Za-z0-9]+', '_', site)}"
    if d.exists(): raise Refused(f"{d} already exists. A bundle is never replaced.")
    save(d / "bundle.json", B); h = sha(d / "bundle.json"); (d / "bundle.sha256").write_text(h + "\n"); (d / "UNSCORED").write_text("Never scored. The runner renames this file before it opens any data.\n")
    save(d / "approval_blank.json", dict(approved_by="", role="", date="", site=site, bundle_sha256=h)); return d


def check_approval(path, B, h):
    if not path or not pathlib.Path(path).is_file(): raise Refused("no approval file")
    try: a = json.loads(pathlib.Path(path).read_text()); name, day = str(a.get("approved_by") or "").strip(), dt.date.fromisoformat(str(a.get("date") or ""))
    except (ValueError, AttributeError) as e: raise Refused(f"approval is not readable or has no YYYY-MM-DD date ({e})")
    w = re.findall(r"[^\W\d_]+", name.lower())
    if len(w) < 2 or NOT_A_PERSON & set(w): raise Refused(f"approved_by must be a person's full name, got {name!r}")
    if not dt.date.fromisoformat(B["frozen_utc"][:10]) - dt.timedelta(1) <= day <= now().date() + dt.timedelta(1): raise Refused(f"approval date {day} is before the freeze or in the future")      # a day of slack for time zones
    if a.get("bundle_sha256") != h or a.get("site") != B["site"]: raise Refused("approval is for another bundle or site")
    return a


def check_bundle(d):
    d = pathlib.Path(d)
    if not (d / "bundle.json").is_file() or not (d / "bundle.sha256").is_file(): raise Refused("no frozen bundle here")
    h = sha(d / "bundle.json")
    if h != (d / "bundle.sha256").read_text().strip(): raise Refused("bundle.json changed after it was frozen")
    B = json.loads((d / "bundle.json").read_text()); bad = [f for f, v in B["code"].items() if not (ROOT / f).is_file() or sha(ROOT / f) != v]
    if bad: raise Refused(f"files changed since the freeze: {', '.join(bad)}")
    if not (d / "UNSCORED").is_file(): raise Refused("no UNSCORED marker: this bundle was already used")
    used = [x.parent.name for x in d.resolve().parent.glob("*/SCORED") if json.loads((x.parent / "bundle.json").read_text())["site"] == B["site"]]
    if used: raise Refused(f"this site was already scored in {used[0]}. A second look is not blind.")
    return B, h


def check_layout(path, n, history_days):
    """Header and time column only, never a reading. A wrong file must not use up the attempt."""
    cols = pd.read_csv(path, nrows=0).columns
    if len(cols) != n + 1: raise Refused(f"{path.name}: {len(cols) - 1} inverter columns, {n} declared")
    raw = pd.read_csv(path, usecols=[0], dtype=str).iloc[:, 0]
    if not len(raw) or not raw.str.contains(r"(?:[+-]\d\d:?\d\d|Z)$", na=False).all(): raise Refused(f"{path.name}: every time needs a UTC offset")
    try: t = pd.to_datetime(raw, utc=True).drop_duplicates().sort_values()
    except ValueError as e: raise Refused(f"{path.name}: unreadable times ({e})")
    if t.diff().median() != pd.Timedelta("5min"): raise Refused(f"{path.name}: the detector counts 5 minute readings, this file steps by {t.diff().median()}")
    if t.iloc[-1] - t.iloc[0] <= pd.Timedelta(days=history_days): raise Refused(f"{path.name}: shorter than the {history_days} days of history, nothing would be scored")


def grid(path, n):
    x = pd.read_csv(path, index_col=0); x.index = pd.to_datetime(x.index, utc=True); x = x[~x.index.duplicated()].sort_index().astype(float)
    x.columns = range(n); return x.resample("5min").mean()


def evaluate(B, data):
    F, n, tz, D = B["facts"], len(B["facts"]["capacity_kw"]), B["facts"]["tz"], B["data_rules"]; P = grid(data / "power.csv", n) / np.array(F["capacity_kw"], float); I = grid(data / "dc_current.csv", n).reindex(P.index)
    day = P.index.tz_convert(tz).tz_localize(None).normalize(); t0 = day[0] + pd.Timedelta(days=D["history_days"]); el, az, _, _ = sun(P.index, dict(F), 5); old = np.asarray(day < t0)
    ref = lambda X: np.column_stack([X.iloc[:, peers_of(u, n)].median(axis=1).where(X.iloc[:, peers_of(u, n)].notna().sum(axis=1) >= 3) for u in range(n)])
    R = ref(P); share = [np.nanmedian(np.where(old & (R[:, u] >= .1), P[u] / np.where(R[:, u] > 0, R[:, u], np.nan), np.nan)) for u in range(n)]; P = P / share; R = ref(P)
    med = I.median(axis=1); top = med[old].quantile(.995); k = (med > .15 * top) & (med < .85 * top); g = I.div(med, axis=0).where(k).groupby(day); L = g.median().where(g.count() >= 6)
    s = F["strings_per_inverter"]; lv = (s - 1) / s; e = ca_episodes(L[L.index >= t0], lo=lv - .033, hi=lv + .037); E = [dict(id=f"inv{r.circuit + 1}:{r.start:%Y-%m-%d}", unit=int(r.circuit), start=r.start, end=r.end) for r in e.itertuples()]; K = M.day_kind(L, E, t0, day[-1]); al = {m: {} for m in B["methods"]}
    for u in range(n):
        X = P.iloc[:, peers_of(u, n)]; f = pd.DataFrame(dict(y=P[u], ref=R[:, u], spread=X.quantile(.75, axis=1) - X.quantile(.25, axis=1), light=np.nan, t_mod=np.nan, el=el, az=az, v=np.nan, day=day.astype(str)), index=P.index); S = rule_scores(f); q = B["methods"]["capped_cusum"]; S["capped_cusum"] = capped_cusum(f, q["slack"], q["threshold"])
        for m, c in B["methods"].items(): t, v = S[c["score"]]; al[m][u] = pd.to_datetime(t[v >= c["threshold"]] + 300, unit="s", utc=True)      # decision = end of the interval
    W = {m: M.score_ca(a, E, K, tz=tz) for m, a in al.items()} if E else {m: (None, M.score_ca(a, [], K, tz=tz)[1]) for m, a in al.items()}; out = dict(losses=len(E), inverters_with_a_loss=len({x["unit"] for x in E}), healthy_inverter_days=int((K == "healthy").sum().sum()), unknown_inverter_days=int((K == "unknown").sum().sum()), scored_from=str(t0.date()), scored_to=str(day[-1].date()))
    out["methods"] = {m: M.summary(*w) if E else dict(false_per_healthy_day=M.rate(w[1]), false_alarms=int(w[1]["false"].sum())) for m, w in W.items()}
    if E: out["primary"] = M.compare(W["shipped"], W["capped_cusum"]); out["against_first_planned_change_detector"] = M.compare(W["shipped"], W["cusum"]); out["against_conventional"] = M.compare(W["shipped"], W["conventional"]); out["every_loss"] = {m: w[0].drop(columns="fired_before").replace(np.inf, None).to_dict("records") for m, w in W.items()}
    out["verdict"] = out["primary"]["verdict"] if E else "no labelled loss at this site: detection cannot be judged"
    m, y = B["margins"], out["methods"]["shipped"]["false_per_healthy_day"] * 365; out["false_alarms_per_inverter_year"] = y; out["operator_limit_met"] = None if m["most_false_alarms_per_inverter_year"] is None else y <= m["most_false_alarms_per_inverter_year"]
    out["every_inverter"] = {m: w[1].to_dict("records") for m, w in W.items()}; return out


def score(d, data, approval=None, rehearsal=False):
    d, data = pathlib.Path(d), pathlib.Path(data); B, h = check_bundle(d)
    if rehearsal != (B["kind"] == "REHEARSAL"): raise Refused("a rehearsal bundle cannot score real data, and a final bundle cannot be rehearsed")
    who = "none: rehearsal on made-up data" if rehearsal else check_approval(approval, B, h); files = [data / "power.csv", data / "dc_current.csv"]
    if not all(f.is_file() for f in files): raise Refused("power.csv or dc_current.csv is missing. Nothing was opened, the attempt is not used.")
    for f in files: check_layout(f, len(B["facts"]["capacity_kw"]), B["data_rules"]["history_days"])
    os.rename(d / "UNSCORED", d / "SCORED")                  # atomic, and BEFORE any reading is opened: a crash or a bad result cannot be tried again
    margin = B["margins"]; blank = [k for k in ("most_false_alarms_per_inverter_year", "fewest_days_sooner_that_matter", "given_by") if margin[k] is None]
    R = dict(label="REHEARSAL ON MADE-UP DATA. NOT A RESULT." if rehearsal else "EXPLORATORY: the operator's margins were blank at the freeze" if blank else "Blind test, scored once", site=B["site"], bundle_sha256=h, approval=who, witness=B["witness"] if B["witness"]["name"] else "none named: no outside witness", started_utc=now().isoformat(timespec="seconds"), status="started"); save(d / "result.json", R)
    try: R["data_sha256"] = {f.name: sha(f) for f in files}; R["result"] = evaluate(B, data); R["status"] = "finished"
    except BaseException as e: R.update(status="FAILED. The attempt is used up and this record is kept", error=repr(e), traceback=traceback.format_exc())
    R["ended_utc"] = now().isoformat(timespec="seconds"); save(d / "result.json", R); return R


def made_up(folder, days=150, n=6, seed=1, loss=(2, 90, 40)):
    """A pretend plant with one lost string on inverter 3. Every number is invented by this function."""
    folder.mkdir(parents=True, exist_ok=True); r = np.random.default_rng(seed); t = pd.date_range("2030-03-01", periods=days * 288, freq="5min", tz="Etc/GMT+5"); x = np.clip(np.sin((np.arange(len(t)) % 288 - 72) / 144 * np.pi), 0, None); cloud = np.repeat(r.uniform(.4, 1, days * 24), 12); base = (x * cloud)[:, None] * (1 + r.normal(0, .01, (len(t), n))); u, a, k = loss; base[a * 288:(a + k) * 288, u] *= 5 / 6
    for name, scale in (("power", 7.), ("dc_current", 24.)): pd.DataFrame((base * scale).round(3), index=t, columns=[f"inv{i + 1}" for i in range(n)]).to_csv(folder / f"{name}.csv", index_label="time")
    return dict(lat=40., lon=-75., tilt=10, azimuth=180, tz="Etc/GMT+5", capacity_kw=[8.] * n, strings_per_inverter=6)


def dry_run(home=HOME / "rehearsal"):
    """Every refusal, then one pass, then the refusal to go twice."""
    run = pathlib.Path(home) / f"{now():%Y%m%dT%H%M%S}"; facts = made_up(run / "made_up_data"); d = freeze("REHEARSAL made-up plant", facts, home=run, kind="REHEARSAL", history_days=60); log = []
    def tries(what, fn):
        try: r = fn(); log.append(dict(step=what, outcome=r["status"], label=r["label"]))
        except Refused as e: log.append(dict(step=what, outcome=str(e)))
    f = freeze("REHEARSAL final-type bundle", facts, home=run); tries("final-type bundle, no approval", lambda: score(f, run / "made_up_data")); tries("final-type bundle, blank approval", lambda: score(f, run / "made_up_data", f / "approval_blank.json")); os.rename(f / "UNSCORED", f / "VOID_rehearsal")
    tries("rehearsal bundle, made-up data", lambda: score(d, run / "made_up_data", rehearsal=True)); tries("same bundle again", lambda: score(d, run / "made_up_data", rehearsal=True))
    p = d / "bundle.json"; keep = p.read_text(); p.write_text(keep + " "); tries("bundle edited by one space", lambda: score(d, run / "made_up_data", rehearsal=True)); p.write_text(keep)
    for x in (run / "made_up_data").iterdir(): x.unlink()      # 5 MB of pretend readings, rebuilt by made_up()
    save(run / "REHEARSAL_LOG.json", dict(note="REHEARSAL ON MADE-UP DATA. Not a result. No real site, person or approval is involved.", steps=log)); return run, log, json.loads((d / "result.json").read_text())


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("--dry-run", action="store_true"); s = a.add_subparsers(dest="cmd")
    f = s.add_parser("freeze"); f.add_argument("--site", required=True); f.add_argument("--facts", required=True); f.add_argument("--margins", help="JSON file with the operator's own answers")
    g = s.add_parser("score"); g.add_argument("bundle"); g.add_argument("--approval"); g.add_argument("--data", required=True); o = a.parse_args()
    if o.dry_run: run, log, r = dry_run(); print(json.dumps(log, indent=1)); print(r["label"], r["status"], r.get("error", ""), json.dumps(r.get("result", {}).get("methods", {}).get("shipped", {}))); print(run)
    elif o.cmd == "freeze": d = freeze(o.site, json.loads(pathlib.Path(o.facts).read_text()), margins=json.loads(pathlib.Path(o.margins).read_text()) if o.margins else None); print(d, (d / "bundle.sha256").read_text())
    elif o.cmd == "score": r = score(o.bundle, o.data, o.approval); print(r["label"], r["status"], r.get("error", ""), json.dumps(r.get("result", {}).get("verdict")))
    else: a.print_help()
