"""Recompute the 63-row development tables independently of the benchmark driver."""

from collections import defaultdict
from hashlib import sha256
from math import isfinite
from pathlib import Path
import json
import re

from . import NOTICE
from .certificate import stamp
from .oracle import need

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = ROOT / "research/portfolio_components"
REPORT = STUDY / "development.json"
METHODS = ("v0", "v2", "v3")
STAGES = ("v2_s", "history_s", "search_s", "repair_s", "check_s")
PROFILES = {"smoke": (80, 4), "small": (1000, 8), "standard": (10000, 80)}
LIMITS = dict(states=24000, actions=120000, links=250000, transitions=1200000)
UNITS = "đồng dự báo trong 30 ngày"


def read(path):
    def unique(items):
        out = dict(items)
        need(len(out) == len(items), "Duplicate JSON keys")
        return out

    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    stamp(data)  # NaN, Infinity forbidden everywhere
    return data


def digest(file):
    return sha256(file.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def fingerprint(report):
    expected = {
        "research/portfolio_components": "__init__ benchmark cases frontier limits review solver test_components",
        "research/portfolio_solver": "__init__ cases exact review solver",
        "research/scheduling": "__init__ blocks certificate digital patterns relaxation solver",
        "dispatch": "audit market opt_flow opt_model optimizer",
        "src/retail_lab": "integrated world",
    }
    paths = [
        ROOT / folder / (f + ".py") for folder, files in expected.items() for f in files.split()
    ]
    paths.append(STUDY / "PROTOCOL.md")
    frozen = {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}
    need(report["source"] == frozen, "Locked files differ")
    extra = [
        ROOT / f
        for f in ["dispatch/CONTRACT.md", "lab.py", "requirements.lock", "src/retail_lab/engine.py"]
    ]
    for folder in (HERE, ROOT / "projects/P02", ROOT / "projects/P03", ROOT / "projects/P04"):
        extra.extend(sorted(folder.glob("*.py")))
    return dict(
        development_sha256=digest(REPORT),
        locked_sha256=stamp(frozen),
        files={p.relative_to(ROOT).as_posix(): digest(p) for p in extra},
    )


def _hex(x):
    return type(x) is str and re.fullmatch(r"[0-9a-f]{64}", x) is not None


def _seconds(x):
    return type(x) in (int, float) and isfinite(x) and x >= 0


def _total(values):
    # The native measurement used Python 3.10 and rounded each total to six decimals.
    total = 0.0
    for v in values:
        total += v
    return round(total, 6)


def summary(rows):
    groups = defaultdict(list)
    for row in rows:
        key = row["profile"]
        if key in PROFILES:
            groups["market"].append(row)
        groups["explored" if key in ("known", "links") else key].append(row)
    stats = {}
    for key, batch in groups.items():
        n = len(batch)
        out = stats[key] = dict(
            n=n,
            formulas=sum(r["known_optimum"] is not None for r in batch),
            supplement=sum(r["progress"]["search"] != "skip" for r in batch),
            repair=sum(r["progress"]["repair"] != "skip" for r in batch),
            secondary=sum(r["v3"]["certificate"] == "separation" for r in batch),
        )
        for k in STAGES:
            out[k] = _total(r["seconds"][k] for r in batch)
        for m in METHODS:
            t = [r["seconds"][m] for r in batch]
            middle = sorted(t)
            med = (middle[(n - 1) // 2] + middle[n // 2]) / 2
            out[m] = dict(
                total_s=_total(t),
                median_s=round(med, 6),
                max_s=round(middle[-1], 6),
                proved=sum(not (r[m]["upper"] - r[m]["score"]) for r in batch),
                matches=sum(r[m]["score"] == r["known_optimum"] for r in batch),
                outside_s=_total(r["outside_s"][m] for r in batch),
            )
            if m == "v3":
                continue
            d = [r["v3"]["score"] - r[m]["score"] for r in batch]
            yes = sum(x > 0 for x in d)
            no = sum(x < 0 for x in d)
            out["vs_" + m] = dict(
                wins=yes,
                losses=no,
                ties=n - yes - no,
                min_delta=min(d),
                max_delta=max(d),
                tighter=sum(r["v3"]["upper"] < r[m]["upper"] for r in batch),
                faster=sum(r["seconds"][m] > r["seconds"]["v3"] for r in batch),
            )
    return stats


def check_row(r, idx):
    need(r["order"] == [METHODS[(idx + i) % 3] for i in range(3)], "Order")
    need(_hex(r["problem_sha256"]), "Problem hash")
    need(all(type(r[k]) is int and r[k] >= 0 for k in ("n", "offers", "staff")), "Counts")
    need(
        set(r["seconds"]) == set(METHODS + STAGES) and set(r["outside_s"]) == set(METHODS),
        "Timed fields",
    )
    need(all(_seconds(v) for k in ("seconds", "outside_s") for v in r[k].values()), "Times")
    need(sum(r["seconds"][k] for k in STAGES) <= r["seconds"]["v3"] + 3e-8, "Internal clock")
    for m in METHODS:
        d = r[m]
        need(
            all(type(d[k]) is int for k in ("score", "upper", "ceiling"))
            and d["score"] <= d["upper"] <= d["ceiling"],
            "Interval",
        )
        status = "BOUND_MET" if d["score"] == d["ceiling"] else "FEASIBLE"
        need(d["status"] == status, "Status")
        need(_hex(d["plan_sha256"]), "Plan hash")
        if m != "v0":
            need(_hex(d["record_sha256"]), "Record hash")
            need(d["basis"] == ("optimal" if d["upper"] == d["score"] else "compared"), "Basis")
        else:
            need(d["upper"] == d["ceiling"], "v0 bound")
    a, b, c = r["v0"], r["v2"], r["v3"]
    need(a["score"] <= b["score"] <= c["score"] <= min(a["upper"], b["upper"]), "Scores")
    need(c["ceiling"] == b["ceiling"] and c["upper"] in (b["upper"], c["score"]), "Refinement")
    win = "dp" if c["score"] > b["score"] else "v2"
    cert = (
        "portfolio"
        if c["score"] == b["upper"]
        else "separation"
        if c["score"] == c["upper"]
        else "open"
    )
    need(
        c["winner"] == win
        and c["certificate"] == cert
        and c["strategy"] == f"components_{win}_{c['basis']}",
        "Strategy",
    )
    p = r["progress"]
    need((p["search"] == "skip") == (b["score"] == b["upper"]), "Skipped pass")
    need((p["repair"] != "skip") == (p["search"] in ("states", "links", "transitions")), "Repair")
    need((p["check"] == "complete") == (cert == "separation"), "Claimed proof")
    for phase in ("search", "repair", "check"):
        need(
            p[phase] in {"skip", "complete", *LIMITS} or phase == "check" and p[phase] == "open",
            "Unexpected interruption",
        )
        perf = p[phase + "_counts"]
        if p[phase] == "skip":
            need(not perf and r["seconds"][phase + "_s"] == 0, "Nonzero skipped work")
        else:
            need(
                all(type(x) is int and x >= 0 for x in perf.values())
                and all(perf[k] <= limit for k, limit in LIMITS.items()),
                "Pass budget",
            )


def check_panel(report):
    need(report["disclaimer"] == NOTICE and report["unit"] == UNITS, "Wrong notice or unit")
    rows = report["rows"]
    need(
        len(rows) == 63 and len({r["problem_sha256"] for r in rows}) == 63,
        "Panel size or repetition",
    )
    first = [
        (name, seed, case)
        for name in PROFILES
        for seed in range(7501, 7506)
        for case in ("initial", "combined")
    ]
    need([(r["profile"], r["seed"], r["case"]) for r in rows[:30]] == first, "Market grid")
    peak = 0
    for idx, r in enumerate(rows):
        check_row(r, idx)
        if idx < 30:
            need(
                r["known_optimum"] is None and (r["n"], r["staff"]) == PROFILES[r["profile"]],
                "Market counts",
            )
            if idx % 2:
                need(rows[idx - 1]["offers"] == r["offers"], "Change set broke pairing")
        x = r["peak_process_mib_to_date"]
        need(_seconds(x) and x >= peak and x > 0, "Nonmonotone recorded peak")
        peak = x
    need(_seconds(report["peak_process_mib"]) and report["peak_process_mib"] >= peak, "Peak")
    stats = summary(rows)
    need(stamp(report["summary"]) == stamp(stats), "Summary")
    return stats
