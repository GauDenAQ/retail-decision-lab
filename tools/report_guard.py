"""Validate the *inputs* of the two report builders before staging any output.

The pinned, read-only check of an existing publication lives in quality.acceptance.
Here regenerated execution times and run IDs are allowed. No solver is invoked.
Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận
"""
from __future__ import annotations

import ast
import csv
from io import StringIO
import math
import os
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory

import orjson

from quality.acceptance import raw_runs, scores
from quality.acceptance.records import (
    CORE, EXT, NOTICE, VALID, digest, fields, fields_model, file_bytes, finite,
    lf, match, need, parse, read, sha_string, verify_review,
)


def _positive(x, label):
    need(finite(x) and x > 0, label)


def _count(n):
    return type(n) is int and n >= 0


def _literal(path, key, default=None):
    values = [node.value for node in ast.parse(lf(path)).body if isinstance(node, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == key for t in node.targets)]
    if not values and default is not None:
        return default
    need(len(values) == 1, f"{path.name} · {key}")
    node = values[0]
    if isinstance(node, ast.Call):
        need(getattr(node.func, "id", "") == "dict" and not node.args
             and all(kw.arg for kw in node.keywords), key)
        return {kw.arg: ast.literal_eval(kw.value) for kw in node.keywords}
    return ast.literal_eval(node)


def _config(root, pid, profile, n):
    source = root/f"projects/{pid}/model.py"
    config = _literal(source, "DEFAULTS", {})
    config.update({k: v[1] for k, v in _literal(source, "CONTROLS").items()})
    config.update(profile=profile, n=n)
    return config


def _receipts(meta, model, label):
    """The empty validator and successful machine checks have known serialized forms."""
    empty = {key: [] for key in model["methods"]}
    if model["project"] in EXT:
        validator = dict(issues=empty, violations=0)
        tests = dict(passed=True, checks=["provenance", "feasibility", "forecast", "finite KPI"])
    else:
        validator = dict(violations=0, issues=empty)
        tests = dict(checks=["saved decisions", "forecast and feasibility", "input immutability",
                             "finite paired scores"], test_suite="separate pytest run", passed=True)
    fields(meta, label, validator_hash=digest(orjson.dumps(validator)),
           test_report_hash=digest(orjson.dumps(tests)))


def _successful(meta, label):
    fields(meta, label, state="VERIFIED", exit_code=0, disclaimer=NOTICE)
    _positive(meta["wall_s"], label)
    need("error" not in meta, label)


def _run_id(value, *prefixes):
    valid = type(value) is str and any(re.fullmatch(
        rf"[0-9]{{8}}T[0-9]{{6}}Z_{prefix}_[0-9a-f]{{8}}", value) for prefix in prefixes)
    need(valid, "Mã lượt chạy")


def _hashes(values, methods, reference, label):
    match(list(values), methods, label)
    need(all(sha_string(v) for v in [reference, *values.values()]), label)


def _check_methods(methods, label):
    for name, record in methods.items():
        where = f"{label} · {name}"
        for key in ("bound", "gap"):
            need(record[key] is None or finite(record[key]), where)
        gap, bound = record["gap"], record["bound"]
        need((gap is None) == (bound is None), where)
        if bound is not None:
            need(gap >= 0 and bound + 1e-7 >= record["objective"], where)
        for key in ("violations", "trace_violations"):
            if key in record:
                match(record[key], 0, where)
        need("error" not in record, where)


def _credit(methods, n, controls, label):
    # A realized excess is a reportable outcome, not a planning violation.
    for details in methods.values():
        for kind in ("capital", "loss"):
            realized = details["realized_"+kind]
            need(finite(realized) and realized >= 0, label)
            cap = n * controls[kind+"_each"][1]
            match(details["excess_"+kind], max(0.0, realized-cap), f"{label} · vượt {kind}")


def _risk(methods, replications, label):
    for details in methods.values():
        match(details["replications"], replications, label)
        rate = details["null_fwer"]
        low, high = details["null_wilson95"]
        need(all(finite(v) for v in (rate, low, high)) and 0 <= low <= rate <= high <= 1, label)
        match(rate, round(rate*replications)/replications, f"{label} · tần suất báo động giả")


def _series(root, pid, group, version, plan):
    model = fields_model(root, pid)
    seeds = plan["holdout_seeds"][:plan["core" if pid in CORE[:4] else "ordinary"]]
    fields(group, pid, state="VERIFIED", project=pid, profile="standard", params={},
           disclaimer=NOTICE, code_hash=version, seeds=seeds)
    scores.run_id(group["evidence"], pid)
    need(len(group["runs"]) == len(seeds), f"{pid} · số lượt")
    if pid in CORE:
        fields(group, pid, mode="holdout", title=model["title"], n=model["n"],
               unit=model["unit"], kpi=model["kpi"])
    if pid == "P04":
        controls = _literal(root/"projects/P04/model.py", "CONTROLS")
    if pid == "P12":
        replications = _literal(root/"projects/P12/design.py", "CONTROLS")["replications"][1]
    if pid in EXT:
        cfg = _config(root, pid, "standard", model["n"])
    panel = []
    for seed, observation in zip(seeds, group["runs"]):
        label = f"{pid}/{seed}"
        values, _, _ = scores.observation(model, {"version": version}, seed, plan, observation)
        panel.append(values)
        if pid in EXT:
            meta = observation["meta"]
            _successful(meta, label)
            _receipts(meta, model, label)
            match(meta["config_hash"], digest(orjson.dumps(cfg)), label)
            payload = {k: v for k, v in observation.items() if k != "meta"}
            match(digest(orjson.dumps(payload)), meta["metrics_hash"], f"{label} · dấu điểm")
        methods = observation["details" if pid in CORE else "methods"]
        _check_methods(methods, label)
        if pid == "P04":
            _credit(methods, model["n"], controls, label)
        if pid == "P12":
            _risk(methods, replications, label)
    means, calculated, *_ = scores.contrasts(panel, pid in EXT)
    if pid in CORE:
        match(group["mean"], means, f"{pid} · trung bình")
    match(list(group["paired"]), list(calculated), f"{pid} · thứ tự đối chứng")
    # Keep the legacy tolerance for t-intervals and cross-runtime standard deviations.
    for name, expected in calculated.items():
        label = f"{pid} · chênh lệch với {name}"
        saved = group["paired"][name]
        need(set(saved) == set(expected) and len(saved["ci95"]) == 2, label)
        for k in ("n", "wins", "ties", "losses", "mean", "best", "worst"):
            match(saved[k], expected[k], label)
        for x, y in zip([saved["sd"], *saved["ci95"]], [expected["sd"], *expected["ci95"]]):
            need(finite(x) and math.isclose(x, y, rel_tol=1e-10, abs_tol=1e-8), label)
    return means


def check_group(root, pid, group, version, plan):
    """Also protect callers of release.summarize_project outside of the CLI."""
    try:
        return _series(Path(root), pid, group, version, plan)
    except (KeyError, IndexError, AttributeError, TypeError, ArithmeticError) as exc:
        raise ValueError(f"{pid} · thiếu trường hoặc sai kiểu ({type(exc).__name__})") from exc


def _source_map(root, paths):
    return {p.relative_to(root).as_posix(): digest(lf(p)) for p in paths}


def _joined(root, paths):
    return digest(b"".join(p.relative_to(root).as_posix().encode() + b"\0" + lf(p) for p in paths))


def _attachments(root, pid, names):
    expected = {"pytest.txt"}
    if pid == "integrated":
        expected.update(("linked_input.json", "linked_joint.json", "linked_repaired.json",
                         "staff_bottleneck.json"))
    else:
        expected.update(("input.json", "config.json", "metrics.json", "detected.json"))
        expected.update(name+".json" for name in fields_model(root, pid)["methods"])
        if pid in EXT:
            expected.update(("wrong_value.json", "explanation.json"))
        else:
            expected.update(("forged_objective.json", "reason.json", f"{pid}_control_extremes.json"))
    need(expected <= set(names), f"{pid} · thiếu minh chứng kiểm định")


def _published_review(root, pid):
    review = verify_review(root, pid)
    _attachments(root, pid, read(root/review["review"])["artifacts_sha256"])
    return review


def _witness(root, pid, versions=None):
    """Integrated review, or latest extension review for --export, before copying."""
    merged = pid == "integrated"
    if merged:
        folder = root / "reports/reviews/integrated"
        checked = ("P01", "P02", "P03", "P04", "P07")
        tests = root / "tests/independent"
        sources = dict(
            solver=_source_map(root, (p for k in checked for p in (root/"projects"/k).rglob("*.py")
                                      if not p.name.startswith("test_"))),
            core=_source_map(root, (root/"src/retail_lab").rglob("*.py")),
            reviewer=_source_map(root, [*(p for p in tests.rglob("*.py") if not p.name.startswith("test_")),
                                        tests/"test_contract.py", tests/"test_integrated.py", root/"pytest.ini"]),
        )
        version = {p: versions[p] for p in checked}
    else:
        folders = sorted((root/"runs").glob(f"reviewer_{pid}_????????T????????????Z"))
        need(bool(folders), f"{pid} · thiếu lượt kiểm độc lập mới")
        folder = folders[-1]
        paths = [root/"lab.py", root/"extended.py", root/"requirements.lock"]
        for glob in ("configs/*.json", "src/retail_lab/*.py", "extensions/*.py", f"projects/{pid}/*.py"):
            paths += sorted(root.glob(glob))
        version = _joined(root, paths)
        paths += sorted(root.glob("tests/extended/*.py"))
        sources = _source_map(root, paths)
        need(f"tests/extended/test_{pid.lower()}.py" in sources, pid)
    need(not folder.is_symlink() and folder.resolve() == folder, pid)
    report = read(folder/"review.json")
    cmd = f"python tests/{'independent' if merged else 'extended'}/review.py {pid}"
    fields(report, pid, project=pid, notice=NOTICE, stable_sources=True, skipped_or_xfail=False,
           review_exit=0, pytest_exit=0, code_hash=version, sources_sha256_lf=sources, command=cmd)
    artifacts = {p.name: digest(file_bytes(p)) for p in folder.iterdir()
                 if p.is_file() and p.name != "review.json"}
    if not merged:
        fields(report, pid, review_hash=_joined(root, paths), pytest_config=digest(lf(root/"pytest.ini")))
    _attachments(root, pid, artifacts)
    fields(report, pid, artifacts_sha256=artifacts, log_sha256=artifacts["pytest.txt"])
    log = file_bytes(folder/"pytest.txt").decode("utf8")
    passed = len(re.findall(r" PASSED\s+\[", log))
    need(passed >= (2 if merged else 3) and re.findall(r"(\d+) passed\b", log) == [str(passed)]
         and not re.search(r"\d+ (skipped|deselected|xfailed|xpassed|failed|errors?)\b", log), pid)
    match(report["passed"], passed, pid)
    return dict(folder=folder, version=version, passed=passed, artifacts=artifacts,
                review_digest=digest(file_bytes(folder/"review.json")))


def _commands(root, acceptance, versions):
    commands = _literal(root/"tools/acceptance.py", "COMMANDS")
    fields(acceptance, "Nghiệm thu", notice=NOTICE, state="VERIFIED", freeze=versions)
    need(len(acceptance["commands"]) == len(commands) == 15, "Danh mục lệnh")
    for command, result in zip(commands, acceptance["commands"]):
        fields(result, command, command="python lab.py "+command, exit=0)
        _positive(result["wall_s"], command)
    tables = acceptance["tables"]
    required = ("accounts campaigns channels credit customers deposits future generation history "
                "households interactions products staff transactions").split()
    need(set(tables) == {name+".csv" for name in required} and
         all(_count(v) and v > 0 for v in tables.values()), "Bảng dữ liệu")
    model = acceptance["learning"]
    fields(model, "Hiệu chuẩn", notice=NOTICE, seed=42, profile="standard")
    for k in ("logit", "constant"):
        stat = model["metrics"][k]
        need(all(finite(stat[f]) and 0 <= stat[f] <= 1 for f in ("brier", "ece")), k)
        bins = stat["bins"]
        indices = [b["bin"] for b in bins]
        need(indices == sorted(set(indices)) and bins, k)
        for b in bins:
            need(_count(b["bin"]) and b["bin"] < 5 and _count(b["n"]) and b["n"] > 0, k)
            for f in ("estimate", "frequency"):
                need(finite(b[f]) and 0 <= b[f] <= 1, k)
        match(sum(r["n"] for r in stat["bins"]), stat["n"], k)
        ece = math.fsum(abs(b["estimate"]-b["frequency"]) * b["n"] for b in bins) / stat["n"]
        need(math.isclose(ece, stat["ece"], rel_tol=1e-14), k)
    match(model["metrics"]["constant"]["n"], model["metrics"]["logit"]["n"], "P10")

    review = _witness(root, "integrated", versions)
    cases = [(42, "small", {}), (43, "small", {}), (43, "small", {"budget_each": .95}),
             (42, "small", {"staff_pct": 0}),
             (42, "smoke", dict(staff_pct=40, budget_each=100, call_pct=100, sms_pct=100, app_pct=100))]
    need(len(acceptance["integration"]) == len(cases), "Số ca liên thông")
    for i, (item, (seed, profile, params)) in enumerate(zip(acceptance["integration"], cases)):
        meta, m = item["manifest"], item["metrics"]
        label = f"Liên thông {i+1}"
        _successful(meta, label)
        _run_id(meta["run_id"], "integrated")
        fields(meta, label, seed=seed, profile=profile, params=params, code_hash=review["version"])
        need(sha_string(meta["data_hash"]), label)
        independent = m["independent"]
        states = independent["status"]
        need(set(states) == {"P02","P03","P04"} and all(v in VALID for v in states.values()), label)
        need(all(_count(independent[k]) for k in ("distinct", "duplicates", "proposals"))
             and independent["duplicates"] <= independent["distinct"] <= independent["proposals"], label)
        fields(independent, label, feasible_comparator=False,
               conflict_rate=independent["duplicates"]/max(1, independent["distinct"]))
        for name in ("joint", "repaired"):
            row = m[name]
            fields(row, label, violations=0, remaining_conflicts=0)
            need(len(row["channel_load"]) == 3 and all(_count(q) for q in row["channel_load"]), label)
            match(sum(row["channel_load"]), row["contacts"], label)
            need(all(finite(row[k]) for k in ("net", "peak_load", "simulated_net", "simulated_spend"))
                 and 0 <= row["peak_load"] <= 1 and row["simulated_spend"] >= 0, label)
        diff = m["joint"]["net"] - m["repaired"]["net"]
        choice = "joint" if diff >= 0 else "repaired"
        fields(m, label, disclaimer=NOTICE, delta=diff, preferred=choice, preferred_net=m[choice]["net"])
    need(abs(diff) < 1e-8, "Thiếu ca dư nguồn lực")


def _reconcile(root, groups):
    report = read(root/"reports/reconciliation.json")
    expected = {(p, r["seed"], k): v for p in ("P01", "P03", "P07")
                for r in groups[p]["runs"] for k, v in r["scores"].items()}
    fields(report, "Đối soát", notice=NOTICE)
    for item in report["checks"]:
        key = item["project"], item["seed"], item["policy"]
        need(key in expected and type(item["seed"]) is int and finite(item["recomputed"]), "Đối soát")
        fields(item, str(key), reported=expected.pop(key), error=abs(item["recomputed"]-item["reported"]))
        need(item["error"] < 1e-7 and _count(item["terms"]) and _count(item["decisions"]), str(key))
    need(not expected, "Thiếu dòng đối soát")
    return report["checks"]


def _sensitivity(root, pid):
    raw = file_bytes(root/f"projects/{pid}/study.csv").decode("utf-8-sig")
    table = csv.DictReader(StringIO(raw), strict=True)
    cols = table.fieldnames
    need(cols and len(cols) == len(set(cols)) and "seed" in cols, pid)
    # The four development designs in projects/Pxx/experiment.py have fixed axes.
    _, time_column, score_column, size_column, _, controls = _literal(root/"tools/explorer.py", "STUDIES")[pid]
    need({time_column, score_column, size_column} <= set(cols), pid)
    need(("disclaimer" if pid == "P02" else "status") in cols, pid)
    if pid in ("P01", "P03"):
        need("violations" in cols, pid)
    pairs = set()
    for row in table:
        key = (int(row["seed"]), row[cols[1]])
        need(None not in row and key not in pairs and key[1], f"{pid} · độ nhạy")
        pairs.add(key)
        if "status" in row:
            need(row["status"] in VALID, f"{pid} · trạng thái đo độ nhạy")
        if "violations" in row:
            match(row["violations"], "0", pid)
        if "disclaimer" in row:
            match(row["disclaimer"], NOTICE, pid)
        need(float(row[time_column]) >= 0, pid)
        for field, val in row.items():
            if field not in (cols[1], "status", "disclaimer") and not (field in ("gap", "bound") and val == ""):
                need(math.isfinite(float(val)), f"{pid} · {field}")
    a, b = {k[0] for k in pairs}, {k[1] for k in pairs}
    need(set(controls) <= b, f"{pid} · thiếu đối chứng độ nhạy")
    seeds = {17,42,59} if pid in ("P01","P03") else {8,17,42}
    variants = {"P01":11, "P02":17, "P03":10, "P04":13}
    need(a == seeds and len(b) == variants[pid] and len(pairs) == len(a)*len(b), f"{pid} · lưới độ nhạy")


def _loads(root, versions, plan):
    loads = read(root/"reports/loads.json")
    fields(loads, "Tải", notice=NOTICE, state="VERIFIED", freeze={p: versions[p] for p in CORE[:4]})
    _run_id(loads["evidence"], "loads")
    controls_p04 = _literal(root/"projects/P04/model.py", "CONTROLS")
    grid = [(p, profile) for profile in ("small", "standard", "stress") for p in CORE[:4]]
    match([(r["project"], r["profile"]) for r in loads["runs"]], grid, "Thứ tự tải")
    sizes = read(root/"configs/profiles.json")
    for entry in loads["runs"]:
        pid, profile = entry["project"], entry["profile"]
        model = fields_model(root, pid)
        n = _literal(root/f"projects/{pid}/model.py", "SIZES", sizes)[profile]
        label = f"Tải {pid} {profile}"
        fields(entry, label, seed=42, n=n, violations=0)
        fields(entry["resources"], label, threads_requested=1)
        for v in (entry["wall_s"], entry["resources"]["process_peak_MiB"]):
            _positive(v, label)
        _hashes(entry["decisions"], model["methods"], entry["input_hash"], label)
        scores.measures(label, entry["methods"], model["methods"], entry["timing"])
        _check_methods(entry["methods"], label)
        if pid == "P04":
            _credit(entry["methods"], n, controls_p04, label)
    stress = loads["runs"][-1]
    model = fields_model(root, "P04")
    study = read(root/"reports/time_limit.json")
    fields(study, "Hạn giải", disclaimer=NOTICE)
    first, second = study["runs"]
    controls = stress["decisions"]
    for trial, seconds in zip(study["runs"], (4,30)):
        label = f"P04 · {seconds} giây"
        meta, cfg, metrics = trial["manifest"], trial["config"], trial["metrics"]
        _successful(meta, label)
        command = ["python", "lab.py", "run", "P04", "--profile", "stress", "--seed", "42"]
        if seconds == 30:
            _run_id(meta["run_id"], "run", "stress_timeout_comparison")
            command.extend(["--set", "seconds=30"])
        else:
            match(meta["run_id"], "stress", label)
        fields(meta, label, command=command, mode="load" if seconds == 4 else "run")
        need(finite(meta["cpu_s"]) and meta["cpu_s"] >= 0, label)
        fields(meta, label, project="P04", n=stress["n"], profile="stress", seed=42, as_of=plan["as_of"],
               methods=model["methods"], code_hash=versions["P04"], data_hash=stress["input_hash"],
               config_hash=digest(orjson.dumps(cfg)), metrics_hash=digest(orjson.dumps(metrics)))
        fields(meta["resources"], label, threads_requested=1)
        _positive(meta["resources"]["process_peak_MiB"], label)
        _hashes(meta["decisions"], model["methods"], meta["data_hash"], label)
        _receipts(meta, model, label)
        for policy in ("baseline", "density"):
            match(meta["decisions"][policy], controls[policy], label)
        default = _config(root, "P04", "stress", stress["n"])
        match(cfg, default if seconds == 4 else dict(default, seconds=30), label)
        fields(metrics, label, project="P04", title=model["title"], kpi=model["kpi"],
               unit=model["unit"], violations=0, disclaimer=NOTICE)
        values = scores.measures(label, metrics["methods"], model["methods"], meta["timing_s"])
        _check_methods(metrics["methods"], label)
        _credit(metrics["methods"], stress["n"], controls_p04, label)
        base = values["baseline"]
        delta = values["solve"]-base
        fields(metrics, label, delta=delta, delta_pct=100*delta/base if base > 0 else None)
    match(second["config"], {**first["config"], "seconds": 30}, "P04 · chỉ được đổi hạn giải")
    fields(first["manifest"], "Biên nhận tải P04", decisions=controls, timing_s=stress["timing"],
           wall_s=stress["wall_s"], resources=stress["resources"])
    match(first["metrics"]["methods"], stress["methods"], "P04 · phép đo 4 giây khác sổ tải")
    for policy in ("baseline", "density"):
        a, b = (trial["metrics"]["methods"][policy] for trial in study["runs"])
        match(dict(a, runtime_s=b["runtime_s"]), b, f"P04 · thay đổi đối chứng {policy}")
    change = second["metrics"]["methods"]["solve"]["kpi"] - first["metrics"]["methods"]["solve"]["kpi"]
    match(study["delta_k"], change, "P04 · chênh lệch hạn giải")
    return loads, study


def _stream(root, case, n, width):
    """Check the original P01 stream ledger without rerunning a million-row solver."""
    base = root/"reports/scale"
    folder = base/case/"P01"
    summary = read(base/(case+".json"))
    record, m = summary["manifest"], summary["metrics"]
    match(record, read(folder/"run_manifest.json"), case)
    match(m, read(folder/"metrics.json"), case)
    cfg = dict(n=n, block=width, seed=42, products=50, exact=n == 1000)
    match(read(folder/"config.json"), cfg, case)
    files = [root/"projects/P01"/(f+".py") for f in ("model","market","simulation","audit","stream")]
    files.append(root/"src/retail_lab/world.py")
    version = digest(b"".join(p.name.encode()+b"\0"+lf(p) for p in files))
    _successful(record, case)
    cmd = f"python -m projects.P01.stream --n {n} --block {width} --seed 42 --products 50"
    fields(record, case, project="P01", code_hash=version, mode="tiered_stream", config=cfg,
           processed=n, cohort=1000, command=cmd + (" --exact" if cfg["exact"] else ""))
    match(lf(folder/"command.log").decode(), record["command"]+"\nexit=0", case)
    fields(record["resources"], case, threads_requested=1)
    _positive(record["resources"]["process_peak_MiB"], case)
    fields(read(folder/"validator.json"), case, violations=0, blocks=n//width)
    fields(m, case, disclaimer=NOTICE, blocks=n//width, n=n, violations=0)
    names = ("baseline","greedy","solve")
    totals = {k: dict(used=[0]*4, contacts=0, kpi=0., objective=0., expected_cost=0.,
                      all_optimal=True) for k in names}
    chain, prices, terms = digest(orjson.dumps(cfg)), None, 0.
    edges = variables = 0
    counts = [0]*50
    lines = file_bytes(folder/"blocks.jsonl").splitlines(keepends=True)
    match(len(lines), n//width, case)
    for i, line in enumerate(lines):
        r = parse(line)
        chain = digest(chain.encode()+line)
        fields(r, case, start=i*width, size=width)
        need(sha_string(r["data_hash"]) and len(r["product_counts"]) == 50, case)
        need(_count(r["possible"]) and all(_count(v) for v in r["product_counts"]), case)
        counts = [a+b for a,b in zip(counts, r["product_counts"])]
        edges += r["possible"]
        variables += r["methods"]["solve"]["variables"]
        if i == 0:
            prices = r["prices"]
            need(len(prices)==4 and all(finite(v) and v>=0 for v in prices), case)
        match(r["prices"], prices, case)
        terms += r["dual_terms"]
        end = (i+1)*width
        limits = [end*p//100 for p in (6,15,22)] + [2500*end]
        match(list(r["methods"]), list(names), case)
        for k in names:
            a, row = totals[k], r["methods"][k]
            free = [x-y for x,y in zip(limits, a["used"])]
            charged = row["charged"]
            fields(row, case, offered=free, contacts=sum(charged[:3]), violations=0)
            need(len(charged)==4 and all(_count(v) and v<=limit for v,limit in zip(charged,free))
                 and row["contacts"] <= width and row["status"] in VALID and sha_string(row["decision_hash"]), case)
            a["used"] = [x+y for x,y in zip(a["used"], charged)]
            for metric in ("contacts","kpi","objective","expected_cost"):
                need(finite(row[metric]), case)
                a[metric] += row[metric]
            a["all_optimal"] &= row["status"] == "OPTIMAL"
    match(record["record_hash"], chain, f"{case} · chuỗi khối")
    objective = totals["solve"]["objective"]
    exact = len(lines)==1 and totals["solve"]["all_optimal"]
    bound = terms + math.fsum(x*y for x,y in zip(prices, limits[:3]+[limits[3]/1000]))
    need(bound+1e-7 >= max(r["objective"] for r in totals.values()), case)
    if exact:
        bound = objective
    fields(m, case, methods=totals, global_limits=limits, feasible_edges=edges,
           positive_variables=variables, product_counts=counts, active_products=sum(c>0 for c in counts),
           status="OPTIMAL" if exact else "FEASIBLE", bound=bound,
           gap=max(0.,bound-objective)/max(1e-9,objective))
    return summary


def preflight(root, *, extension_only=False, exporting=False):
    """Read inputs, return validated data, or raise ValueError. No output file is needed."""
    try:
        root = Path(root).resolve(strict=True)
        plan = read(root/"configs/evaluation.json")
        fields(plan, "Kế hoạch", version=1, ordinary=5, core=10)
        seeds = plan["holdout_seeds"]
        need(len(seeds) == len(set(seeds)) == 10 and all(_count(x) for x in seeds)
             and set(seeds).isdisjoint(plan["seeds"]), "Hạt đánh giá")
        out = dict(extended={}, reviews={}, means={})
        for p in EXT:
            review = _witness(root, p) if exporting else _published_review(root, p)
            group = read(root/f"reports/extended/{p}.json")
            out["means"][p] = check_group(root, p, group, review["version"], plan)
            if exporting:
                raw_runs.check(root/"runs", fields_model(root,p), review["version"], plan, group)
            out["extended"][p] = group
            out["reviews"][p] = review
        if extension_only:
            return out

        evidence = read(root/"reports/evaluation.json")
        groups = evidence["projects"]
        fields(evidence, "Đánh giá", notice=NOTICE, state="VERIFIED", plan=plan)
        match(list(groups), list(CORE), "Danh mục đánh giá")
        versions = {}
        for p in CORE:
            versions[p] = _published_review(root,p)["version"]
            check_group(root, p, groups[p], versions[p], plan)
        match(evidence["freeze"], versions, "Phiên bản đánh giá")
        acceptance = read(root/"reports/acceptance.json")
        _commands(root, acceptance, versions)
        checks = _reconcile(root, groups)
        for p in CORE[:4]:
            _sensitivity(root, p)
        loads, study = _loads(root, versions, plan)
        sizes = (("single",1000,1000), ("split",1000,250),
                 ("million",1000000,10000), ("ten-million",10000000,10000))
        streams = {k: _stream(root,k,n,b) for k,n,b in sizes}
        out.update(groups=groups, loads=loads, acceptance=acceptance, checks=checks,
                   time_limit=study, streams=streams)
        return out
    except (KeyError, IndexError, TypeError, AttributeError, ArithmeticError, SyntaxError,
            OSError, csv.Error, RuntimeError) as exc:
        raise ValueError(f"Hồ sơ thiếu hoặc không hợp lệ ({type(exc).__name__})") from exc


def table_bytes(rows):
    text = StringIO(newline="")
    writer = csv.DictWriter(text, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return text.getvalue().encode("utf-8-sig")


def publish(root, outputs):
    """Stage a complete batch, then replace files. Roll back ordinary I/O failures.

    Filesystem crashes and competing writes across multiple paths are out of scope.
    """
    root = Path(root).resolve(strict=True)
    with TemporaryDirectory(dir=root, prefix=".release-") as scratch:
        scratch = Path(scratch)
        ready = []
        for i, (target, raw) in enumerate(outputs.items()):
            target = Path(target).absolute()
            need(root in target.parents and target.resolve() == target and not target.is_symlink(),
                 "Đích nằm ngoài kho hoặc là liên kết")
            need(type(raw) is bytes, target.name)
            new, old = scratch/f"{i}.new", None
            new.write_bytes(raw)
            if target.exists():
                old = scratch/f"{i}.old"
                shutil.copy2(target, old)
            target.parent.mkdir(parents=True, exist_ok=True)
            ready.append((target,new,old))
        changed = []
        try:
            for target,new,old in ready:
                os.replace(new, target)
                changed.append((target,old))
        except BaseException:
            for target,old in reversed(changed):
                if old is None:
                    target.unlink()
                else:
                    os.replace(old,target)
            raise
