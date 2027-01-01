"""One-shot blind test of the shipped v6 detector at a site nobody here has opened.
It tests DETECTION ONLY. It cannot validate recovery, the retest, a repair or a diagnosis, and no result of it may be quoted for them.

  v6_blind_runner.py freeze --site NAME --facts site.json --margins margins.json    write a dated bundle, its hash and an UNSCORED marker. The lead runs this.
  v6_blind_runner.py score BUNDLE_DIR --approval FILE --custody FILE --data DIR      scores ONCE. A crash still uses up the attempt, and is kept.
  v6_blind_runner.py --dry-run                                                       the whole path on made-up data, in a folder marked REHEARSAL.

`freeze` refuses without complete site facts and the operator's own dated margins. `score` refuses without (a) an unchanged bundle, unchanged code and the same software versions,
(b) an approval and (c) a custody note, each naming a person, a role and a date and tied to this bundle's hash, (d) files that fit the declared site, (e) a site that was never scored
in any bundle. It cannot know whether a named person is real or agreed, whether both files are off by the same half hour, or whether data were swapped under correct headers: a human must check those. Exit code: 0 a verdict, 1 refused or failed, 3 scored but nothing could be judged.
DIR holds power.csv and dc_current.csv: first column time with UTC offset, then one column per inverter, headed by the declared inverter_ids in the declared order.
"""
import argparse, csv, datetime as dt, fcntl, hashlib, json, math, os, pathlib, platform, re, sys, traceback, unicodedata, warnings, zoneinfo
import numpy as np, pandas as pd, scipy
from scipy.stats import chi2

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "science/v6"))
from common import peers_of, save                             # noqa: E402  save() refuses any path outside v6
from detect_features import neighbour                         # noqa: E402
from detect_rules import STOP, rule_scores, saturating_cusum, seconds                          # noqa: E402
from eval_gaps import GAP, gap_days, gap_episodes             # noqa: E402
from features import sun                                      # noqa: E402
import eval_metrics as M                                      # noqa: E402

warnings.filterwarnings("ignore"); HOME = ROOT / "results/v6_1/eval"; SPEC = "app/data/v6_1/detector.json"
BAND = 8 / 48.426, 45 / 48.426           # moderate light. science/labels.py uses 8 to 45 A, and 48.426 A is the 99.5th percentile of the California median before June 2021. v6.0 guessed 15% to 85%
USABLE = 12                              # five-minute readings. Fixed after the review of December 27, 2026, before any count was made with it
LOCKS = ROOT / "data/blind_locks_v6"     # one file per site ever scored, whatever the bundle's folder. Outside results/ and data/work/, so no rebuild can wipe it
CODE = [SPEC, "tools/v6_blind_runner.py", "science/v6/detect_features.py", "science/v6/detect_rules.py", "science/v6/eval_metrics.py", "science/v6/eval_gaps.py", "science/v6/common.py", "science/labels.py", "science/features.py", "science/solar.py", "science/data.py", "science/sites.py", "app/src/v6/lib/detect.js", "docs/V6_PROTOCOL.md"]
FACTS = ("canonical_id", "inverter_ids", "lat", "lon", "tilt", "azimuth", "tz", "capacity_kw", "strings_per_inverter", "step_s", "power_unit", "current_unit", "documents", "exclusions")
NOT_A_PERSON = {"claude", "codex", "gpt", "chatgpt", "gemini", "ai", "agent", "bot", "assistant", "lead", "team", "operator", "witness", "tbd", "todo", "none", "null", "name", "person", "someone", "example", "placeholder", "anonymous", "unknown", "doe", "test", "xxx"}
ROLES = dict(approval=("site owner", "site operator", "data provider", "teacher", "mentor"), custody=("site owner", "site operator", "teacher", "mentor", "independent researcher"), margins=("site owner", "site operator"))
USED = "this project already used it, so it cannot be blind"
BARRED = {**dict.fromkeys(("2105", "2107", "9068", "9069", "4901", "4902", "4903", "nist", "arbuckle", "reunion", "utfpr", "tecnalia"), USED), **dict.fromkeys(("1203", "deseta"), "PVDAQ 1203 has 2 central inverters and no DC current channel (docs/V6_SITE_SCREEN.md). It is rejected")}
SCOPE = "Detection only. This run cannot validate recovery, the retest, a repair or a diagnosis."
DECISION = ["Nothing is judged without healthy inverter-days and at least one labelled loss. The answer is then 'unscorable', never zero.",
            "First the operator's false alarm limit. The 95% range is the wider of the exact Poisson range and the range from resampling whole inverters. Its upper end must be at or under the limit. If the lower end is above the limit, the detector fails. Anything between is not settled, and no advantage is claimed.",
            "Then the capped change detector. False alarm rates must be within a factor of 1.5. An advantage needs the paired 95% range (whole inverters) for the detected share at 7 days above zero, or the whole range for the median delay sooner by at least the operator's margin with the share no lower.",
            "If the whole delay range lies on the near side of the margin, the answer is 'no gain as large as the operator's margin'. Anything else is 'not settled'."]
sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
now = lambda: dt.datetime.now(dt.timezone.utc)
plain = lambda x: re.sub(r"[^a-z0-9]+", "", unicodedata.normalize("NFKD", str(x)).casefold())
versions = lambda: dict(python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__, scipy=scipy.__version__)
number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


class Refused(SystemExit):
    def __init__(self, why): super().__init__(f"REFUSED: {why}")


def need(ok, why):
    if not ok: raise Refused(why)


def least_inverters(n):
    """Smallest number of inverters that must all differ one way before a whole-inverter resample excludes zero."""
    return next((d for d in range(1, n + 1) if (1 - d / n) ** n < .025), None)


def capped_cusum(f, slack, limit):
    """The fair rival. Same readings and same sum as detect_rules' change detector, but the sum stops at the alarm limit, so it falls silent once a loss ends. See docs/V6_CHALLENGE.md, finding 1."""
    y, ref = f.y.to_numpy(float), f.ref.to_numpy(float); short = 1 - y / np.where(ref > 0, ref, np.nan); k = np.isfinite(short) & (ref >= .1) & (y > STOP * ref)
    return seconds(f.index)[k], saturating_cusum(short[k], slack, limit)


# ---------- what must be known before the freeze
def canonical(site, facts):
    """One key per real site, whatever it is called. PVDAQ sites are keyed by their number, wherever it is written."""
    text = unicodedata.normalize("NFKD", f"{site} {facts['canonical_id']}").casefold(); seen = set(re.findall(r"\d+|[a-z]+", re.sub(r"[\u0300-\u036f]", "", text))) | {w for w in ("deseta",) if w in plain(text)}
    for w in seen & set(BARRED): raise Refused(f"{w}: {BARRED[w]}")
    need(re.fullmatch(r"[A-Za-z]+:[\w .-]+", str(facts["canonical_id"])), "canonical_id must read like 'pvdaq:1202' or 'owner:short name'")
    return "pvdaq1202" if "1202" in seen or "executivecampus" in plain(text) else plain(facts["canonical_id"])


def check_facts(site, F):
    miss = [k for k in FACTS if F.get(k) in (None, "") or (F[k] == [] and k != "exclusions")]; need(not miss, f"site facts missing: {', '.join(miss)}. Unknown is not a value: find them in documents, not in the outcomes.")
    key = canonical(site, F); ids, kw = F["inverter_ids"], F["capacity_kw"]
    need(isinstance(ids, list) and all(isinstance(x, str) and x.strip() for x in ids) and len({plain(x) for x in ids}) == len(ids), "inverter_ids must be a list of unique names, unique without case and punctuation too")
    need(len(ids) >= 4, "fewer than 4 inverters: no neighbours to compare with"); need(isinstance(kw, list) and len(kw) == len(ids), "capacity_kw needs one rating per inverter ID")
    need(all(number(x) and x > 0 for x in kw), "every rating must be a number above zero"); need(max(kw) <= 1.01 * min(kw), "the ratings differ: the DC label compares currents directly, so it needs like inverters")
    s = F["strings_per_inverter"]; need(number(s) and s == int(s) and 2 <= s <= 9, "one lost string must exceed the shipped 9.8% limit: 2 to 9 strings per inverter")
    need(F["step_s"] == 300, f"the detector counts 5 minute readings (step_s 300), the site declares {F['step_s']}"); need(F["power_unit"] == "kW" and F["current_unit"] == "A", "power_unit must be 'kW' and current_unit 'A': convert the files first, and say so")
    need(isinstance(F["documents"], dict) and all(plain(F["documents"].get(k) or "") not in {"", *NOT_A_PERSON} for k in ("step_s", "strings_per_inverter")), "documents must name the source of step_s and of strings_per_inverter. For PVDAQ 1202 both are still open questions")
    need(all(number(F[k]) and a <= F[k] <= b for k, a, b in (("lat", -66, 66), ("lon", -180, 180), ("tilt", 0, 90), ("azimuth", 0, 360))), "lat, lon, tilt or azimuth is out of range")
    try: off = zoneinfo.ZoneInfo(str(F["tz"])).utcoffset(dt.datetime(2020, 1, 1)).total_seconds() / 3600
    except (KeyError, ValueError, OSError): raise Refused(f"unknown time zone {F['tz']}")
    need(abs(off - F["lon"] / 15) <= 3, f"time zone {F['tz']} does not fit longitude {F['lon']}")
    for x in F["exclusions"]:
        try: ok = x["inverter"] in [None, *ids] and dt.date.fromisoformat(x["from"]) <= dt.date.fromisoformat(x["to"]) and str(x["reason"]).strip()
        except (KeyError, TypeError, ValueError): ok = False
        need(ok, "each exclusion needs inverter (an ID, or null for all), from, to (YYYY-MM-DD) and reason. Give [] if there are none")
    return key


def words(name): return [x for x in re.findall(r"[^\W\d_]+", re.sub(r"[\u0300-\u036f]", "", unicodedata.normalize("NFKD", str(name or ""))).lower()) if x not in {"dr", "mr", "mrs", "ms", "mx", "prof", "jr", "sr", "phd"}]


def same_person(a, b):
    """Word order, accents, titles, middle names and initials do not make a second person. Two people with one name are refused too: use another witness."""
    a, b = sorted((set(words(a)), set(words(b))), key=len); fits = lambda x: any(x == y or 1 in (len(x), len(y)) and x[0] == y[0] for y in b); return len(a & b) >= 2 or bool(a & b) and all(map(fits, a))


def person(name, what):
    w = words(name); need(len(w) >= 2 and not NOT_A_PERSON & set(w), f"{what} must be a person's full name, got {name!r}"); return w


def day_of(x, what):
    try: return dt.date.fromisoformat(str(x or ""))
    except ValueError: raise Refused(f"{what} has no YYYY-MM-DD date")


def check_margins(m, frozen):
    m = m or {}; need(all(number(m.get(k)) and m[k] > 0 for k in ("most_false_alarms_per_inverter_year", "fewest_days_sooner_that_matter")), "the operator's two margins must be numbers above zero, given before the freeze")
    person(m.get("given_by"), "margins given_by"); need(m.get("given_role") in ROLES["margins"], f"margins given_role must be one of {ROLES['margins']}"); need(day_of(m.get("given_on"), "margins given_on") <= frozen, "the margins are dated after the freeze")
    return {k: m[k] for k in ("most_false_alarms_per_inverter_year", "fewest_days_sooner_that_matter", "given_by", "given_role", "given_on")}


def used(key, facts, folder):
    """The earlier attempt at this site, or None. The same place under another name counts: 0.1 degrees is about 11 km, so a true neighbour is refused too."""
    for p in sorted(pathlib.Path(folder).glob("*.json")):
        x = json.loads(p.read_text())
        if x["key"] == key or abs(x["lat"] - facts["lat"]) < .1 and abs(x["lon"] - facts["lon"]) < .1: return x
    return None


def never_used(key, facts, folder):
    x = used(key, facts, folder); need(not x, x and f"this site was already scored on {x['started_utc']} ({x['site']}, {x['bundle']}). A second look is not blind.")


def bundle(site, facts, kind="FINAL", history_days=365, least_scored_days=90):
    spec, fit = json.loads((ROOT / SPEC).read_text()), json.loads((ROOT / "results/v6_1/detect/rules_ca_fit.json").read_text()); fair = json.loads((ROOT / "results/v6_1/challenge/rival_setting.json").read_text()); p = spec["neighbour"]["points"]["fa0.01"]; n = len(facts["capacity_kw"]); need_ = least_inverters(n)
    return dict(kind=kind, scope=SCOPE, frozen_utc=now().isoformat(timespec="seconds"), site=site, site_key=canonical(site, facts), facts=facts,
        primary="At this site, does the shipped rule stay under the operator's false alarm limit, and does it detect more labelled lost strings within 7 days than a change detector whose sum is capped at its own limit, or detect them sooner by the operator's margin?",
        decision=DECISION, secondary=["The conventional alarm: 10% under neighbours for 15 minutes", "The change detector first planned for v6, whose sum could climb to 20. Beating only this one is not a win", "Detection by the notices a user would get (one per 24 hours) instead of every reading over the limit", "Each inverter's power over its own usual share of its neighbours in the history period. The app does not do this"],
        methods=dict(capped_cusum=dict(score="capped_cusum", slack=fair["slack"], threshold=fair["limit"], from_="results/v6_1/challenge/rival_setting.json: " + fair["chosen_on"]), shipped=dict(score=f"median{p['window']}", threshold=p["threshold"], from_="app/data/v6_1/detector.json, fa0.01"), cusum=dict(score="cusum", threshold=float(np.median(list(fit["cusum"]["fa0.01"]["thresholds"].values()))), from_="median of the four California fold thresholds, fit period, slack 0.05"), conventional=dict(score="fixed", threshold=.10, from_="fixed by definition")),
        weights="The shipped rule has no trained weights. Its window and threshold are above. Models A and B are not used.",
        data_rules=dict(step_s=300, history_days=history_days, least_scored_days=least_scored_days, least_shared_times=.9, least_history_share=.5, missing_days_that_break_a_run=GAP, rating_share_in_strong_sun=[.2, 1.3], implied_volts=[100, 1500], most_power_at_night=.01, least_usable_readings_a_day=USABLE, most_steps_between_the_clocks=1,
            power="AC kW over the inverter's rating, as in the app. No per-inverter rescaling: the shipped detector has none, and the rival's setting was chosen without it.",
            neighbours="Median of the 8 inverters nearest by number, 3 or more present, target left out.", exclusions="Readings of the declared periods are blanked in both files before anything is computed.",
            label=f"Daily median of the inverter's DC current over the median of all inverters, while that median is {BAND[0]:.1%} to {BAND[1]:.1%} of its own 99.5th percentile in the history period (8 to 45 A in California), 6 or more readings. A lost string is 8 or more read days within -0.033 and +0.037 of (S-1)/S after 3 healthy days, as in California (S = 6). 3 missing days in a row end a run. A day without a ratio is unknown. The detector never reads DC current. A healthy day counts only if the detector had {USABLE} readings it could use (one hour). Otherwise it is unknown: a detector that saw nothing was not quiet.",
            history="An inverter with a DC ratio on under half of the history days is left out of the count and named."),
        sample=dict(inverters=n, inverters_that_must_differ_one_way=need_, expected_losses="California had 19 losses in 24 inverters over 2.4 years: 0.33 per inverter-year. Another site can differ a lot.", warning=f"With {n} inverters, at least {need_} must differ in one direction before the interval can exclude zero. In California both methods found 19 of 19 and tied on delay (0.1 hours apart), so no win is expected. What this test can settle is whether the false alarm rate holds at a second site."),
        code={f: sha(ROOT / f) for f in CODE}, versions=versions())


def freeze(site, facts, home=HOME / "blind", margins=None, kind="FINAL", **kw):
    key = check_facts(site, facts); m = check_margins(margins, now().date()) if kind == "FINAL" else dict(most_false_alarms_per_inverter_year=5., fewest_days_sooner_that_matter=.5, note="Made up for the rehearsal. No operator gave them.")
    if kind == "FINAL": never_used(key, facts, LOCKS)
    B = dict(bundle(site, facts, kind, **kw), margins=m); d = pathlib.Path(home) / f"{now():%Y-%m-%d}_{re.sub(r'[^A-Za-z0-9]+', '_', site)}"
    need(not d.exists(), f"{d} already exists. A bundle is never replaced.")
    save(d / "bundle.json", B); h = sha(d / "bundle.json"); (d / "bundle.sha256").write_text(h + "\n"); (d / "UNSCORED").write_text("Never scored. The runner renames this file before it opens any data.\n")
    save(d / "approval_blank.json", dict(approved_by="", role="", date="", site=site, bundle_sha256=h)); save(d / "custody_blank.json", dict(held_by="", role="", date="", site=site, bundle_sha256="", note="The witness works out the SHA-256 of their own copy of bundle.json and writes it here, with the day they received it.")); return d


# ---------- what must hold before any reading is opened
def signed(path, kind, field, B, h):
    """An approval or a custody note: a named person, an allowed role, a date from the freeze to today, this site and this bundle's hash."""
    need(path and pathlib.Path(path).is_file(), f"no {kind} file")
    try: a = json.loads(pathlib.Path(path).read_text()); a.get
    except (ValueError, AttributeError) as e: raise Refused(f"{kind} is not readable ({e})")
    person(a.get(field), f"{kind} {field}"); need(a.get("role") in ROLES[kind], f"{kind} role must be one of {ROLES[kind]}, got {a.get('role')!r}"); day = day_of(a.get("date"), kind)
    need(dt.date.fromisoformat(B["frozen_utc"][:10]) - dt.timedelta(1) <= day <= now().date() + dt.timedelta(1), f"{kind} date {day} is before the freeze or in the future")      # a day of slack for time zones
    need(a.get("bundle_sha256") == h and a.get("site") == B["site"], f"{kind} is for another bundle or site"); return a


def check_bundle(d):
    d = pathlib.Path(d); need((d / "bundle.json").is_file() and (d / "bundle.sha256").is_file(), "no frozen bundle here")
    h = sha(d / "bundle.json"); need(h == (d / "bundle.sha256").read_text().strip(), "bundle.json changed after it was frozen")
    B = json.loads((d / "bundle.json").read_text()); bad = [f for f in {*CODE, *B["code"]} if not (ROOT / f).is_file() or sha(ROOT / f) != B["code"].get(f)]
    need(not bad, f"files changed since the freeze: {', '.join(sorted(bad))}"); v = versions(); need(B["versions"] == v, f"software changed since the freeze: {B['versions']} is now {v}")
    need((d / "UNSCORED").is_file(), "no UNSCORED marker: this bundle was already used"); need(check_facts(B["site"], B["facts"]) == B["site_key"], "the site key does not fit the facts"); return B, h


def check_layout(path, F):
    """Header and time column only, never a reading. A wrong file must not use up the attempt. Returns the times."""
    with open(path, newline="", encoding="utf-8-sig") as f: cols = [c.strip() for c in next(csv.reader(f), [])][1:]
    need(len(cols) == len(F["inverter_ids"]), f"{path.name}: {len(cols)} inverter columns, {len(F['inverter_ids'])} declared"); need(len(set(cols)) == len(cols), f"{path.name}: two columns have one name")
    need(cols == F["inverter_ids"], f"{path.name}: the columns must be the declared inverter IDs in the declared order, got {cols}")
    raw = pd.read_csv(path, usecols=[0], dtype=str).iloc[:, 0].str.strip(); need(len(raw) and raw.str.contains(r"(?:[+-]\d\d:?\d\d|Z)$", na=False).all(), f"{path.name}: every time needs a UTC offset")
    try: t = pd.DatetimeIndex(pd.to_datetime(raw, utc=True, format="ISO8601"))
    except ValueError as e: raise Refused(f"{path.name}: unreadable times ({e})")
    o = raw.str.extract(r"([+-])(\d\d):?(\d\d)$").fillna({0: "+", 1: "0", 2: "0"}); o = np.where(o[0] == "-", -1, 1) * (o[1].astype(int) * 60 + o[2].astype(int)); local = (t.tz_convert(F["tz"]).tz_localize(None) - t.tz_localize(None)) / pd.Timedelta("1min")
    need((o == 0).all() or (o == local.to_numpy()).all(), f"{path.name}: the UTC offsets do not fit the declared time zone {F['tz']}"); need(t.is_unique and t.is_monotonic_increasing, f"{path.name}: times repeat or run backwards")
    step = pd.Series(t).diff().median(); need(step == pd.Timedelta("5min"), f"{path.name}: the detector counts 5 minute readings, this file steps by {step}"); need((t.as_unit("s").asi8 % 300 == 0).all(), f"{path.name}: some times are off the 5 minute grid"); return t


def check_files(files, B):
    need(all(f.is_file() for f in files), "power.csv or dc_current.csv is missing. Nothing was opened, the attempt is not used."); a, b = (check_layout(f, B["facts"]) for f in files); D = B["data_rules"]; both = a.intersection(b)
    need(len(both) >= D["least_shared_times"] * max(len(a), len(b)), f"power.csv and dc_current.csv share only {len(both)} of {max(len(a), len(b))} times"); days = (both[-1] - both[0]).days
    need(days >= D["history_days"] + D["least_scored_days"], f"{days} days: shorter than the {D['history_days']} days of history and {D['least_scored_days']} scored days, nothing could be judged")


def take_site(B, d, folder):
    """The one attempt at this site, for every bundle, folder and spelling. The flock makes look-then-create one step, O_EXCL refuses a second file even without it."""
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / ".guard", "w") as g:
        fcntl.flock(g, fcntl.LOCK_EX); never_used(B["site_key"], B["facts"], folder)
        try: f = os.open(folder / f"{B['site_key']}.json", os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError: raise Refused("this site was already scored. A second look is not blind.")
        with os.fdopen(f, "w") as o: json.dump(dict(key=B["site_key"], site=B["site"], lat=B["facts"]["lat"], lon=B["facts"]["lon"], bundle=str(d.resolve()), started_utc=now().isoformat(timespec="seconds")), o, indent=1); o.flush(); os.fsync(o.fileno())


# ---------- the run. science/v6/eval_parity.py calls prepare() and crossings() on California, so what is tested is what is frozen
def prepare(P, el, az, day, history=None):
    """{unit: frame} as common.stream makes it for the shipped detector: power over rating, neighbour median and spread. P: columns 0 to n-1 on a full 5 minute grid.
    history: mask of the history period. Only the sensitivity uses it: each inverter over its own median share of its neighbours there."""
    n = P.shape[1]; near = lambda X, u: X.iloc[:, peers_of(u, n)]; ref = lambda X, u: near(X, u).median(axis=1).where(near(X, u).notna().sum(axis=1) >= 3); share = None
    if history is not None: share = [float((P.iloc[:, u] / r.where(r >= .1))[history].median()) for u in range(n) for r in [ref(P, u)]]; P = P / share
    F = {}
    for u in range(n): q = near(P, u); F[u] = pd.DataFrame(dict(y=P.iloc[:, u].astype(float), ref=ref(P, u), spread=q.quantile(.75, axis=1) - q.quantile(.25, axis=1), light=np.nan, t_mod=np.nan, el=el, az=az, v=np.nan, day=np.asarray(day).astype(str)), index=P.index)
    return F, share


def crossings(F, methods):
    """{method: {unit: every decision time over its limit}}. A decision is the END of the newest reading. Nothing is latched here."""
    al = {m: {} for m in methods}
    for u, f in F.items():
        S = rule_scores(f); q = methods["capped_cusum"]; S["capped_cusum"] = capped_cusum(f, q["slack"], q["threshold"])
        for m, c in methods.items(): t, v = S[c["score"]]; al[m][u] = pd.to_datetime(t[v >= c["threshold"]] + 300, unit="s", utc=True)
    return al


def clock_gap(P, I, most=48):
    """Steps by which the current runs behind the power, where the two medians agree best."""
    p, i = P.median(axis=1), I.median(axis=1); c = {k: p.corr(i.shift(-k)) for k in range(-most, most + 1)}; return 0 if all(map(np.isnan, c.values())) else max(c, key=lambda k: np.nan_to_num(c[k], nan=-1))      # nothing to compare is judged later, as no evidence


def usable(F):
    """Readings the detector could use, for each local day (rows) and inverter (columns)."""
    x = pd.DataFrame({u: f.day.loc[neighbour(f).index].value_counts().reindex(f.day.unique(), fill_value=0) for u, f in F.items()}); x.index = pd.to_datetime(x.index); return x


def notices(al):
    """What a user would get: the first moment over the limit, then silence for 24 hours."""
    return {m: {u: M.latch(list(t), pd.Timedelta(hours=M.LATCH)) for u, t in a.items()} for m, a in al.items()}


def daily_ratio(I, day, old, strings, band=None):
    """Daily DC ratio of each inverter, and the range that means one lost string."""
    med = I.median(axis=1); top = med[old].quantile(.995); a, b = band or BAND; k = (med > a * top) & (med < b * top); g = I.div(med, axis=0).where(k).groupby(day); lv = (strings - 1) / strings; return g.median().where(g.count() >= 6), dict(lo=lv - .033, hi=lv + .037)


def false_rate(T):
    """False alarms per inverter-year, or None when no healthy inverter-day supports it. Range: the wider of exact Poisson and whole inverters."""
    k, days = int(T["false"].sum()), int(T.healthy_days.sum())
    if not days: return None
    a, b = (chi2.ppf(.025, 2 * k) / 2 if k else 0., chi2.ppf(.975, 2 * k + 2) / 2); c = M.boot(T, "unit", M.rate)["ci95"] or [np.inf, -np.inf]; return dict(false_alarms=k, healthy_inverter_days=days, per_inverter_year=k / days * 365, ci95=[float(min(a / days, c[0]) * 365), float(max(b / days, c[1]) * 365)])


def table(w, E, days):
    """eval_metrics.summary with every number that has no support as None."""
    s = M.summary(*w) if E else dict(false_per_healthy_day=M.rate(w[1]), false_alarms=int(w[1]["false"].sum()), alarms_on_unknown_days=int(w[1].unknown.sum()))
    if not days: s.update({k: None for k in ("false_per_healthy_day", "false_alarms", "false_with_full_stop", "false_day_before_onset", "precision_known_days", "precision_if_unknown_all_false") if k in s})
    elif E and not s["alarms_in_loss"] + s["false_alarms"]: s.update(precision_known_days=None, precision_if_unknown_all_false=None)
    return s


def judge(fa, c, margins):
    """DECISION, in code. fa: false_rate of the shipped rule. c: compare(shipped, capped), or None without a loss."""
    if fa is None: return "unscorable: no healthy inverter-day, so no false alarm rate exists", False
    most, m = margins["most_false_alarms_per_inverter_year"], margins["fewest_days_sooner_that_matter"]; lo, hi = fa["ci95"]
    if lo > most: return "fails: more false alarms than the operator accepts", True
    if c is None: return f"unscorable: no labelled loss at this site, so detection cannot be judged. The false alarm limit is {'met' if hi <= most else 'not settled'}", False
    if hi > most: return "no verdict: the false alarm limit is not settled", True
    if not c["matched"]: return "limit met. The two methods' false alarm rates are too far apart to compare detection", True
    d, s = c["median_delay_difference_days"], c["detected_7d_difference"]
    if d["ci95"] is None: return "limit met. Losses on one inverter only: no range, so no comparison", True
    if s["ci95"][0] > 0 or d["ci95"][1] <= -m and s["value"] >= 0: return "limit met, and an advantage over the capped change detector", True
    return ("limit met. No gain in delay as large as the operator's margin" if d["ci95"][0] > -m else "limit met. Whether there is a gain as large as the operator's margin is not settled"), True


def grid(path, ids):
    x = pd.read_csv(path, index_col=0); x.index = pd.to_datetime(x.index, utc=True, format="ISO8601"); x.columns = [c.strip() for c in x.columns]; x = x[ids].astype(float); x.columns = range(len(ids)); return x.resample("5min").mean()


def evaluate(B, data):
    F, D, tz, ids = B["facts"], B["data_rules"], B["facts"]["tz"], B["facts"]["inverter_ids"]; n = len(ids); P = grid(data / "power.csv", ids) / np.array(F["capacity_kw"], float); I = grid(data / "dc_current.csv", ids).reindex(P.index)
    day = P.index.tz_convert(tz).tz_localize(None).normalize(); t0 = day[0] + pd.Timedelta(days=D["history_days"]); el, az, _, _ = sun(P.index, dict(F), 5); old = np.asarray(day < t0)
    for x in F["exclusions"]: k = (day >= x["from"]) & (day <= x["to"]); c = slice(None) if x["inverter"] is None else ids.index(x["inverter"]); P.loc[k, c] = np.nan; I.loc[k, c] = np.nan
    # Units and clock, on the history period only. A wrong file here costs the attempt: the readings are open by now.
    top = float(P[old].quantile(.995).median()); a, b = D["rating_share_in_strong_sun"]
    if not a <= top <= b: raise ValueError(f"power reaches {top:.3g} of the rating in strong sun, not {a} to {b}: kW, or the ratings, are wrong")
    lit = P[old] > .3; volts = (1000 * P[old] * np.array(F["capacity_kw"], float) / I[old]).where(lit).stack(); a, b = D["implied_volts"]
    if len(volts) and not a <= volts.median() <= b: raise ValueError(f"power over current is {volts.median():.3g} V, not {a} to {b}: the current is not in A, or the files are mixed up")
    night = float((P[old & (el < -6)] > .02).stack().mean()) if (old & (el < -6)).any() else 0.
    if night > D["most_power_at_night"]: raise ValueError(f"{night:.0%} of the readings make power at night: the clock, the time zone or the place is wrong")
    late = clock_gap(P[old], I[old])
    if abs(late) > D["most_steps_between_the_clocks"]: raise ValueError(f"the current fits the power best when moved by {5 * late} minutes: the files are on two clocks")
    L, level = daily_ratio(I, day, old, F["strings_per_inverter"]); known = L[L.index < t0].notna().sum() / D["history_days"]; out_ = [u for u in range(n) if known[u] < D["least_history_share"]]; units = [u for u in range(n) if u not in out_]
    G = [dict(id=f"{ids[r.circuit]}:{r.start:%Y-%m-%d}", unit=int(r.circuit), start=r.start, end=r.end, ended=r.ended, start_uncertain_days=int(r.start_uncertain_days)) for r in gap_episodes(L[units], D["missing_days_that_break_a_run"], **level).itertuples()] if units else []
    E = [e for e in G if e["start"] >= t0]; K = gap_days(L, G, t0, day[-1])[units]; X = prepare(P, el, az, day)[0]; blind = (K == "healthy") & (usable(X).reindex(index=K.index, columns=K.columns, fill_value=0) < D["least_usable_readings_a_day"]); K = K.mask(blind, "unknown"); days = {k: int((K == k).sum().sum()) for k in ("healthy", "loss", "unknown")}
    al = crossings(X, B["methods"]); score_ = lambda x: {m: M.score_ca(a, E, K, tz=tz) for m, a in x.items()} if units else {}; W = score_(al); N = score_(notices(al)); own = score_(crossings(prepare(P, el, az, day, old)[0], B["methods"]))
    out = dict(scope=SCOPE, losses=len(E), inverters_with_a_loss=len({x["unit"] for x in E}), healthy_inverter_days=days["healthy"], loss_inverter_days=days["loss"], unknown_inverter_days=days["unknown"], healthy_days_the_detector_could_not_judge=int(blind.sum().sum()), left_out_for_too_little_history=[ids[u] for u in out_], scored_from=str(t0.date()), scored_to=str(day[-1].date()), every_label=[{k: str(v.date()) if k in ("start", "end") else v for k, v in e.items()} for e in G])
    fa = {m: false_rate(w[1]) for m, w in W.items()}; both = bool(E and days["healthy"]); pair = lambda X, m: M.compare(X["shipped"], X[m]) if both else None; ship = fa.get("shipped"); out["false_alarms"] = fa or None
    out["methods"] = {m: table(w, E, days["healthy"]) for m, w in W.items()}; out["primary"], out["against_first_planned_change_detector"], out["against_conventional"] = (pair(W, m) for m in ("capped_cusum", "cusum", "conventional"))
    out["by_notices_only"] = dict(methods={m: table(w, E, days["healthy"]) for m, w in N.items()}, primary=pair(N, "capped_cusum")); out["each_inverter_over_its_own_usual_share"] = dict(methods={m: table(w, E, days["healthy"]) for m, w in own.items()}, primary=pair(own, "capped_cusum"))
    out["false_alarms_per_inverter_year"] = ship and ship["per_inverter_year"]; out["operator_limit_met"] = None if ship is None else True if ship["ci95"][1] <= B["margins"]["most_false_alarms_per_inverter_year"] else False if ship["ci95"][0] > B["margins"]["most_false_alarms_per_inverter_year"] else None
    out["verdict"], out["judged"] = judge(ship, out["primary"], B["margins"])
    if E: out["every_loss"] = {m: w[0].drop(columns="fired_before").replace(np.inf, None).to_dict("records") for m, w in W.items()}
    out["every_inverter"] = {m: w[1].assign(inverter=[ids[u] for u in w[1].unit]).to_dict("records") for m, w in W.items()}; return out


def score(d, data, approval=None, custody=None, rehearsal=False):
    d, data = pathlib.Path(d), pathlib.Path(data); B, h = check_bundle(d); need(rehearsal == (B["kind"] == "REHEARSAL"), "a rehearsal bundle cannot score real data, and a final bundle cannot be rehearsed")
    folder = d.resolve().parent / "locks" if rehearsal else LOCKS; never_used(B["site_key"], B["facts"], folder); who = held = "none: rehearsal on made-up data"
    if not rehearsal: who, held = signed(approval, "approval", "approved_by", B, h), signed(custody, "custody", "held_by", B, h); need(not same_person(who["approved_by"], held["held_by"]), "the witness must be another person than the approver")
    files = [data / "power.csv", data / "dc_current.csv"]; check_files(files, B)
    take_site(B, d, folder); os.rename(d / "UNSCORED", d / "SCORED")                  # both BEFORE any reading is opened: a crash or a bad result cannot be tried again
    R = dict(label="REHEARSAL ON MADE-UP DATA. NOT A RESULT." if rehearsal else "Blind test, scored once", scope=SCOPE, site=B["site"], bundle_sha256=h, approval=who, custody=held, started_utc=now().isoformat(timespec="seconds"), status="started"); save(d / "result.json", R)
    try: R["data_sha256"] = {f.name: sha(f) for f in files}; R["result"] = evaluate(B, data); R["status"] = "finished" if R["result"]["judged"] else "UNSCORABLE. The attempt is used up and this record is kept"
    except BaseException as e: R.update(status="FAILED. The attempt is used up and this record is kept", result=None, error=repr(e), traceback=traceback.format_exc())
    R["ended_utc"] = now().isoformat(timespec="seconds"); save(d / "result.json", R); return R


def exit_code(r): return {"finished": 0, "UNSCORABLE": 3}.get(r["status"].split(".")[0], 1)


def made_up(folder, days=150, n=6, seed=1, loss=(2, 90, 40)):
    """A pretend plant with one lost string on inverter 3. Every number is invented by this function. loss None: no lost string."""
    folder.mkdir(parents=True, exist_ok=True); r = np.random.default_rng(seed); t = pd.date_range("2030-03-01", periods=days * 288, freq="5min", tz="Etc/GMT+5"); x = np.clip(np.sin((np.arange(len(t)) % 288 - 72) / 144 * np.pi), 0, None); cloud = np.repeat(r.uniform(.4, 1, days * 24), 12); base = (x * cloud)[:, None] * (1 + r.normal(0, .01, (len(t), n))); ids = [f"inv{i + 1}" for i in range(n)]
    if loss: u, a, k = loss; base[a * 288:(a + k) * 288, u] *= 5 / 6
    for name, scale in (("power", 7.), ("dc_current", 24.)): pd.DataFrame((base * scale).round(3), index=t, columns=ids).to_csv(folder / f"{name}.csv", index_label="time")
    return dict(canonical_id="madeup:plant", inverter_ids=ids, lat=40., lon=-75., tilt=10, azimuth=180, tz="Etc/GMT+5", capacity_kw=[8.] * n, strings_per_inverter=6, step_s=300, power_unit="kW", current_unit="A", documents=dict(step_s="made_up()", strings_per_inverter="made_up()"), exclusions=[])


SHORT = dict(kind="REHEARSAL", history_days=60, least_scored_days=60)


def dry_run(home=HOME / "rehearsal"):
    """Refusals, then one pass, then the refusals to go twice."""
    run = pathlib.Path(home) / f"{now():%Y%m%dT%H%M%S}"; data = run / "made_up_data"; facts = made_up(data); log = []
    def tries(what, fn):
        try: r = fn(); log.append(dict(step=what, outcome=r["status"], label=r["label"], verdict=(r["result"] or {}).get("verdict")) if isinstance(r, dict) else dict(step=what, outcome="frozen"))
        except Refused as e: log.append(dict(step=what, outcome=str(e)))
    d = freeze("REHEARSAL made-up plant", facts, home=run, **SHORT); twin = freeze("Rehearsal, the made-up plant again", {**facts, "canonical_id": "MadeUp: PLANT"}, home=run / "other_folder", **SHORT); os.rename(twin, run / "twin")
    tries("final bundle without the operator's margins", lambda: freeze("REHEARSAL final-type bundle", facts, home=run)); swap = data / "dc_current.csv"; keep = swap.read_text(); swap.write_text(keep.replace("inv1,inv2", "inv2,inv1", 1)); tries("two current columns swapped", lambda: score(d, data, rehearsal=True)); swap.write_text(keep)
    p = d / "bundle.json"; keep = p.read_text(); p.write_text(keep + " "); tries("bundle edited by one space", lambda: score(d, data, rehearsal=True)); p.write_text(keep)
    tries("rehearsal bundle, made-up data", lambda: score(d, data, rehearsal=True)); tries("same bundle again", lambda: score(d, data, rehearsal=True)); tries("same site, other bundle, other spelling", lambda: score(run / "twin", data, rehearsal=True))
    for x in data.iterdir(): x.unlink()      # 5 MB of pretend readings, rebuilt by made_up()
    save(run / "REHEARSAL_LOG.json", dict(note="REHEARSAL ON MADE-UP DATA. Not a result. No real site, person or approval is involved.", steps=log)); return run, log, json.loads((d / "result.json").read_text())


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("--dry-run", action="store_true"); s = a.add_subparsers(dest="cmd"); read = lambda p: json.loads(pathlib.Path(p).read_text())
    f = s.add_parser("freeze"); f.add_argument("--site", required=True); f.add_argument("--facts", required=True); f.add_argument("--margins", required=True, help="JSON file with the operator's own dated answers")
    g = s.add_parser("score"); g.add_argument("bundle"); g.add_argument("--approval"); g.add_argument("--custody"); g.add_argument("--data", required=True); o = a.parse_args()
    if o.dry_run: run, log, r = dry_run(); print(json.dumps(log, indent=1)); print(r["label"], r["status"], r.get("error", ""), json.dumps((r.get("result") or {}).get("methods", {}).get("shipped", {}))); print(run); sys.exit(exit_code(r))
    elif o.cmd == "freeze": d = freeze(o.site, read(o.facts), margins=read(o.margins)); print(d, (d / "bundle.sha256").read_text())
    elif o.cmd == "score": r = score(o.bundle, o.data, o.approval, o.custody); print(r["label"], r["status"], r.get("error", ""), json.dumps((r["result"] or {}).get("verdict"))); sys.exit(exit_code(r))
    else: a.print_help(); sys.exit(2)
