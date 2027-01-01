"""The scoring rules' fingerprints. The dated locks of the first v6 (results/v6/eval/protocol_lock.json) are read only: nothing here writes them.
usage: eval_lock.py check                 old lock against archive/v6.0, current files against the amendment
       eval_lock.py amend "reason"        write results/v6_1/eval/amendment_lock.json. The lead runs this last. An earlier entry is kept, a new one is added."""
import datetime as dt, hashlib, json, sys
from common import OLD, OUT, ROOT, save

FILES = ["docs/V6_PROTOCOL.md", "docs/V6_1_CONTRACT.md", "science/labels.py", "science/v6/common.py", "science/v6/eval_metrics.py", "science/v6/eval_score.py", "science/v6/eval_gaps.py", "science/v6/eval_parity.py", "tools/v6_blind_runner.py", "results/v6_1/data/episodes.json", "results/v6_1/eval/gap_rule.json"]
SAME = ("docs/V6_PROTOCOL.md", "science/labels.py", "science/v6/eval_metrics.py")      # the rules themselves: they must still be what the last v6 lock says
NOTE = "Made AFTER every v6 and v6.1 score was seen, by the same team. It fixes which files the v6.1 numbers came from. It is not a promise made in advance, and no outside witness holds it."
PATH = OUT / "eval/amendment_lock.json"; sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def problems(path=PATH):
    """Empty when all is well. The old lock covers the first v6, so it is checked against the archived files of that version."""
    last = json.loads((OLD / "eval/protocol_lock.json").read_text())["locks"][-1]["sha256"]; there = lambda f: next((p for p in (ROOT / "archive/v6.0" / f, ROOT / f) if p.is_file()), ROOT / f); bad = []
    for f, h in last.items():
        if not there(f).is_file() or sha(there(f)) != h: bad.append(f"{f}: the first v6's copy no longer fits its lock")
        if f in SAME and sha(ROOT / f) != h: bad.append(f"{f} changed after the last v6 lock. The rules may not change")
    if not path.is_file(): return bad + ["no amendment lock yet: the lead runs `.venv/bin/python science/v6/eval_lock.py amend \"reason\"` last"]
    now = json.loads(path.read_text())["locks"][-1]["sha256"]
    return bad + [f"{f} is not in the amendment lock" for f in FILES if f not in now] + [f"{f} changed after the amendment lock: run `eval_lock.py amend` again with a reason" for f, h in now.items() if not (ROOT / f).is_file() or sha(ROOT / f) != h]


def amend(reason):
    if not reason.strip(): sys.exit("give a reason")
    L = json.loads(PATH.read_text()) if PATH.is_file() else dict(note=NOTE, first_lock=dict(file="results/v6/eval/protocol_lock.json", sha256=sha(OLD / "eval/protocol_lock.json")), locks=[])
    L["locks"].append(dict(locked_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), reason=reason, sha256={f: sha(ROOT / f) for f in FILES})); save(PATH, L); print(json.dumps(L["locks"][-1], indent=1))


if __name__ == "__main__":
    if sys.argv[1:2] == ["amend"]: amend(" ".join(sys.argv[2:]))
    elif sys.argv[1:] == ["check"]: bad = problems(); print(*(bad or ["both locks fit"]), sep="\n"); sys.exit(bool(bad))
    else: sys.exit(__doc__)
