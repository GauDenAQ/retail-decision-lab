"""Roll up saved block ledgers without rerunning P01."""

from math import fsum
from . import close, digest, lf, parse, read, require

SPEC = {
    "single": (1000, 1000),
    "split": (1000, 250),
    "million": (10**6, 10000),
    "ten-million": (10**7, 10000),
}
METHODS = ("baseline", "greedy", "solve")


def limits(n):
    return [6 * n // 100, 15 * n // 100, 22 * n // 100, 2500 * n]


def ledger(lines, config_raw, published):
    meta, metric = published["manifest"], published["metrics"]
    config = parse(config_raw)
    n, step = config["n"], config["block"]
    require(
        meta["config"] == config and config["products"] == 50 and config["seed"] == 42,
        "P01 scope",
    )
    require(
        meta["processed"] == n == metric["n"]
        and meta["state"] == "VERIFIED"
        and meta["exit_code"] == metric["violations"] == 0,
        "P01 incomplete",
    )
    require(step * len(lines) == n and len(lines) == metric["blocks"], "P01 shape")
    chain = digest(config_raw)
    usage = {k: [0] * 4 for k in METHODS}
    methods = {k: [] for k in METHODS}
    seen = set()
    products = [0] * 50
    terms = []
    edges = variables = 0
    for i, line in enumerate(lines):
        chain = digest(chain.encode() + line)
        item = parse(line)
        require(item["start"] == i * step and item["size"] == step, "P01 ranges")
        require(item["data_hash"] not in seen, "P01 duplicate block")
        seen.add(item["data_hash"])
        if i == 0:
            price = item["prices"]
        require(
            item["prices"] == price and len(price) == 4 and min(price) >= 0,
            "P01 prices",
        )
        terms.append(item["dual_terms"])
        possible = item["possible"]
        counts = item["product_counts"]
        require(
            sum(counts) == possible
            and len(counts) == 50
            and all(type(c) is int and c >= 0 for c in counts),
            "P01 edges",
        )
        products = [a + b for a, b in zip(products, counts, strict=True)]
        positive = item["methods"]["solve"]["variables"]
        require(0 <= positive <= possible, "P01 positive variables")
        edges += possible
        variables += positive
        require(set(item["methods"]) == set(METHODS), "P01 methods")
        for name, entry in item["methods"].items():
            charges = entry["charged"]
            require(
                sum(charges[:3]) == entry["contacts"] <= step
                and entry["violations"] == 0,
                "P01 contacts",
            )
            for j, (exposure, ceiling) in enumerate(
                zip(charges, limits((i + 1) * step), strict=True)
            ):
                require(
                    entry["offered"][j] == ceiling - usage[name][j],
                    "P01 unused balances",
                )
                usage[name][j] += exposure
                require(
                    type(exposure) is int
                    and exposure >= 0
                    and usage[name][j] <= ceiling,
                    "P01 cumulative resources",
                )
            methods[name].append(entry)
    require(chain == meta["record_hash"], "P01 record chain")
    require(
        products == metric["product_counts"]
        and min(products) > 0
        and metric["active_products"] == 50,
        "P01 product tiers",
    )
    require(
        metric["global_limits"] == limits(n)
        and edges == metric["feasible_edges"]
        and variables == metric["positive_variables"],
        "P01 totals",
    )

    for k, entries in methods.items():
        published_method = metric["methods"][k]
        require(
            usage[k] == published_method["used"]
            and sum(usage[k][:3]) == published_method["contacts"],
            "P01 channel counts",
        )
        for key in ("kpi", "objective", "expected_cost"):
            close(
                fsum(item[key] for item in entries), published_method[key], "P01 " + key
            )
    obj = fsum(item["objective"] for item in methods["solve"])
    value = fsum(item["kpi"] for item in methods["solve"])
    cap = limits(n)
    cap[-1] /= 1000
    dual = fsum(terms) + fsum(a * b for a, b in zip(cap, price, strict=True))
    require(dual >= obj - 1e-7 and metric["gap"] >= 0, "P01 invalid bound")
    if len(lines) == 1:
        require(
            config["exact"]
            and methods["solve"][0]["status"] == "OPTIMAL"
            and metric["status"] == "OPTIMAL",
            "P01 single certification",
        )
        bound = obj
    else:
        require(metric["status"] == "FEASIBLE", "P01 unsupported optimality")
        bound = dual
    close(bound, metric["bound"], "P01 bound")
    close((bound - obj) / obj, metric["gap"], "P01 gap", atol=1e-12)
    return dict(
        n=n,
        blocks=len(lines),
        edges=edges,
        positive=variables,
        contacts=sum(usage["solve"][:3]),
        reserved_vnd=usage["solve"][3],
        forecast_k=round(obj, 5),
        score_k=round(value, 5),
        upper_k=round(bound, 5),
        forecast_gap_pct=round((bound - obj) * 100 / obj, 8),
        seconds_recorded=round(meta["wall_s"], 5),
        peak_mib_recorded=meta["resources"]["process_peak_MiB"],
        blocks_replayed_originally=published["replayed"],
    )


def scale():
    result = {}
    prefix = []
    for tag, (n, step) in SPEC.items():
        folder = f"reports/scale/{tag}/P01/"
        prior = read(f"reports/scale/{tag}.json")
        require(
            read(folder + "metrics.json") == prior["metrics"]
            and read(folder + "run_manifest.json") == prior["manifest"],
            "P01 duplicated summary",
        )
        lines = lf(folder + "blocks.jsonl").splitlines(keepends=True)
        values = ledger(lines, lf(folder + "config.json"), prior)
        require(values["n"] == n and len(lines) * step == n, "scale")
        if tag == "million":
            prefix = lines
        if tag == "ten-million":
            require(lines[: len(prefix)] == prefix, "P01 reused million differs")
            require(
                values["edges"] == 178689244
                and values["positive"] == 99453222
                and values["contacts"] == 2795762
                and values["blocks_replayed_originally"] == [0, 499, 999],
                "P01 headline",
            )
        result[tag] = values
    result["shared_blocks"] = len(prefix)
    result["small_split_loss_pct"] = round(
        100 * (1 - result["split"]["forecast_k"] / result["single"]["forecast_k"]), 5
    )
    return result
