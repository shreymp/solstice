"""CloudProbe v4 study: what counts as a stop episode, an apparent clearing, a documented return and a repeat. Pure functions, no files.

Written for the separate v4 study (docs/V4_STUDY.md). Policy version 3, Model B and the frozen benchmark are not touched.
Every number is a parameter in DEFAULT so a sensitivity run can change it.

  stop interval     target reads under 2% of rating while the peer median is at least 30% (both finite)
  stop run          at least 3 stop intervals in a row. Its third interval is the ALERT time. A missing reading breaks a run.
  apparent clearing the first 6 intervals (30 minutes) in a row at or above 50% of the peers while the peers make at least 10%. This
                    can happen under cloud, so it proves nothing. The decision is taken at its end (`clear`). Nothing later is used
                    to choose retests.
  documented return 6 intervals in a row at or above 80% of the peers while the peers make at least 30%: the inverter ran normally in
                    light strong enough that the stop would have shown. Only a documented return ends an episode.
  episode           first stop run to its documented return. Stop runs after an apparent clearing but before the documented return are
                    the SAME episode: the original stop continuing, not a new stop.
  distinct episode  the next episode can only begin with a stop run at or after the previous documented return.
  stopped again     a later stop run in (clear, close + 7 days]. `continued` if it falls before the documented return of the same
                    episode, `new episode` if it falls after it. Recurrence labels use only the second kind.
"""
import numpy as np

DEFAULT = dict(stop_level=0.02, stop_peer=0.30, stop_run=3, ret_ratio=0.50, ret_peer=0.10, ret_run=6, doc_ratio=0.80, doc_peer=0.30, doc_run=6)
HORIZON_STEPS = 7 * 288


def peer_median(A, i, count=8, min_peers=3):
    """Median of the target's nearest `count` peers by circuit number, target excluded, NaN with fewer than `min_peers`.
    Same peer rule as the app (app/src/lib/expected.js peersOf)."""
    n = A.shape[1]
    peers = sorted(sorted((j for j in range(n) if j != i), key=lambda j: (abs(j - i), j))[:count])
    X = A[:, peers]
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            med = np.nanmedian(X, axis=1)
    return np.where(np.isfinite(X).sum(1) >= min_peers, med, np.nan), peers


def assert_regular(ns, step_ns=300 * 10**9):
    """The grid must have no repeated or skipped time stamps. `ns` are integer nanoseconds."""
    d = np.diff(np.asarray(ns, np.int64))
    if len(d) and not (d == step_ns).all():
        raise ValueError(f"grid is not regular: {int((d == 0).sum())} repeated and {int((d > step_ns).sum())} skipped time stamps")


def first_run(mask, start, n):
    """Index of the first interval of the first run of at least n True values at or after `start`, or None."""
    i, size = start, len(mask)
    while i < size:
        if not mask[i]:
            i += 1; continue
        j = i
        while j < size and mask[j]:
            j += 1
        if j - i >= n:
            return i, j
        i = j
    return None


def stop_runs(y, m, p=DEFAULT):
    """Alert index of every stop run, in order (a run is counted once, at its third interval)."""
    y, m = np.asarray(y, float), np.asarray(m, float)
    stop = np.isfinite(y) & np.isfinite(m) & (y < p["stop_level"]) & (m >= p["stop_peer"]); out, at = [], 0
    while (s := first_run(stop, at, p["stop_run"])) is not None:
        out.append(s[0] + p["stop_run"] - 1); at = s[1]
    return out


def episodes(y, m, p=DEFAULT):
    """y: target on a regular grid (NaN missing). m: peer median on the same grid (NaN where fewer than 3 peers).
    One dict per episode, index positions on that grid. restart/clear: the first apparent clearing (None if there was none).
    doc_restart/doc_end: the documented return (None if the data end first)."""
    y, m = np.asarray(y, float), np.asarray(m, float)
    fin = np.isfinite(y) & np.isfinite(m); r_ = np.where(fin, m, 1)
    stop = fin & (y < p["stop_level"]) & (m >= p["stop_peer"])
    weak = fin & (m >= p["ret_peer"]) & (y >= p["ret_ratio"] * r_)
    doc = fin & (m >= p["doc_peer"]) & (y >= p["doc_ratio"] * r_)
    out, at = [], 0
    while (s := first_run(stop, at, p["stop_run"])) is not None:
        w, d = first_run(weak, s[0], p["ret_run"]), first_run(doc, s[0], p["doc_run"])
        out.append(dict(first_stop=s[0], alert=s[0] + p["stop_run"] - 1, restart=None if w is None else w[0], clear=None if w is None else w[0] + p["ret_run"],
                        doc_restart=None if d is None else d[0], doc_end=None if d is None else d[0] + p["doc_run"]))
        if d is None:
            break
        at = d[0] + p["doc_run"]
    return out


def follow_up(y, m, start, step_el_ok, steps=HORIZON_STEPS, min_chances=24, min_seen=0.8):
    """Could a new stop have been seen in the 7 days after `start`? A chance is an interval in which the peers make at least 30%
    and the sun is up. Known only if there were at least `min_chances` of them and the target was read in at least 80%.
    Returns (known, chances, seen_share). A stop that WAS seen makes the follow-up known whatever the coverage."""
    a, b = start, start + steps
    if b > len(y):
        return False, 0, float("nan")
    c = np.isfinite(m[a:b]) & (m[a:b] >= 0.30) & step_el_ok[a:b]
    n = int(c.sum())
    seen = float(np.isfinite(y[a:b])[c].mean()) if n else float("nan")
    return bool(n >= min_chances and seen >= min_seen), n, seen


if __name__ == "__main__":   # assert-based self-check, see also tests/test_v4_episodes.py
    z = np.zeros(40); m = np.full(40, 0.6)
    y = z.copy(); y[10:] = 0.6                      # stops for 10, then returns for good
    e = episodes(y[:10].tolist() + y[10:].tolist(), m)
    assert e == [dict(first_stop=0, alert=2, restart=10, clear=16, doc_restart=10, doc_end=16)], e
    print("ok")
