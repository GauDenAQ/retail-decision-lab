"""Descriptive lower-risk fallback cost using recorded observations only."""
import json
from hashlib import sha256
from statistics import mean, median

from . import NOTICE
from .proof import require
from .replication import HERE, PROFILES, source

RAW = "3297386aa4a8be7952f8d8772d710ac50b183ef721068fbd7fca2ff91f76bc05"


def simulate():
    raw = (HERE / "independent.json").read_bytes().replace(b"\r\n",b"\n")
    require(sha256(raw).hexdigest() == RAW, "Reviewer measurements changed")
    records = json.loads(raw)["rows"]
    pairs = source()["rows"]
    out = {}
    for profile in PROFILES:
        ratios, saved, extra = [], [], []
        for r, p in zip(records,pairs,strict=True):
            require(all(r[k] == p[k] for k in ("seed", "case", "profile", "input_sha256")), "Pair")
            if r["profile"] != profile:
                continue
            t = r["wall_s"]
            old = mean(t["v0"]) + mean(t["check_v0"])
            new = mean(t["v1"]) + mean(t["check_v1"])
            delta = p["v1"]["score"] - p["v0"]["score"]
            if p["verification"]["proved"]:
                require(r["dp"]["proved"] and delta >= 0, "Invalid closing")
                saved.append(delta)
            else:
                extra.append([p["seed"],p["case"]])
                new += old
                saved.append(max(delta,0))
            ratios.append(old / new)
        out[profile] = dict(additional_v0=extra, median_projected_ratio=round(median(ratios),4),
                            slower=sum(a<1 for a in ratios), wins=sum(a>0 for a in saved),
                            ties=saved.count(0), sum_delta=sum(saved))
    return out


if __name__ == "__main__":
    print(NOTICE)
    print(json.dumps(simulate(),indent=2))

