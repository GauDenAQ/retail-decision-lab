"""Out-of-core P01. One active tier per eligible family and customer.

Money is kVND except fields suffixed _vnd. Every block consumes a prefix
of one global resource ledger. Never report this as a global integer solve.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import math
from pathlib import Path
import platform
import time

import numpy as np
import orjson
import scipy
from threadpoolctl import threadpool_limits

from retail_lab import DISCLAIMER
from retail_lab.engine import dump, read, write, resources
from retail_lab.world import make_world, KEYS
from . import model, audit

COHORT = 1000
MAX_BLOCK = 20000
POLICIES = {"baseline": model.baseline, "greedy": model.greedy, "solve": model.solve}
CHANNEL_PCT = (6, 15, 22)
VND_PER_CLIENT = 2500


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _version() -> str:
    import retail_lab.world as source
    folder = Path(__file__).resolve().parent
    files = [folder / f for f in ("model.py", "market.py", "simulation.py", "audit.py", "stream.py")]
    files.append(Path(source.__file__))
    return _sha(b"".join(p.name.encode() + b"\0" + p.read_bytes().replace(b"\r\n", b"\n") for p in files))


def _integer(value: int, minimum: int, maximum: int) -> None:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"Expected integer in [{minimum}, {maximum}]")


def _population(start: int, size: int, seed: int) -> tuple[dict, dict]:
    """Fixed cohorts make latent effects independent of optimization blocks."""
    end = start + size
    observed = {k: [] for k in KEYS}
    hidden = {k: [] for k in ("demand", "default", "sensitivity", "u")}
    for group in range(start // COHORT, (end - 1) // COHORT + 1):
        local = np.random.SeedSequence([seed, group, 303]).generate_state(2)
        stream_seed = int(local[0]) + 2**32 * int(local[1])
        world, truth = make_world(COHORT, stream_seed)
        lo = max(start - COHORT * group, 0)
        hi = min(end - COHORT * group, COHORT)
        for name in observed:
            observed[name].append(world[name][lo:hi])
        for name in hidden:
            hidden[name].append(truth[name][lo:hi])
    world = {k: np.concatenate(v) for k, v in observed.items()}
    world["id"] = np.arange(size)
    return world, {k: np.concatenate(v) for k, v in hidden.items()}


def build_block(start: int, size: int, seed: int, products: int = 50) -> tuple[dict, dict]:
    """Map each customer to a mutually exclusive price tier in each product family."""
    _integer(start, 0, 10_000_000)
    _integer(size, 1, MAX_BLOCK)
    _integer(seed, 0, 2**63 - 1)
    _integer(products, 6, 120)
    if start + size > 10_000_000:
        raise ValueError("Population outside the study range")
    world, truth = _population(start, size, seed)
    data = model.generate(world, {"products": 6})
    product = np.arange(products)
    family = product % 6
    variants = np.bincount(family, minlength=6)
    position = (product // 6 + .5) / variants[family]
    margin = data["margin"][family] * (.80 + .40 * position)
    gift = np.rint(data["gift"][family] * (.70 + .60 * position) * 20) / 20
    # A bounded rank proxy from current spending, never an ID or a hidden outcome.
    if len(data["id"]):
        group = data["product"]
        i = data["id"]
        # Family 2 has a base eligibility cutoff of 4,000 kVND.
        spend_above_floor = world["spend"][i] - 4000. * (group == 2)
        rank = spend_above_floor / (spend_above_floor + 6200.)
        tier = (rank * variants[group]).astype(int)
        p = group.astype(int) + 6 * tier
        data["product"] = p.astype(np.int16)
        fee = data["fees"][data["channel"]]
        gross = (data["response"] - data["base"]) * margin[p]
        drag = np.maximum(gross, 0.) * (data["shift_share"] + data["risk"][i])
        data["value"] = gross - fee - data["response"] * gift[p] - drag
        data["cost"] = np.rint((fee + gift[p]) * 1000) / 1000
    data.update(gift=gift, margin=margin, offset=start, products=products,
                spend=world["spend"], population_rule="fixed_cohorts_v1")
    return data, truth


def _limits(n: int) -> list[int]:
    """Three channel counts and a hard commitment in integer VND."""
    return [n * p // 100 for p in CHANNEL_PCT] + [n * VND_PER_CLIENT]


def _audit_tiers(data: dict, rows: list[dict]) -> None:
    for row in rows:
        j, i = row["offer"], row["id"]
        p = int(data["product"][j])
        family = p % 6
        count = len(range(family, data["products"], 6))
        spend = float(data["spend"][i]) - (4000. if family == 2 else 0.)
        if p // 6 != math.floor(spend / (spend + 6200.) * count):
            raise ValueError("Tier outside customer's eligibility band")


def _dual_terms(data: dict, prices: list[float]) -> float:
    """Common dual prices across the entire population, never separate block bounds."""
    best = np.zeros(data["n"])
    if len(data["id"]):
        p = np.asarray(prices)
        if not np.isfinite(p).all() or (p < 0).any():
            raise ValueError("Invalid dual prices")
        adjusted = data["value"] - p[data["channel"]] - p[-1] * data["cost"]
        np.maximum.at(best, data["id"], adjusted)
    return float(best.sum())


def _batch(start: int, size: int, seed: int, products: int, used: dict,
           prices: list | None, exact: bool) -> tuple[dict, dict]:
    times = {}
    begin = time.perf_counter()
    d, truth = build_block(start, size, seed, products)
    times["generate"] = time.perf_counter() - begin
    now = time.perf_counter()
    raw = dump(d)
    data_digest = _sha(raw)
    plain = orjson.loads(raw)
    del raw
    times["serialize"] = time.perf_counter() - now
    ceilings = _limits(start + size)
    outcomes, pending = {}, {}
    cfg = {"milp_edges": 50000 if exact else 0, "seconds": 25., "dual_steps": 25}
    for name, policy in POLICIES.items():
        available = [cap - prev for cap, prev in zip(ceilings, used[name])]
        if min(available) < 0:
            raise ValueError("Resource ledger underflow")
        local = dict(d, capacities=available[:3], budget=available[3] / 1000)
        now = time.perf_counter()
        solution = policy(local, cfg)
        times[name] = time.perf_counter() - now
        pending[name] = (solution, available)
    # No scoring information supplied to the allocations.
    for name, (solution, available) in pending.items():
        now = time.perf_counter()
        frozen = dump(solution)
        answer = orjson.loads(frozen)
        projected = dict(plain, capacities=available[:3], budget=available[3] / 1000)
        errors = audit.check(projected, answer, {})
        if errors:
            raise ValueError(f"{name} failed audit: {errors[:3]}")
        _audit_tiers(projected, answer["rows"])
        charges = [0, 0, 0, 0]
        for row in answer["rows"]:
            charges[row["channel"]] += 1
            charges[3] += round(projected["cost"][row["offer"]] * 1000)
        if any(x > cap for x, cap in zip(charges, available)):
            raise ValueError("Cash or channel limit exceeded")
        times["audit"] = times.get("audit", 0.) + time.perf_counter() - now
        now = time.perf_counter()
        measured = model.evaluate(d, answer, truth, cfg)
        times["evaluate"] = times.get("evaluate", 0.) + time.perf_counter() - now
        outcomes[name] = dict(offered=available, charged=charges, objective=answer["objective"],
                              decision_hash=_sha(frozen), contacts=len(answer["rows"]),
                              kpi=measured["kpi"], expected_cost=measured["expected_cost_k"],
                              status=answer["status"], method=answer["method"], violations=0)
        if name == "solve":
            prices = prices if prices is not None else answer.get("prices", [0.] * 4)
            outcomes[name].update(variables=answer["variables"],
                                  preview=[dict(r, id=r["id"] + start) for r in answer["rows"][:2]])
    return dict(start=start, size=size, data_hash=data_digest, possible=len(d["id"]),
                product_counts=np.bincount(d["product"].astype(int), minlength=products).tolist(),
                prices=prices, dual_terms=_dual_terms(d, prices), methods=outcomes), times


def _initial(products: int) -> dict:
    return dict(rows=0, edges=0, variables=0, chunks=0, terms=0., prices=None, counts=[0] * products,
                methods={k: dict(used=[0] * 4, kpi=0., objective=0., expected_cost=0., contacts=0,
                                 all_optimal=True) for k in POLICIES})


def _used(state: dict) -> dict:
    return {k: v["used"] for k, v in state["methods"].items()}


def _consume(state: dict, batch: dict) -> None:
    if batch["start"] != state["rows"] or batch["size"] <= 0:
        raise ValueError("Overlapping or missing population range")
    if state["prices"] is not None and state["prices"] != batch["prices"]:
        raise ValueError("Dual prices must be common to all blocks")
    state["prices"] = batch["prices"]
    state["terms"] += batch["dual_terms"]
    state["rows"] += batch["size"]
    state["chunks"] += 1
    state["edges"] += batch["possible"]
    state["variables"] += batch["methods"]["solve"]["variables"]
    state["counts"] = [u + v for u, v in zip(state["counts"], batch["product_counts"])]
    limits = _limits(state["rows"])
    for name in POLICIES:
        m = state["methods"][name]
        book = batch["methods"][name]
        allowed = [x - y for x, y in zip(limits, m["used"])]
        if book["offered"] != allowed or book["violations"] or len(book["charged"]) != 4:
            raise ValueError("Inconsistent resource ledger")
        if (any(type(a) is not int or not 0 <= a <= b for a, b in zip(book["charged"], allowed))
                or sum(book["charged"][:3]) != book["contacts"] or book["contacts"] > batch["size"]):
            raise ValueError("Channel or cash overcommitment")
        m["used"] = [x + y for x, y in zip(m["used"], book["charged"])]
        for field in ("kpi", "objective", "expected_cost", "contacts"):
            m[field] += book[field]
        m["all_optimal"] = m["all_optimal"] and book["status"] == "OPTIMAL"


def _summary(state: dict) -> dict:
    limits = _limits(state["rows"])
    bound = state["terms"] + math.fsum(x * y for x, y in zip(state["prices"], limits[:3] + [limits[3]/1000]))
    objective = state["methods"]["solve"]["objective"]
    exact = state["chunks"] == 1 and state["methods"]["solve"]["all_optimal"]
    if bound + 1e-7 < max(s["objective"] for s in state["methods"].values()):
        raise ValueError("Invalid upper bound")
    if exact:
        bound = objective
    return dict(disclaimer=DISCLAIMER, n=state["rows"], blocks=state["chunks"],
                feasible_edges=state["edges"], positive_variables=state["variables"],
                active_products=sum(c > 0 for c in state["counts"]), product_counts=state["counts"],
                global_limits=limits, methods=state["methods"], status="OPTIMAL" if exact else "FEASIBLE",
                bound=bound, gap=max(0., bound - objective) / max(1e-9, objective), violations=0)


def _check_params(n: int, block: int, seed: int, products: int, exact: bool) -> None:
    _integer(n, 1, 10_000_000)
    _integer(block, 1, MAX_BLOCK)
    _integer(seed, 0, 2**63 - 1)
    _integer(products, 6, 120)
    if exact and n > 1000:
        raise ValueError("Exact comparisons limited to n <= 1000")


def _validate_records(root: Path, index: int | None = None) -> tuple[dict, dict, str]:
    folder = root / "P01"
    meta = read(folder / "run_manifest.json")
    cfg = meta["config"]
    if (read(folder / "config.json") != cfg or meta.get("mode") != "tiered_stream"
            or meta.get("project") != "P01" or meta.get("cohort") != COHORT):
        raise ValueError("Inconsistent configuration or run manifest")
    _check_params(**cfg)
    if meta["code_hash"] != _version():
        raise ValueError("Source version mismatch")
    state = _initial(cfg["products"])
    chain = _sha(dump(cfg))
    seen = False
    with (folder / "blocks.jsonl").open("rb") as records:
        for position, line in enumerate(records):
            item = orjson.loads(line)
            if item["size"] != min(cfg["block"], cfg["n"] - state["rows"]):
                raise ValueError("Invalid chunk size")
            if index == position:
                with threadpool_limits(limits=1):
                    rebuilt, _ = _batch(state["rows"], item["size"], cfg["seed"], cfg["products"],
                                        _used(state), state["prices"], cfg["exact"])
                if rebuilt != item:
                    raise ValueError("Replayed data, allocation or scores differ")
                seen = True
            _consume(state, item)
            chain = _sha(chain.encode() + line)
    if index is not None and not seen:
        raise ValueError("Block index not found")
    if chain != meta["record_hash"] or state["rows"] != meta["processed"]:
        raise ValueError("Checkpoint and records disagree")
    return meta, state, chain


def _validator(state: dict) -> dict:
    return dict(violations=0, blocks=state["chunks"],
                checks=["independent offer valuation", "tier membership", "integer VND commitments",
                        "global prefix capacities", "disjoint id intervals", "common upper bound"])


def replay(root: Path, index: int = 0) -> dict:
    folder = root / "P01"
    files = ("config.json", "run_manifest.json", "blocks.jsonl", "metrics.json",
             "validator.json", "command.log")
    if any(not (folder / filename).is_file() for filename in files):
        raise ValueError("Missing stream evidence")
    meta, state, _ = _validate_records(root, index)
    summary = _summary(state)
    if (meta["state"] != "VERIFIED" or meta.get("exit_code") != 0
            or state["rows"] != meta["config"]["n"] or read(folder / "validator.json") != _validator(state)
            or (folder / "command.log").read_text(encoding="utf8") != meta["command"] + "\nexit=0"
            or summary != read(folder / "metrics.json")):
        raise ValueError("Incomplete or altered aggregate")
    return summary


def execute(n: int, block: int, seed: int, products: int, root: Path,
            exact: bool = False, resume: bool = False) -> dict:
    """Write compact block evidence and atomic checkpoints, never overwrite a previous run."""
    _check_params(n, block, seed, products, exact)
    cfg = dict(n=n, block=block, seed=seed, products=products, exact=exact)
    folder = root / "P01"
    if resume:
        meta, state, chain = _validate_records(root)
        if cfg != meta["config"] or meta["state"] == "VERIFIED":
            raise ValueError("Cannot resume a completed or incompatible run")
        meta.pop("error", None)
    else:
        folder.mkdir(parents=True, exist_ok=False)
        state = _initial(products)
        chain = _sha(dump(cfg))
        meta = dict(disclaimer=DISCLAIMER, mode="tiered_stream", project="P01", code_hash=_version(),
                    state="RUNNING", exit_code=None, record_hash=chain, processed=0, run_id=root.name,
                    started=datetime.now(timezone.utc).isoformat(), config=cfg, timing_s={},
                    wall_s=0., cpu_s=0., cohort=COHORT, python=platform.python_version(),
                    scipy=scipy.__version__, numpy=np.__version__, orjson=orjson.__version__,
                    command=f"python -m projects.P01.stream --n {n} --block {block} --seed {seed} "
                            f"--products {products}" + (" --exact" if exact else ""))
        write(folder / "run_manifest.json", meta)
        write(folder / "config.json", cfg)
        (folder / "blocks.jsonl").touch(exist_ok=False)
    wall, cpu = time.perf_counter(), time.process_time()
    previous_wall, previous_cpu = meta["wall_s"], meta["cpu_s"]
    try:
        with threadpool_limits(limits=1), (folder / "blocks.jsonl").open("ab") as stream:
            for start in range(state["rows"], n, block):
                item, timing = _batch(start, min(block, n - start), seed, products, _used(state),
                                      state["prices"], exact)
                _consume(state, item)
                line = dump(item) + b"\n"
                stream.write(line)
                stream.flush()
                chain = _sha(chain.encode() + line)
                for name, elapsed in timing.items():
                    meta["timing_s"][name] = meta["timing_s"].get(name, 0.) + elapsed
                meta.update(record_hash=chain, processed=state["rows"], state="RUNNING", exit_code=None,
                            wall_s=previous_wall + time.perf_counter() - wall,
                            cpu_s=previous_cpu + time.process_time() - cpu)
                write(folder / "run_manifest.json", meta)
                if state["chunks"] % 50 == 0:
                    print(f"{state['rows']:,}/{n:,}", flush=True)
        summary = _summary(state)
        write(folder / "metrics.json", summary)
        _, restored, _ = _validate_records(root)
        if restored != state or read(folder / "metrics.json") != _summary(restored):
            raise ValueError("Ledger round-trip failed")
        write(folder / "validator.json", _validator(state))
        meta.update(state="VERIFIED", exit_code=0, resources=resources(),
                    wall_s=previous_wall + time.perf_counter() - wall,
                    cpu_s=previous_cpu + time.process_time() - cpu)
        return summary
    except BaseException as exc:
        meta.update(state="FAILED", exit_code=1, error=type(exc).__name__)
        raise
    finally:
        write(folder / "run_manifest.json", meta)
        (folder / "command.log").write_text(meta["command"] + "\nexit=" + str(meta["exit_code"]), encoding="utf8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=1000)
    parser.add_argument("--block", type=int, default=10000)
    parser.add_argument("--products", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--exact", action="store_true", help="Use MILP for n <= 1000")
    parser.add_argument("--index", type=int, default=0)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--replay", type=Path)
    mode.add_argument("--resume", type=Path)
    args = parser.parse_args()
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    root = args.replay or args.resume or (Path("runs") / ("solver_stream_" + now))
    print(DISCLAIMER)
    print(root, flush=True)
    if args.replay:
        result = replay(root, args.index)
    elif args.resume:
        result = execute(**read(root / "P01" / "config.json"), root=root, resume=True)
    else:
        result = execute(args.n, args.block, args.seed, args.products, root, args.exact)
    meta = read(root / "P01" / "run_manifest.json")
    print("n", result["n"], "blocks", result["blocks"], "products", result["active_products"],
          "edges", result["feasible_edges"], "variables", result["positive_variables"])
    print(result["methods"])
    print(result["status"], "bound", result["bound"], "gap", result["gap"],
          "violations", result["violations"], "wall_s", meta["wall_s"],
          "peak_MiB", meta["resources"].get("process_peak_MiB"))


if __name__ == "__main__":
    main()
