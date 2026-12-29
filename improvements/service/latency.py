"""Đo riêng thời gian chọn sau khi đã có bốn lịch. Không dùng thay đổi quyết định."""

import argparse
import csv
from io import StringIO
from pathlib import Path
from statistics import mean
from time import perf_counter_ns, process_time_ns

from quality.appointment_cost import choice
from research.appointment_trial import registry
from research.shift_assignment import market
from . import policy, trial


def measure(record, reverse):
    visible = market.prepare(record["seed"], record["scene"], "small")[0]
    options = record["options"]
    result = {"seed": record["seed"], "first": "aligned" if reverse else "R30"}
    for name in (("aligned", "R30") if reverse else ("R30", "aligned")):
        cpu = process_time_ns()
        start = perf_counter_ns()
        if name == "R30":
            routes = options[choice.decide(visible, options).selected]
            expected = options[record["selected"]]
        else:
            routes = policy.decide(visible, options)
            expected = record["variants"]["aligned"]
        result[name + "_ns"] = perf_counter_ns() - start
        result[name + "_cpu_ns"] = process_time_ns() - cpu
        registry.same(routes, expected, "Khác lịch khi đo")
    return result


def analyze(raw, mean_net):
    rows = list(csv.DictReader(StringIO(raw)))
    main = [s for g, _, s in trial.cases() if g == "main"]
    registry.same([int(r["seed"]) for r in rows], main, "Khác ca đo")
    n = len(rows)
    result = dict(notice=market.NOTICE, count=n)
    for name in ("R30", "aligned"):
        elapsed = sorted(int(r[name + "_ns"]) / 1e6 for r in rows)
        cpu = [int(r[name + "_cpu_ns"]) / 1e6 for r in rows]
        result[name] = dict(mean_ms=round(mean(elapsed), 6), p50_ms=elapsed[(n - 1) // 2],
                            p95_ms=elapsed[(95 * n - 1) // 100], max_ms=elapsed[-1],
                            cpu_mean_ms=round(mean(cpu), 6))
    diff = mean(int(r["aligned_ns"]) - int(r["R30_ns"]) for r in rows) / 1e9
    result["extra_ms"] = round(diff * 1000, 6)
    result["break_even_per_second"] = round(mean_net / diff) if diff > 0 else None
    result["mean_gain"] = mean_net
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("measure", "verify"))
    parser.add_argument("out", nargs="?", type=Path, default=trial.PACK)
    args = parser.parse_args()
    path, summary = args.out / "latency.csv", args.out / "latency.json"
    gain = trial.read(args.out / "summary.json")["groups"]["main"]["methods"]["aligned"]["net"]["mean"]
    if args.action == "measure":
        records = trial.opened(args.out)
        with registry.one_thread():
            for index, row in enumerate(records[:8]):
                measure(row, index % 2)
            rows = [measure(r, index % 2) for index, r in enumerate(records) if r["group"] == "main"]
        stream = StringIO(newline="")
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        trial.write(path, stream.getvalue().encode("utf8"))
        trial.save(summary, analyze(stream.getvalue(), gain))
    result = analyze(path.read_text(encoding="utf8"), gain)
    registry.same(trial.read(summary), result, "Bảng độ trễ sai")
    print(result)


if __name__ == "__main__":
    main()
