"""Replay saved choices against reconstructed data. No optimizer runs in this module."""

from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
import math

from .commands import (METHODS, NOTICE, ROOT, UNITS, digest, load, need, parse, same)


def staff_example(data, decision):
    """Use two jobs requiring different skills actually assigned to the same person."""
    pairs = defaultdict(dict)
    for row in decision["rows"]:
        job = data["jobs"][row["id"]]
        pairs[row["staff"]].setdefault(job["skill"], job["id"])
    for j in sorted(pairs):
        if len(pairs[j]) >= 2:
            staff = data["staff"][j]
            jobs = [dict(id=i, skill=s) for s, i in sorted(pairs[j].items())[:2]]
            return dict(employee=j, qualified=staff["skills"], region=staff["region"], jobs=jobs)
    return None


def extras(pid, data, cfg, decision, score):
    if pid == "P07":
        need(score["served"] + score["queued"] == cfg["n"] and 0 <= score["peak_load_pct"] <= 100,
             "P07 sai số lượng hồ sơ hoặc tải người")
        return dict(staff=len(data["staff"]), two_skills=staff_example(data, decision))
    if pid == "P01":
        need(data["period"] == 30 and data["budget"] == cfg["cash_per_client"] * cfg["n"] and
             score["committed_k"] <= data["budget"] + 1e-8 and
             score["contacts"] == sum(score["loads"]), "P01 sai tải hoặc ngân sách")
        return dict(days=data["period"], cash_per_client_k=cfg["cash_per_client"],
                    budget_k=data["budget"], capacity=data["capacities"])
    from projects.P03.funding import selected_clients

    # A strict subset of the expected bonus going to customers who would renew anyway.
    automatic = [x["reserve"] for customer, _, x in selected_clients(data, decision)
                 if customer["auto"]]
    need(score["reserved_k"] <= data["budget"] + 1e-8 and
         score["already_renewing_cost_k"] <= score["expected_cost_k"] + 1e-8 and
         math.fsum(automatic) <= score["already_renewing_cost_k"] + 1e-8, "P03 sai quỹ hoặc lãi")
    return dict(budget_k=data["budget"], guaranteed_auto_count=len(automatic),
                guaranteed_auto_cost_k=math.fsum(automatic))


def standalone(step, run_id, stdout):
    """lab.py audit checks feasibility. Also recompute the paired KPIs from the same seed."""
    from retail_lab import engine

    path = step.location(run_id)
    pid = step.project
    names = METHODS[pid]
    passed = dict(violations=0, issues={name: [] for name in names})
    same(stdout.splitlines(), [NOTICE, str(passed)], pid + " kết quả lab.py audit")
    same(load(path / "validator.json"), passed, pid + " validator")
    manifest = load(path / "run_manifest.json")
    metrics = load(path / "metrics.json")
    model, _ = engine.load(pid)
    cfg = engine.config(model, step.profile, step.params)
    known = dict(project=pid, seed=step.seed, profile=step.profile, run_id=run_id,
                 mode="run", command=["python", *step.command], state="VERIFIED",
                 exit_code=0, methods=list(names), n=cfg["n"], disclaimer=NOTICE,
                 code_hash=engine.code_hash(pid))
    for key, value in known.items():
        same(manifest[key], value, pid + " manifest." + key)
    same(manifest["resources"]["threads_requested"], 1, pid + " số luồng")
    same(load(path / "config.json"), cfg, pid + " config")
    same(load(path / "test_report.json")["passed"], True, pid + " test_report")
    same(model.UNIT, UNITS[pid], pid + " đơn vị")
    world, truth = engine.make_world(cfg["n"], step.seed)
    generated = model.generate(world, cfg)
    same(digest(engine.dump(generated)), manifest["data_hash"], pid + " hạt và dữ liệu sinh lại")
    # The engine evaluates from the original data and the JSON-serialized decisions.
    results = {}
    decisions = {}
    for name in names:
        choice = decisions[name] = engine.read(path / (name + ".json"))
        stats = model.evaluate(generated, choice, deepcopy(truth), cfg)
        stats.update({k: choice.get(k) for k in ("objective", "status", "gap", "bound")})
        stats["runtime_s"] = manifest["timing_s"][name]
        results[name] = stats
    solve = decisions["solve"]
    baseline = results["baseline"]["kpi"]
    delta = results["solve"]["kpi"] - baseline
    expected = dict(project=pid, title=model.TITLE, unit=model.UNIT, kpi=model.KPI,
                    methods=results, delta=delta,
                    delta_pct=100*delta/baseline if baseline > 0 else None, violations=0,
                    example=model.explain(generated, solve, cfg), disclaimer=NOTICE)
    same(metrics, parse(engine.dump(expected), "KPI"), pid + " metrics.json và điểm tính lại")
    methods = {k: {field: value for field, value in s.items()
                   if field not in ("runtime_s", "gap", "bound")} for k, s in metrics["methods"].items()}
    differences = {name: methods["solve"]["kpi"] - methods[name]["kpi"]
                   for name in names if name != "solve"}
    return dict(n=cfg["n"], unit=metrics["unit"], kpi=metrics["kpi"], title=metrics["title"],
                selected_method="solve", methods=methods, solve_minus=differences, violations=0,
                example=metrics["example"], **extras(pid, generated, cfg, solve, methods["solve"]))


def integrated(step, run_id, stdout):
    """Match the independent settlement check to the same run and the same saved figures."""
    folder = step.location(run_id)
    review = parse(stdout, "quality.settlement_review")
    manifest = load(folder / "run_manifest.json")
    metrics = load(folder / "metrics.json")
    source = load(folder / "input.json")
    fixed = dict(disclaimer=NOTICE, ok=True, mode="run", unit=UNITS["integrated"],
                 profile=step.profile, seed=step.seed, params=step.params, run_id=run_id,
                 n=1000 if step.profile == "small" else 80, budget=source["budget"],
                 data_hash=manifest["data_hash"], independent_checked=True,
                 saved_settlement_checked=True, saved_preferred_checked=True)
    for key, value in fixed.items():
        same(review[key], value, step.tag + " kiểm quyết toán." + key)
    for key in ("run_id", "seed", "profile", "params", "disclaimer"):
        same(manifest[key], fixed[key], step.tag + " manifest." + key)
    same([manifest["state"], manifest["exit_code"]], ["VERIFIED", 0], step.tag + " trạng thái")
    same(load(folder / "validator.json"), {"joint": [], "repaired": []}, step.tag + " validator")
    values = review["figures"]
    raw = values["independent"]
    same(raw["feasible_comparator"], False, step.tag + " phải gỡ trùng trước khi so")
    same(raw, {k: v for k, v in metrics["independent"].items() if k not in ("wall_s", "status")},
         step.tag + " trùng khách")
    for key in ("repaired", "joint"):
        same(metrics[key]["violations"], 0, step.tag + " vi phạm " + key)
        same(values[key], {k: v for k, v in metrics[key].items() if k not in ("wall_s", "violations")},
             step.tag + " sổ " + key)
        need(values[key]["remaining_conflicts"] == 0, step.tag + " còn khách trùng")
        if step.tag == "no_staff":
            need(not source["staff"] and values[key]["channel_load"][0] == 0,
                 "Còn cuộc gọi khi không có người")
    for key in ("delta", "preferred", "preferred_net"):
        same(metrics[key], values[key], step.tag + " " + key)
    joint, repaired = values["joint"], values["repaired"]
    same(values["delta"], joint["net"] - repaired["net"], step.tag + " chênh dự báo")
    same(values["preferred"], "joint" if values["delta"] >= 0 else "repaired",
         step.tag + " quy tắc chọn trước quyết toán")
    return dict(n=fixed["n"], unit=fixed["unit"], budget_k=fixed["budget"],
                staff=len(source["staff"]), violations=0, figures=values,
                simulated_delta=joint["simulated_net"] - repaired["simulated_net"])


def counterexample():
    """A separate archived four-client fixture, not a sixth observation."""
    from retail_lab.integrated import check
    from quality.settlement_review.review import PUBLIC, REVIEW_SHA, public_file

    name = "staff_bottleneck.json"
    index = parse(public_file(PUBLIC / "review.json", REVIEW_SHA), "review.json")
    stamp = index["artifacts_sha256"][name]
    ref = parse(public_file(PUBLIC / name, stamp), name)
    d, outcome = ref["input"], ref["result"]
    for key in ("repaired", "joint"):
        need(not check(d, outcome[key]), "Lỗi ca nghẽn nhân sự " + key)
    plan = outcome["joint"]
    need(d["n"] == 4 and len(plan["attempts"]) == d["rounds"] == 3 and
         plan["net"] == 10 and outcome["repaired"]["net"] == 11 and
         outcome["preferred"] == "repaired", "Sai đối chứng lưu trữ")
    return dict(file=(PUBLIC / name).relative_to(ROOT).as_posix(), sha256_lf=stamp, clients=d["n"],
                rounds=d["rounds"], joint=plan["net"], repaired=outcome["repaired"]["net"],
                preferred=outcome["preferred"], unit=UNITS["integrated"])
