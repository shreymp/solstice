"""Hash the protocol and the scoring rules. A new lock never replaces an old one: it is appended with a reason.  usage: eval_lock.py "reason" """
import datetime as dt, hashlib, json, sys
from common import ROOT, OUT, save

FILES = ["docs/V6_PROTOCOL.md", "science/v6/eval_metrics.py", "science/labels.py", "science/v6/common.py", "results/v6/data/episodes.json"]
NOTE = ("Development data. The same team wrote the protocol, the methods and the scoring code, and made this lock. No outside witness. Outcomes were partly known: v5's California and Maryland "
        "results are published in this project, and the dates of the labelled losses were read before locking. No v6 method had been scored by this agent at lock time.")
sha = lambda f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest()


def main(reason):
    p = OUT / "eval/protocol_lock.json"; L = json.loads(p.read_text()) if p.exists() else dict(note=NOTE, locks=[])
    there = sorted(str(x.relative_to(ROOT)) for a in ("detect", "recovery", "visibility") for x in (OUT / a).rglob("*") if x.is_file())
    L["locks"].append(dict(locked_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), reason=reason, sha256={f: sha(f) for f in FILES}, result_files_already_present=there)); save(p, L); print(json.dumps(L["locks"][-1], indent=1))


if __name__ == "__main__": main(sys.argv[1])
