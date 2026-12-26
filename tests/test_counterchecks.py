"""Read locked decisions and reconstruct hidden KPIs without calling any project scorer.

Run from the repository root after tools/evaluate.py to recheck the first holdout.
Pytest uses four fresh smoke fixtures so downloaded large datasets are unnecessary.
"""
from __future__ import annotations

import calendar
from datetime import date
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"


def shocks(seed, n):
    """Only reconstruct the third stream specified in world.py, in batches of at most 1,000."""
    stream = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(2,)))
    drift = float(stream.standard_normal()) * 0.095
    columns = []
    for sd, mean in ((0.27, drift), (0.31, -drift), (0.35, drift / 2)):
        x = []
        for start in range(0, n, 1000):
            for z in stream.standard_normal(min(n - start, 1000)):
                v = math.exp(mean + sd * (z - sd / 2))
                x.append(min(2., max(0.3, v)))
        columns.append(x)
    return columns


def campaign(data, rows, cfg, hidden):
    demand, sensitivity, default = hidden
    net, reserves, expenses = [], [], []
    for row in rows:
        i, j, c = row["id"], row["offer"], row["channel"]
        p = data["product"][j]
        no_contact = min(1., data["base"][j] * demand[i])
        response_effect = (data["response"][j] - data["base"][j]) * sensitivity[i]
        conditional = min(1., max(0., no_contact + response_effect + 0.04 * (demand[i] - 1.)))
        incremental = (conditional - no_contact) * data["margin"][p]
        penalty = min(1., data["risk"][i] * default[i]) + data["shift_share"]
        reserves.append(data["fees"][c] + data["gift"][p])
        expenses.append(data["fees"][c] + conditional * data["gift"][p])
        net.append(incremental - max(0., incremental) * penalty - expenses[-1])
    return dict(kpi=math.fsum(net), committed_k=math.fsum(reserves), expected_cost_k=math.fsum(expenses))


def pricing(data, rows, cfg, hidden):
    demand, sensitivity, _ = hidden
    months = (1., 1., 1.12, 1.24, 1.13, .94, .88, .91, .96, .9, .94, .98)
    changes = []
    overhead = 12 * len(rows) * len(data["id"]) * cfg["overhead"]
    for i in data["id"]:
        act, digital, spend = (data[k][i] for k in ("activity", "digital", "spend"))
        segment = data["segment"][i]
        existing = math.exp(.2 + act - .2 * digital)
        unbundled = math.exp(.05 + .5 * digital)
        total = 1. + existing + unbundled
        old_cash = 12 * (existing * (5. + .0015 * spend) + unbundled * (1. + .0012 * spend))
        old_average = old_cash / total
        utility = .48 * digital + .3 * act + .3 * math.log1p(data["income"][i] / 16000.)
        realized = [min(1., m * cfg["usage"] * demand[i] * (.08 + .42 * act + .28 * digital)) for m in months]
        new_cash = old_cash
        for row in rows:
            t = row["tier"] - 1
            upgrade = row["benefit"] - 1
            fee = 0. if data["balance"][i] >= row["waiver"] else row["fee"]
            price = (.063 - .017 * segment - .004 * digital) * cfg["elasticity"] * sensitivity[i]
            appeal = (.36 + .29 * t + .34 * upgrade) * math.fsum(realized) / 6.
            mass = demand[i] * math.exp(utility - .68 * abs(segment - t) + appeal - price * fee)
            spend_margin = .009 * spend * (.05 + .025 * (t + upgrade))
            benefit = (10., 25., 48.)[t] * (1. + .5 * upgrade)
            flow = 12 * (.0015 * spend + fee - 2. - t)
            flow += math.fsum(use * (m * spend_margin - benefit) for use, m in zip(realized, months))
            new_cash += mass * flow
            total += mass
        changes.append(new_cash / total - old_average)
    return dict(kpi=math.fsum(changes) - overhead, overhead_k=overhead)


def renewals(data, rows, cfg, hidden):
    demand, sensitivity, _ = hidden
    plans = {offer["group"]: offer for offer in rows}
    terms = {term["months"]: term for term in data["terms"]}
    net, new, shifted, reserved, paid, prior = [], [], [], [], [], []
    for client in data["clients"]:
        if client["group"] not in plans:
            continue
        plan = plans[client["group"]]
        term = terms[plan["months"]]
        start = date.fromisoformat(client["maturity"])
        y, m = divmod(start.month + plan["months"] - 1, 12)
        year = start.year + y
        end = date(year, m + 1, min(start.day, calendar.monthrange(year, m + 1)[1]))
        factor = (end - start).days / (10000 * data["basis"])
        i = client["id"]
        natural = client["p0"]
        elasticity = client["elasticity"] * term["fit"]
        if not client["auto"]:
            natural = min(1., natural * demand[i])
            elasticity *= sensitivity[i]
        extra = (1. - natural) * (1. - math.exp(-plan["bp"] * elasticity))
        new.append(extra * client["principal"])
        shifted.append(min(client["balance"], new[-1] * client["shift"]))
        reserved.append(client["principal"] * factor * plan["bp"])
        prior.append(natural * reserved[-1])
        paid.append(prior[-1] + extra * reserved[-1])
        net.append((new[-1] - shifted[-1]) * term["spread_bp"] * factor - paid[-1])
    return dict(kpi=math.fsum(net), internal_k=math.fsum(shifted), extra_product_k=math.fsum(new),
                extra_bank_k=math.fsum(new) - math.fsum(shifted), reserved_k=math.fsum(reserved),
                expected_cost_k=math.fsum(paid), already_renewing_cost_k=math.fsum(prior))


def limits(data, rows, cfg, hidden):
    demand, sensitivity, default = hidden
    info, revenue, loss, capital = [], [], [], []
    for row in rows:
        i, j = row["id"], row["offer"]
        offer, profile = data["offers"][j], data["profiles"][i]
        action = offer["action"]
        if action == "review":
            info.append(offer["info"] * sensitivity[i] - cfg["review_cost"])
            continue
        increment = offer["limit"] - profile["old"]
        drawn = offer["q"] * increment * min(1., offer["u"] * demand[i] * cfg["util_shock"])
        exposed = increment * cfg["conversion"] + drawn * (1. - cfg["conversion"])
        pd = min(1., profile["risk"] * (1. + .9 * cfg[action]) * default[i] * cfg["pd_shock"])
        capital.append(exposed * cfg["capital_rate"])
        loss.append(exposed * offer["lgd"] * pd)
        revenue.append(drawn * (cfg["margin"] - cfg["funding_shock"]) - cfg["processing"])
    used, lost = math.fsum(capital), math.fsum(loss)
    return dict(kpi=math.fsum(info) + math.fsum(revenue) - used * cfg["cost_equity"] - lost,
                realized_capital=used, realized_loss=lost, excess_capital=max(0., used - data["capital_cap"]),
                excess_loss=max(0., lost - data["loss_cap"]), reviews=len(info), increases=len(revenue))


CHECKS = {"P01": campaign, "P02": pricing, "P03": renewals, "P04": limits}


def read(path):
    return json.loads(path.read_bytes())


def close(actual, expected, field):
    if not math.isclose(actual, expected, abs_tol=1e-6, rel_tol=1e-10):
        raise ValueError(f"Mismatch at {field}: {actual} vs {expected}")


def reconstruct(folder, *, expected_version, seed, release_row=None):
    meta = read(folder / "run_manifest.json")
    pid = folder.name
    if (meta["project"] != pid or meta["state"] != "VERIFIED" or meta["exit_code"] != 0
            or meta["code_hash"] != expected_version or meta["seed"] != seed):
        raise ValueError("Different code, seed or run status")

    def pinned(name, checksum):
        raw = (folder / (name + ".json")).read_bytes()
        if sha256(raw).hexdigest() != checksum:
            raise ValueError(f"Different evidence in {name}")
        return json.loads(raw)

    cfg = pinned("config", meta["config_hash"])
    data = pinned("input", meta["data_hash"])
    hidden = shocks(seed, cfg["n"])
    calculations = {}
    for method in meta["methods"]:
        decision = pinned(method, meta["decisions"][method])
        calculations[method] = CHECKS[pid](data, decision["rows"], cfg, hidden)
    # Only open the reported outcomes once all scores have been independently calculated.
    metrics = pinned("metrics", meta["metrics_hash"])
    for method, card in calculations.items():
        for key, value in card.items():
            close(value, metrics["methods"][method][key], f"{pid}/{method}/{key}")
    delta = calculations["solve"]["kpi"] - calculations["baseline"]["kpi"]
    close(delta, metrics["delta"], f"{pid}/delta")
    if release_row is not None:
        if (meta["data_hash"] != release_row["input_hash"] or meta["decisions"] != release_row["decision_hashes"]
                or release_row["seed"] != seed or set(release_row["scores"]) != set(calculations)):
            raise ValueError("Release row and locked evidence disagree")
        for method, card in calculations.items():
            close(card["kpi"], release_row["scores"][method], f"release/{pid}/{method}")
    return {"seed": seed, "code": expected_version, "delta": delta, "methods": calculations}


@pytest.mark.parametrize("pid", CHECKS)
def test_independent_post_decision_cashflows(tmp_path, pid):
    from retail_lab.engine import code_hash, execute

    seed = 136670
    execute(pid, "smoke", seed, tmp_path)
    folder = tmp_path / pid
    result = reconstruct(folder, expected_version=code_hash(pid), seed=seed)
    assert "solve" in result["methods"] and "baseline" in result["methods"]
    path = folder / "solve.json"
    path.write_text('{"rows":[]}', encoding="utf-8")
    with pytest.raises(ValueError, match="Different evidence in solve"):
        reconstruct(folder, expected_version=code_hash(pid), seed=seed)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.path.insert(0, str(ROOT / "src"))
    from retail_lab.engine import code_hash

    evaluation = read(ROOT / "reports" / "evaluation.json")
    if evaluation["state"] != "VERIFIED":
        raise ValueError("Run tools/evaluate.py to completion first")
    seed = read(ROOT / "configs" / "evaluation.json")["holdout_seeds"][0]
    output = {"notice": NOTICE, "verified": {}}
    for pid in CHECKS:
        info = evaluation["projects"][pid]
        if info["code_hash"] != code_hash(pid) or info["state"] != "VERIFIED":
            raise ValueError(f"Regenerate evaluation for {pid}")
        record = next(item for item in info["runs"] if item["seed"] == seed)
        folder = ROOT / "runs" / info["evidence"] / str(seed) / pid
        output["verified"][pid] = reconstruct(
            folder, expected_version=info["code_hash"], seed=seed, release_row=record)
    # Separately label the adverse example, chosen after observing the outcomes.
    credit = evaluation["projects"]["P04"]
    worst = max(credit["runs"], key=lambda r: r["details"]["solve"]["excess_capital"])
    folder = ROOT / "runs" / credit["evidence"] / str(worst["seed"]) / "P04"
    worst_case = reconstruct(folder, expected_version=credit["code_hash"],
                             seed=worst["seed"], release_row=worst)
    close(worst_case["methods"]["solve"]["excess_capital"],
          worst["details"]["solve"]["excess_capital"], "P04 adverse capital excess")
    output["post_hoc_capital_stress_P04"] = worst_case
    print(json.dumps(output, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
