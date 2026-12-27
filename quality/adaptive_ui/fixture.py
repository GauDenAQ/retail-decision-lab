"""Create an in-memory, entirely artificial site fixture.

Distinctive sequential test identifiers and toy scores do not come from any plan.
The evaluator's schema is checked on the fixture before the browser tests run.
"""

import csv
from hashlib import sha256
from io import StringIO
import json
from math import fsum
from random import Random
from statistics import fmean

from quality.adaptive.reference import holm, paired
from quality.adaptive.verify import CASES, FIELDS, METHODS, NOTICE, verify_bytes


UNITS = {
    "pricing": (1000, "nghìn đồng / 12 tháng"),
    "deposits": (8000, "nghìn đồng / toàn kỳ hạn"),
    "reserves": (3000, "nghìn đồng / 12 tháng"),
    "shifts": (750, "hồ sơ đúng hạn tương đương/ngày"),
    "refill": (180, "nghìn đồng / 14 ngày"),
}


def fake_scores(name, i, scenario, methods):
    """Ties, a flat series, gains, losses and different worst-case scenarios."""
    seed = (list(UNITS).index(name) + 1) * 1000 + 3 * i + scenario
    r = Random("artificial fixture " + str(seed))
    noise = r.randint(-95, 95)
    values = {
        "pricing": ((-10, 50, 0), (20, -40, 0)),
        "deposits": ((40, -1, 0), (40, -1, 0)),
        "reserves": ((10, 5, 16), (-2, 1, -3)),
        "shifts": ((-5, -25, 3), (1, 0, 0)),
        "refill": ((-100, -60, -120), (-97, -70, -108)),
    }
    a, b = values[name]
    scale = 1000 if name == "reserves" else 1
    base = b[scenario] * scale + noise
    gain = (a[scenario] - b[scenario]) * scale
    if name == "pricing":
        gain += i - 65
    elif name == "reserves":
        gain += noise * 2
    elif name == "shifts":
        gain += noise / 30
    elif name == "refill":
        base -= 400
        gain += noise / 10
    sample = {m: base + (j + 1) * noise / 16 for j, m in enumerate(methods)}
    sample.update(candidate=base + gain, reference=base)
    return sample


def build():
    lines = []
    studies = {}
    for sid, (name, methods) in enumerate(METHODS.items()):
        n, unit = UNITS[name]
        groups = []
        for i in range(100):
            seed = 70_000_000 + 1000 * sid + i
            group = []
            for j, scenario in enumerate(CASES):
                data = fake_scores(name, i, j, methods)
                tag = sha256(f"UI test {name} {i} {j}".encode()).hexdigest()
                group.append(data)
                for method, value in data.items():
                    role = (
                        method
                        if method in ("candidate", "reference")
                        else "alternative"
                    )
                    lines.append([name, seed, scenario, method, role, value, 0, tag])
            groups.append(group)
        gains = []
        tails = []
        for g in groups:
            gains.append(fsum(t["candidate"] - t["reference"] for t in g) / 3)
            tails.append(
                min(t["candidate"] for t in g) - min(t["reference"] for t in g)
            )
        comparisons = {}
        for j, scenario in enumerate(CASES):
            sample = [g[j] for g in groups]
            comparisons[scenario] = {
                "means": {m: fmean(x[m] for x in sample) for m in methods},
                "indicators": {
                    m: dict(
                        mean=dict(
                            score=fmean(x[m] for x in sample),
                            violations=0,
                            contacts=i + 5,
                            moved_staff=4 * i,
                            increases_count=i + 1,
                            new_customers=i + 3,
                            fill_rate=0.52 + i / 20,
                        ),
                        negative_scores=sum(x[m] < 0 for x in sample),
                    )
                    for i, m in enumerate(methods)
                },
                "paired": {
                    m: paired(x["candidate"] - x[m] for x in sample)
                    for m in methods
                    if m != "candidate"
                },
            }
            for i, m in enumerate(methods):
                info = comparisons[scenario]["indicators"][m]["mean"]
                if name == "refill":
                    trips = 5 + i
                    info.update(
                        trips=trips,
                        empty_trips=1,
                        transport_k=25 * trips,
                        holding_k=7,
                        terminal_cost_k=12,
                        shortage_cost_k=-info["score"] - 25 * trips - 19,
                    )
                if name == "reserves":
                    count = (2, 31, 0)[j] if m == "candidate" else (15, 97, 0)[j]
                    info.update(
                        over_count=count / 100,
                        net_k=info["score"] + 5 + count,
                        fee_k=5,
                        shortfall_k=count,
                        penalty_k=count,
                    )
        studies[name] = dict(
            n=n,
            unit=unit,
            primary=paired(gains),
            worst=paired(tails),
            scenarios=comparisons,
            timing={"solve_s": 0, "audit_s": 0, "peak_mib": 0},
        )
    for k, p in holm(
        {k: v["primary"]["p_two_sided"] for k, v in studies.items()}
    ).items():
        studies[k]["holm_p"] = p
    # Deliberately mix methods and scenario order to catch accidental row alignment.
    Random("fixture row permutation").shuffle(lines)
    output = StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(FIELDS)
    writer.writerows(lines)
    raw = output.getvalue()
    report = dict(
        disclaimer=NOTICE,
        studies=studies,
        rows=len(lines),
        observations_sha256=sha256(raw.encode()).hexdigest(),
        fixture=True,
    )
    verify_bytes(raw.encode(), json.dumps(report, allow_nan=False).encode())
    return {"csv": raw, "summary": report}


if __name__ == "__main__":
    print(json.dumps(build(), allow_nan=False))
