"""Independent run directory and checks for the four optional studies."""

import argparse
from copy import deepcopy
from datetime import datetime, timezone
from importlib import import_module
import math
from pathlib import Path
import time

from retail_lab.engine import (
    ROOT,
    RUNS,
    PLAN,
    DISCLAIMER,
    PROFILES,
    VALID,
    config,
    digest,
    dump,
    new_run,
    resources,
    write,
    read,
    integrity,
)
from retail_lab.world import AS_OF, make_world
from retail_lab.cli import overrides
from retail_lab.benchmark import summarize

IDS = tuple(f"P{i}" for i in range(13, 17))


def modules(pid):
    if pid not in IDS:
        raise ValueError(pid)
    return tuple(import_module(f"projects.{pid}.{module}") for module in ("model", "audit"))


def version(pid):
    if pid not in IDS:
        raise ValueError(pid)
    sources = [ROOT / "lab.py", ROOT / "extended.py", ROOT / "requirements.lock"]
    for pattern in [
        "configs/*.json",
        "src/retail_lab/*.py",
        "extensions/*.py",
        f"projects/{pid}/*.py",
    ]:
        sources.extend(sorted(ROOT.glob(pattern)))
    return digest(
        b"".join(
            p.relative_to(ROOT).as_posix().encode() + b"\0" + p.read_bytes().replace(b"\r\n", b"\n")
            for p in sources
        )
    )


def names(model):
    return {"baseline": model.baseline, **getattr(model, "EXTRA", {}), "solve": model.solve}


def file_hash(p):
    return digest(p.read_bytes())


def command(pid, profile, seed, params):
    return [
        "python",
        "extended.py",
        "run",
        pid,
        "--profile",
        profile,
        "--seed",
        str(seed),
        *(arg for k, v in params.items() for arg in ("--set", f"{k}={v}")),
    ]


def audit(folder, final=True):
    meta = read(folder / "run_manifest.json")
    pid = meta["project"]
    model, validator = modules(pid)
    if meta["code_hash"] != version(pid) or meta["command"] != command(
        pid, meta["profile"], meta["seed"], meta["params"]
    ):
        raise ValueError("Source or command changed")
    cfg = read(folder / "config.json")
    if cfg != config(model, meta["profile"], meta["params"]) or meta["config_hash"] != file_hash(
        folder / "config.json"
    ):
        raise ValueError("Unexpected configuration")
    if meta["data_hash"] != file_hash(folder / "input.json") or set(meta["decisions"]) != set(
        names(model)
    ):
        raise ValueError("Missing or changed evidence")
    results = {}
    data = read(folder / "input.json")
    for k in names(model):
        path = folder / (k + ".json")
        if meta["decisions"][k] != file_hash(path):
            raise ValueError("Changed decision " + k)
        plan = read(path)
        if plan["status"] not in VALID or not math.isfinite(plan["objective"]):
            raise ValueError("Invalid solver state")
        results[k] = list(validator.check(data, plan, cfg))
    result = dict(issues=results, violations=sum(map(len, results.values())))
    if final:
        if (
            meta["exit_code"] != 0
            or meta["state"] != "VERIFIED"
            or integrity(folder) != (folder / "integrity.sha256").read_text()
            or any(
                meta[k + "_hash"] != file_hash(folder / (k + ".json"))
                for k in ("metrics", "test_report", "validator")
            )
            or result != read(folder / "validator.json")
            or not read(folder / "test_report.json")["passed"]
        ):
            raise ValueError("Incomplete or stale run")
    return result


def execute(pid, profile, seed, params, base, mode="run"):
    started = time.perf_counter()
    cpu = time.process_time()
    folder = base / pid
    folder.mkdir(parents=True)
    timing = {}
    meta = dict(
        project=pid,
        profile=profile,
        seed=seed,
        params=params,
        disclaimer=DISCLAIMER,
        as_of=AS_OF.isoformat(),
        run_id=base.name,
        started=datetime.now(timezone.utc).isoformat(),
        mode=mode,
        command=command(pid, profile, seed, params),
        state="RUNNING",
        exit_code=None,
        code_hash=version(pid),
        timing_s=timing,
        decisions={},
    )
    write(folder / "run_manifest.json", meta)

    def persist(filename, obj):
        t = time.perf_counter()
        path = folder / (filename + ".json")
        write(path, obj)
        result = file_hash(path)
        timing["write"] = timing.get("write", 0) + time.perf_counter() - t
        return result

    try:
        m, _ = modules(pid)
        cfg = config(m, profile, params)
        meta["n"] = cfg["n"]
        meta["config_hash"] = persist("config", cfg)
        t = time.perf_counter()
        world, truth = make_world(cfg["n"], seed)
        data = (
            m.generate_timed(world, cfg, timing)
            if hasattr(m, "generate_timed")
            else m.generate(world, cfg)
        )
        timing["generate"] = (
            time.perf_counter() - t - timing.get("train", 0) - timing.get("inference", 0)
        )
        meta["data_hash"] = persist("input", data)
        for k, fn in names(m).items():
            t = time.perf_counter()
            plan = fn(data, cfg)
            timing[k] = time.perf_counter() - t
            meta["decisions"][k] = persist(k, plan)
            if meta["data_hash"] != digest(dump(data)) or meta["config_hash"] != digest(dump(cfg)):
                raise ValueError("Solver changed inputs")
        example = m.explain(data, plan, cfg)
        write(folder / "run_manifest.json", meta)
        t = time.perf_counter()
        checks = audit(folder, False)
        timing["validate"] = time.perf_counter() - t
        meta["validator_hash"] = persist("validator", checks)
        if checks["violations"]:
            raise ValueError(str(checks)[:400])
        t = time.perf_counter()
        scores = {}
        for k in names(m):
            a = read(folder / (k + ".json"))
            metrics = m.evaluate(deepcopy(data), a, deepcopy(truth), cfg)
            if not math.isfinite(metrics["kpi"]):
                raise ValueError("Nonfinite score")
            scores[k] = dict(
                metrics,
                **{f: a.get(f) for f in ("objective", "status", "bound", "gap")},
                runtime_s=timing[k],
            )
        timing["evaluate"] = time.perf_counter() - t
        record = dict(
            project=pid,
            title=m.TITLE,
            kpi=m.KPI,
            unit=m.UNIT,
            methods=scores,
            example=example,
            delta=scores["solve"]["kpi"] - scores["baseline"]["kpi"],
            disclaimer=DISCLAIMER,
            violations=0,
        )
        meta["metrics_hash"] = persist("metrics", record)
        meta["test_report_hash"] = persist(
            "test_report",
            dict(passed=True, checks=["provenance", "feasibility", "forecast", "finite KPI"]),
        )
        meta.update(state="VERIFIED", exit_code=0)
    except Exception as error:
        meta.update(state="FAILED", exit_code=1, error=str(error)[:500])
        write(folder / "test_report.json", dict(passed=False, error=str(error)[:500]))
        raise
    finally:
        meta.update(
            wall_s=time.perf_counter() - started,
            cpu_s=time.process_time() - cpu,
            resources=resources(),
        )
        write(folder / "run_manifest.json", meta)
        (folder / "command.log").write_text(
            " ".join(meta["command"]) + "\nexit=" + str(meta["exit_code"]), encoding="utf8"
        )
        (folder / "integrity.sha256").write_text(integrity(folder), encoding="ascii")
    if audit(folder)["violations"]:
        raise ValueError("Replay failed")
    return dict(record, meta=meta)


def series(pid, profile, seeds, params, mode):
    root = new_run(mode + "_" + pid)
    trials = []
    freeze = version(pid)
    for seed in seeds:
        if version(pid) != freeze:
            raise ValueError("Code changed")
        result = execute(pid, profile, seed, params, root / str(seed), mode)
        trials.append(result)
        print(pid, seed, round(result["delta"], 4), round(result["meta"]["wall_s"], 4), flush=True)
    paired = {
        k: summarize([r["methods"]["solve"]["kpi"] - r["methods"][k]["kpi"] for r in trials])
        for k in trials[0]["methods"]
        if k != "solve"
    }
    summary = dict(
        disclaimer=DISCLAIMER,
        project=pid,
        profile=profile,
        seeds=seeds,
        evidence=root.name,
        code_hash=freeze,
        params=params,
        paired=paired,
        runs=trials,
        state="VERIFIED",
    )
    write(root / "series.json", summary)
    print(root.relative_to(ROOT))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for mode in ("list", "audit", "run", "verify", "benchmark", "evaluate", "report"):
        opt = sub.add_parser(mode)
        if mode == "audit":
            opt.add_argument("folder", type=Path)
        if mode in ("verify", "run", "benchmark"):
            opt.add_argument("pid", choices=IDS + (("all",) if mode == "verify" else ()))
            opt.add_argument(
                "--profile",
                choices=PROFILES,
                default="standard" if mode == "benchmark" else "small",
            )
            opt.add_argument("--seed", type=int, default=42)
            opt.add_argument("--set", dest="params", action="append", default=[])
    a = parser.parse_args()
    print(DISCLAIMER)
    if a.cmd == "list":
        missing = False
        for pid in IDS:
            try:
                m, _ = modules(pid)
                print(pid, m.TITLE, m.KPI, m.UNIT)
            except ImportError:
                missing = True
                print(pid, "MISSING")
        return int(missing)
    elif a.cmd == "audit":
        checks = audit(a.folder)
        print(checks)
        return int(bool(checks["violations"]))
    elif a.cmd == "evaluate":
        dst = ROOT / "reports/extended"
        dst.mkdir(exist_ok=True, parents=True)
        seeds = PLAN["holdout_seeds"][: PLAN["ordinary"]]
        for p in IDS:
            write(dst / (p + ".json"), series(p, "standard", seeds, {}, "holdout"))
    elif a.cmd == "report":
        bad = False
        for p in IDS:
            try:
                evidence = read(ROOT / f"reports/extended/{p}.json")
                if (
                    evidence["code_hash"] != version(p)
                    or evidence["state"] != "VERIFIED"
                    or evidence["project"] != p
                    or evidence["profile"] != "standard"
                    or evidence["params"] != {}
                    or evidence["seeds"] != PLAN["holdout_seeds"][: PLAN["ordinary"]]
                    or [r["meta"]["seed"] for r in evidence["runs"]] != evidence["seeds"]
                    or any(
                        r["violations"]
                        or r["meta"]["code_hash"] != version(p)
                        or r["meta"]["exit_code"]
                        or r["meta"]["state"] != "VERIFIED"
                        or r["meta"]["mode"] != "holdout"
                        or r["meta"]["profile"] != evidence["profile"]
                        or r["meta"]["project"] != p
                        or set(r["methods"]) != set(names(modules(p)[0]))
                        or not all(math.isfinite(t["kpi"]) for t in r["methods"].values())
                        or not math.isclose(
                            r["delta"],
                            r["methods"]["solve"]["kpi"] - r["methods"]["baseline"]["kpi"],
                            rel_tol=1e-10,
                            abs_tol=1e-8,
                        )
                        or r["project"] != p
                        or r["meta"]["params"] != {}
                        for r in evidence["runs"]
                    )
                ):
                    raise ValueError("Different code")
                peers = set(names(modules(p)[0])) - {"solve"}
                if set(evidence["paired"]) != peers:
                    raise ValueError("Unexpected comparator")
                for k in peers:
                    diff = [
                        r["methods"]["solve"]["kpi"] - r["methods"][k]["kpi"]
                        for r in evidence["runs"]
                    ]
                    summary = summarize(diff)
                    limits = evidence["paired"][k]["ci95"]
                    if len(limits) != 2 or not all(
                        math.isclose(calculated, saved, rel_tol=1e-10, abs_tol=1e-8)
                        for calculated, saved in zip(summary["ci95"], limits)
                    ):
                        raise ValueError("Confidence interval changed")
                    if any(
                        not math.isclose(
                            v, evidence["paired"][k][field], rel_tol=1e-10, abs_tol=1e-8
                        )
                        for field, v in summary.items()
                        if field != "ci95"
                    ):
                        raise ValueError("Paired scores changed")
                print(p, evidence["state"], evidence["paired"]["baseline"])
            except (
                ValueError,
                KeyError,
                OSError,
                TypeError,
                AttributeError,
                OverflowError,
                ImportError,
            ):
                print(p, "MISSING OR STALE")
                bad = True
        return int(bad)
    elif a.cmd == "benchmark":
        series(a.pid, a.profile, list(range(a.seed, a.seed + 5)), overrides(a.params), "benchmark")
    else:
        root = new_run("extended_" + a.cmd)
        print(root.relative_to(ROOT), flush=True)
        failures = 0
        for pid in IDS if a.pid == "all" else [a.pid]:
            try:
                item = execute(pid, a.profile, a.seed, overrides(a.params), root, a.cmd)
                print(
                    pid,
                    {k: round(t["kpi"], 4) for k, t in item["methods"].items()},
                    item["unit"],
                    item["methods"]["solve"]["status"],
                )
            except Exception as exc:
                print(pid, type(exc).__name__, str(exc)[:400])
                failures += 1
        return int(failures > 0)
    return 0
