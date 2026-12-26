"""Independent scalar cash-flow reconstructions. Read persisted choices, never call a project scorer."""

from datetime import date, timedelta
from pathlib import Path
import math, sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lab  # noqa: F401
from retail_lab.engine import ROOT, RUNS, read, write, digest, code_hash, DISCLAIMER
from retail_lab.world import make_world


def contacts(d, rows, hidden):
    for row in rows:
        k = row["offer"]
        i, p, c = d["id"][k], d["product"][k], d["channel"][k]
        if row["id"] != i:
            raise ValueError("Contact id changed")
        demand = hidden["demand"][i]
        q0 = min(1, d["base"][k] * demand)
        increment = hidden["sensitivity"][i] * (d["response"][k] - d["base"][k])
        q1 = max(0, min(1, q0 + increment + (demand - 1) / 25))
        gross = d["margin"][p] * (q1 - q0)
        erosion = d["shift_share"] + min(1, d["risk"][i] * hidden["default"][i])
        yield gross - max(0, gross) * erosion - d["fees"][c] - q1 * d["gift"][p]


def deposits(d, rows, hidden):
    offers = {r["group"]: r for r in rows}
    terms = {t["months"]: t for t in d["terms"]}
    for customer in d["clients"]:
        if customer["group"] not in offers:
            continue
        i = customer["id"]
        r = offers[customer["group"]]
        term = terms[r["months"]]
        start = date.fromisoformat(customer["maturity"])
        month = start.replace(day=1)
        for _ in range(r["months"]):
            month = (month + timedelta(days=32)).replace(day=1)
        end = min(
            month + timedelta(days=start.day - 1),
            (month + timedelta(days=32)).replace(day=1) - timedelta(days=1),
        )
        scale = (end - start).days / d["basis"] / 10000
        q0, elasticity = customer["p0"], customer["elasticity"] * term["fit"]
        if not customer["auto"]:
            q0 = min(1, q0 * hidden["demand"][i])
            elasticity *= hidden["sensitivity"][i]
        q1 = 1 - (1 - q0) * math.exp(-r["bp"] * elasticity)
        added = customer["principal"] * (q1 - q0)
        external = added - min(customer["balance"], max(0, added) * customer["shift"])
        yield scale * (external * term["spread_bp"] - q1 * r["bp"] * customer["principal"])


def assignments(d, rows, hidden):
    jobs = {job["id"]: job for job in d["jobs"]}
    minutes = [0] * len(d["staff"])
    for r in rows:
        j = r["staff"]
        task = jobs[r["id"]]
        minutes[j] += task["minutes"]
        if minutes[j] > d["staff"][j]["minutes"]:
            raise ValueError("Overload")
        fee = task["switch"] if task["previous"] is not None and task["previous"] != j else 0
        yield task["value"] * hidden["demand"][r["id"]] - fee


def main():
    data = read(ROOT / "reports/evaluation.json")
    checks = []
    for pid, calculate in [("P01", contacts), ("P03", deposits), ("P07", assignments)]:
        group = data["projects"][pid]
        if group["code_hash"] != code_hash(pid):
            raise ValueError("Different build")
        for record in group["runs"]:
            seed = record["seed"]
            root = RUNS / group["evidence"] / str(seed) / pid
            if digest((root / "input.json").read_bytes()) != record["input_hash"]:
                raise ValueError("Input changed")
            d = read(root / "input.json")
            hidden = make_world(group["n"], seed)[1]
            for policy, expected in record["scores"].items():
                choice = root / (policy + ".json")
                if digest(choice.read_bytes()) != record["decision_hashes"][policy]:
                    raise ValueError("Decisions changed")
                rows = read(choice)["rows"]
                values = list(calculate(d, rows, hidden))
                score = math.fsum(values)
                if not math.isclose(score, expected, rel_tol=1e-10, abs_tol=1e-7):
                    raise ValueError((pid, seed, policy, score, expected))
                checks.append(
                    dict(
                        project=pid,
                        seed=seed,
                        policy=policy,
                        decisions=len(rows),
                        terms=len(values),
                        recomputed=score,
                        reported=expected,
                        error=abs(score - expected),
                    )
                )
    print(len(checks), "matched", max(r["error"] for r in checks))
    write(ROOT / "reports/reconciliation.json", dict(notice=DISCLAIMER, checks=checks))


if __name__ == "__main__":
    main()
