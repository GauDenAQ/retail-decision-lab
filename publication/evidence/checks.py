"""Read the frozen reports, independent test sources and saved smoke decisions."""

from __future__ import annotations

import csv
from copy import deepcopy
from hashlib import sha256
from importlib import import_module
import io
import json
import math
from pathlib import Path
import re

import lab  # noqa: F401  # bootstraps src and caps BLAS before numerical imports
from retail_lab import engine
from retail_lab.world import make_world

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
IDS = tuple(f"P{i:02d}" for i in range(1, 17))
SEEDS = [3127, 9001, 62, 207, 954, 7401, 102, 811, 9037, 661]
SCALAR = ("P01", "P03", "P07")
VALID = ("FEASIBLE", "OPTIMAL", "TIME_LIMIT_FEASIBLE")
MAIN = "runs/summary.csv"
EXTENDED = "reports/extended/summary.csv"
CORE = "reports/evaluation.json"
REPEAT = "reports/reproduction.json"
SCORES = "reports/reconciliation.json"
PLAN = "configs/evaluation.json"


def require(condition, name):
    if not condition:
        raise ValueError(f"Thiếu hoặc lệch bằng chứng tại {name}")


def number(x, name):
    require(type(x) in (int, float) and math.isfinite(x), name)
    return x


def match(actual, expected, name):
    """Numeric tolerances only for recomputations, never for IDs or booleans."""
    if isinstance(expected, dict):
        require(type(actual) is dict and actual.keys() == expected.keys(), name)
        for key, value in expected.items():
            match(actual[key], value, f"{name}.{key}")
    elif isinstance(expected, list):
        require(type(actual) is list and len(actual) == len(expected), name)
        for i, value in enumerate(expected):
            match(actual[i], value, f"{name}[{i}]")
    elif type(expected) is float:
        require(math.isclose(number(actual, name), expected, rel_tol=1e-10, abs_tol=1e-8), name)
    else:
        require(type(actual) is type(expected) and actual == expected, name)


def fields(d, name, **expected):
    for key, value in expected.items():
        require(key in d, f"{name}.{key}")
        match(d[key], value, f"{name}.{key}")


def parse(raw):
    def unique(items):
        result = {}
        for key, value in items:
            require(key not in result, f"JSON lặp khóa {key}")
            result[key] = value
        return result

    def invalid(value):
        raise ValueError(f"JSON không hữu hạn ({value})")

    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def read(path):
    return parse((ROOT / path).read_bytes())


def fingerprint(path):
    return sha256((ROOT / path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def hashes(d, keys, name):
    require(type(d) is dict and d.keys() == set(keys), name)
    for value in d.values():
        require(type(value) is str and re.fullmatch("[0-9a-f]{64}", value), name)


def reports():
    def table(path, ids):
        text = (ROOT / path).read_text(encoding="utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        keys = reader.fieldnames
        require(keys and len(set(keys)) == len(keys), path)
        rows = list(reader)
        require([r["project"] for r in rows] == list(ids), path)
        require(all(None not in r and None not in r.values() for r in rows), path)
        return {r["project"]: r for r in rows}

    primary = table(MAIN, IDS)
    for pid, appendix in table(EXTENDED, IDS[12:]).items():
        main = primary[pid]
        extra = {"assumptions", "pairs", "delta_baseline", "best"}
        require(appendix.keys() == main.keys() - extra, f"{pid}.columns")
        fields(main, f"{pid}.csv", **appendix)
    return primary


def models(pid):
    require(pid in IDS, "project")
    return import_module(f"projects.{pid}.model"), import_module(f"projects.{pid}.audit")


def command(pid, seed):
    script = "lab.py" if pid < "P13" else "extended.py"
    return ["python", script, "run", pid, "--profile", "standard", "--seed", str(seed)]


def source_hashes(pid):
    """Reconstruct the two original signatures without relying on current working directory."""
    core = pid < "P13"
    app = ["lab.py", "requirements.lock"] if core else ["lab.py", "extended.py", "requirements.lock"]
    project = f"projects/{pid}"
    patterns = ["configs/*.json", "src/retail_lab/*.py"]
    if not core:
        patterns.append("extensions/*.py")
    for pattern in (*patterns, f"{project}/*.py"):
        app.extend(p.relative_to(ROOT).as_posix() for p in sorted(ROOT.glob(pattern)))

    def joined(paths):
        h = sha256()
        for path in paths:
            h.update(path.encode() + b"\0" + (ROOT / path).read_bytes().replace(b"\r\n", b"\n"))
        return h.hexdigest()

    def sha(paths):
        return {p: fingerprint(p) for p in paths}

    if core:
        def sources(directory):
            return [p.relative_to(ROOT).as_posix() for p in (ROOT / directory).rglob("*.py")
                    if not p.name.startswith("test_")]

        tests = sources("tests/independent")
        tests.extend(["tests/independent/test_contract.py", f"tests/independent/test_{pid.lower()}.py",
                      "pytest.ini"])
        return dict(code_hash=joined(app), sources_sha256_lf=dict(
            solver=sha(sources(project)), core=sha(["src/retail_lab/world.py"]), reviewer=sha(tests)
        ))
    all_paths = app + [p.relative_to(ROOT).as_posix() for p in sorted(ROOT.glob("tests/extended/*.py"))]
    return dict(code_hash=joined(app), sources_sha256_lf=sha(all_paths),
                review_hash=joined(all_paths), pytest_config=fingerprint("pytest.ini"))


def smoke(pid, review_path, methods, signatures):
    """Independently reopen the small decisions, including the known rejected submission."""
    model, validator = models(pid)
    directory = (ROOT / review_path).parent
    report = read(review_path)
    artifacts = {p.name: sha256(p.read_bytes()).hexdigest() for p in directory.iterdir()
                 if p.is_file() and p.name != "review.json"}
    fields(report, review_path, project=pid, notice=NOTICE, stable_sources=True,
           artifacts_sha256=artifacts, log_sha256=artifacts["pytest.txt"], pytest_exit=0,
           review_exit=0, skipped_or_xfail=False, **signatures)
    log = (directory / "pytest.txt").read_text(encoding="utf-8")
    counts = re.findall(r"\b(\d+) passed\b", log)
    require(len(counts) == 1 and not re.search(r"\d+ (skipped|xfailed|xpassed|deselected|failed|errors?)\b", log),
            review_path)
    passed = int(counts[0])
    require(passed >= 2 and len(re.findall(r"\bPASSED\b", log)) == passed, review_path)
    fields(report, review_path, passed=passed)

    cfg = read(directory / "config.json")
    data = read(directory / "input.json")
    match(cfg, parse(engine.dump(engine.config(model, "smoke"))), f"{pid}.smoke.config")
    # Seed from tests/independent/test_contract.py or tests/extended/review.py.
    seed = 172391 if pid < "P13" else 730017 + int(pid[1:])
    world, hidden = make_world(cfg["n"], seed)
    match(data, parse(engine.dump(model.generate(world, cfg))), f"{pid}.smoke.input")
    cards = read(directory / "metrics.json")
    if pid >= "P13":
        fields(cards, review_path, seed=seed, notice=NOTICE)
        cards = cards["scores"]
    require(cards.keys() == set(methods), review_path)
    for method in methods:
        plan = read(directory / f"{method}.json")
        name = f"{pid}.smoke.{method}"
        require(plan["status"] in VALID and not validator.check(data, plan, cfg), name)
        number(plan["objective"], name)
        measured = model.evaluate(data, plan, deepcopy(hidden), cfg)
        match(cards[method], parse(engine.dump(measured)), name)
    bad = "forged_objective.json" if pid < "P13" else "wrong_value.json"
    rejected = validator.check(data, read(directory / bad), cfg)
    require(rejected and rejected == read(directory / "detected.json"), f"{pid}.rejection")
    return dict(seed=seed, n=cfg["n"], decisions=len(cards), tests=passed, rejected=bad,
                scores={k: v["kpi"] for k, v in cards.items()})
