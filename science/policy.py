"""Choose WHEN a retest would tell a repair from a hidden loss. app/src/lib/policy.js mirrors this file (parity tested).

Four explanations of an alert, each with its own prediction of what the target would still be missing later:
  H1 fixed share    a string or module is out: the same fraction is missing in any light
  H2 blocked beam   a shadow: the missing fraction shrinks with the direct-beam share, and moves with the sun
  H3 grows with current   a resistive fault: the missing fraction shrinks as output falls
  H4 trips above a level   the inverter stops in strong light and runs normally below it: nothing is missing in dim light
An interval can test an explanation only if the power it predicts lies below the healthy band. The selector gets the
target's history up to the review moment, then only neighbours, sun position and light. It has no argument through
which a later target reading could enter.
"""
import numpy as np

SUN_NEAR, NEED, WIN, OK_RATIO, LEVEL_Q = 5.0, 5, 6, 0.95, 0.25   # degrees; 5 of 6 five-minute intervals; frozen in PROTOCOL Part 2


def sun_gap(el, az, el0, az0):
    """Great-circle distance in degrees between two sun positions."""
    a, b = np.radians(el), np.radians(el0)
    c = np.sin(a) * np.sin(b) + np.cos(a) * np.cos(b) * np.cos(np.radians(az - az0))
    return np.degrees(np.arccos(np.clip(c, -1, 1)))


def predicted_loss(ev, t, m, beam, el, az):
    """ev: past intervals where the loss was seen, as arrays t, loss, m, beam, el, az. beam: direct share 0-1, NaN if
    unknown. Returns the fraction still missing at each t under H1, H2, H3, H4. H2 is NaN away from every sun position where
    the loss has been seen, because a shadow says nothing there."""
    t = np.asarray(t)
    seen = ev["t"][None, :] < t[:, None]
    d = np.array([np.median(ev["loss"][k]) if k.any() else np.nan for k in _steps(seen)])[_inv(seen)]
    slope = np.array([np.median((ev["loss"] / ev["m"])[k]) if k.any() else np.nan for k in _steps(seen)])[_inv(seen)]
    near = seen & np.isfinite(ev["beam"])[None, :] & (sun_gap(np.asarray(el)[:, None], np.asarray(az)[:, None], ev["el"][None, :], ev["az"][None, :]) <= SUN_NEAR)
    h2 = np.full(len(t), np.nan)
    for i in np.flatnonzero(near.any(1)):
        k = near[i]
        h2[i] = np.median(ev["loss"][k] * np.clip(beam[i] / np.maximum(ev["beam"][k], .05), 0, 1))
    level = np.array([np.quantile(ev["m"][k], LEVEL_Q) if k.any() else np.nan for k in _steps(seen)])[_inv(seen)]
    return np.column_stack([d, h2, np.minimum(slope * m, d), np.where(np.asarray(m) >= level, d, 0.0)])


def _steps(seen):
    """Evidence only grows with time, so each distinct count needs one calculation."""
    n = seen.sum(1)
    return [np.arange(seen.shape[1]) < c for c in np.unique(n)]


def _inv(seen):
    return np.unique(seen.sum(1), return_inverse=True)[1]


def can_test(ev, t, m, lo, hi, beam, el, az):
    """True where even the most generous healthy reading, minus the predicted loss, falls below the healthy band."""
    L = predicted_loss(ev, t, m, beam, el, az)
    with np.errstate(invalid="ignore"):
        return (1 - L) * np.asarray(hi)[:, None] < np.asarray(lo)[:, None]


def windows(q, day, need=NEED, win=WIN):
    """End index of the first qualifying window on each day, given a boolean per interval on a complete grid."""
    c = np.convolve(q.astype(int), np.ones(win, int))[: len(q)]
    ok = (c >= need) & q
    ok[win - 1:] &= day[win - 1:] == day[: len(q) - win + 1]
    ok[: win - 1] = False
    out, seen = [], set()
    for i in np.flatnonzero(ok):
        if day[i] not in seen:
            seen.add(day[i]); out.append(i)
    return out


def judge(y, lo, q, end, need=NEED, win=WIN):
    """Read the target only now. 'back' if it sits above the band's floor in `need` qualified intervals, 'low' if it is
    below it in `need`, otherwise 'mixed'."""
    s = slice(end - win + 1, end + 1)
    k = q[s] & np.isfinite(y[s])
    above, below = int((k & (y[s] >= lo[s])).sum()), int((k & (y[s] < lo[s])).sum())
    return "back" if above >= need else "low" if below >= need else "mixed"
