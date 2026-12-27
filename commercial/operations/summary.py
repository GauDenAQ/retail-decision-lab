"""Aggregate-only repeatability certificate. Never store application or event rows."""
from collections import Counter, defaultdict
from hashlib import sha256
from statistics import mean

from .api import Request, run
from .gate import as_bytes
from .source import NOTICE
from .verify import require


def certificate():
    digest, counts = sha256(), Counter()
    delta = defaultdict(list)
    for seed in range(3401, 3431):
        for calendar in ("night", "studio"):
            for scenario in ("base", "shift"):
                for fixture, expected in (("clean", "READY"), ("dirty", "BLOCK_DATA"),
                                          ("overload", "BLOCK_LOAD")):
                    r = run(Request(seed, scenario, calendar, fixture), compare=True)
                    require(r["status"] == expected and ("methods" in r) == (fixture == "clean"))
                    counts[calendar+"/"+expected] += 1
                    if fixture == "clean":
                        require(r["matched_baseline"] and r["matched_studio"] == (calendar == "studio"))
                        m = r["methods"]
                        for k in ("baseline", "reference", "adaptive_edf"):
                            delta[calendar+"/"+scenario+"/"+k].append(
                                m["candidate"]["on_time"]-m[k]["on_time"])
                    digest.update(as_bytes(r)+b"\n")
    return dict(disclaimer=NOTICE, counts=dict(counts), sha256=digest.hexdigest(),
                delta_cases={k: dict(mean=round(mean(v), 6), low=min(v), high=max(v),
                                     wins=sum(x > 0 for x in v), ties=v.count(0),
                                     losses=sum(x < 0 for x in v)) for k, v in delta.items()})
