"""Post-hoc comparisons on a fixed matrix. No optimization or random sampling."""
from collections import Counter
from fractions import Fraction
from itertools import combinations
from math import comb, fsum, isfinite


TIE = 1e-8


def require(ok, label):
    if not ok:
        raise ValueError(label)


def side(value):
    value = float(value)
    return "higher" if value > TIE else "lower" if value < -TIE else "tied"


def counts(values):
    counter = Counter(side(v) for v in values)
    return {name: counter[name] for name in ("higher", "tied", "lower")}


def average(values):
    seq = tuple(values)
    return sum(seq, Fraction(0)) / len(seq)


def choose(control_rows):
    """Use control scores in the training rows only. Input order resolves exact ties."""
    keys = list(control_rows[0])
    require(keys and "solve" not in keys and all(list(r) == keys for r in control_rows),
            "Dữ liệu chọn phải chỉ chứa cùng các đối chứng theo đúng thứ tự")
    means = {key: average(r[key] for r in control_rows) for key in keys}
    winners = [key for key in keys if means[key] == max(means.values())]
    # Stop if the archive's fsum/n would change even the set of ties.
    published = {key: fsum(r[key] for r in control_rows) / len(control_rows) for key in keys}
    require(winners == [key for key in keys if published[key] == max(published.values())],
            "Làm tròn làm đổi tập đồng hạng")
    return winners, means


def matrix(rows, *, extended):
    """Preserve original seed order. Convert each stored number to its exact ratio."""
    keys = list(rows[0]["scores"])
    require("solve" in keys and "baseline" in keys, "Thiếu phương án")
    controls = [k for k in keys if k != "solve"]
    if not extended:
        controls.sort()
    seeds, trials, solve = [], [], []
    for row in rows:
        scores = row["scores"]
        seed = row["seed"]
        require(type(seed) is int and seed not in seeds, "Hạt sai hoặc trùng")
        require(list(scores) == keys and all(type(x) in (int, float) and isfinite(x)
                                             for x in scores.values()), "Phương án hoặc điểm sai")
        seeds.append(seed)
        trials.append({k: Fraction(scores[k]) for k in controls})
        solve.append(Fraction(scores["solve"]))
    return seeds, trials, solve


def evaluate_split(trials, solve, train, test, fixed, full):
    """Select first, evaluate second. The full-sample comparator is for diagnostics only."""
    winners, means = choose([trials[i] for i in train])
    selected = winners[0]

    def delta(key):
        return average(solve[i] - trials[i][key] for i in test)

    held = {key: delta(key) for key in winners}
    gap = held[selected] - delta(fixed)
    # On EACH split the fixed control wins on the whole sample and the selected
    # control wins on training. Verify the resulting identity exactly.
    cost_all = len(trials) * (full[fixed] - full[selected]) / len(test)
    lead_train = len(train) * (means[selected] - means[fixed]) / len(test)
    require(gap == cost_all + lead_train and min(cost_all, lead_train) >= 0,
            "Không khớp đẳng thức tách chọn đối chứng")
    return dict(selected=selected, tied=winners, selected_train=means[selected],
                fixed_train=means[fixed], delta=held[selected], fixed_delta=delta(fixed),
                min_tie_delta=min(held.values()), max_tie_delta=max(held.values()),
                cost_all=cost_all, lead_train=lead_train)


def partition(seeds, trials, solve, k, fixed, full):
    """Enumerate directed splits once per fixed training size k."""
    n = len(seeds)
    require(0 < k < n, "Cỡ tập chọn sai")
    folds, held_counts = [], Counter()
    for test in combinations(range(n), n - k):
        train = tuple(i for i in range(n) if i not in test)
        item = evaluate_split(trials, solve, train, test, fixed, full)
        folds.append(dict(train=[seeds[i] for i in train], test=[seeds[i] for i in test], **item))
        held_counts.update(test)
    require(len(folds) == comb(n, k) and all(held_counts[i] == comb(n - 1, k) for i in range(n)),
            "Chia thiếu hoặc mỗi hạt không xuất hiện đều")
    return folds


def summarize(folds, fixed, fixed_delta, controls):
    """Within one problem and one split size, equally weight all test-set means."""
    def avg(key):
        return average(f[key] for f in folds)

    chosen = Counter(f["selected"] for f in folds)
    d = [f["delta"] for f in folds]
    mean = avg("delta")
    require(avg("fixed_delta") == fixed_delta, "Đối chứng cố định sai trọng số")
    require(mean - fixed_delta == avg("cost_all") + avg("lead_train"), "Sai chênh trung bình")
    return dict(train_size=len(folds[0]["train"]), test_size=len(folds[0]["test"]),
                splits=len(folds), selected={c: chosen[c] for c in controls},
                switches=len(folds) - chosen[fixed],
                training_ties=sum(len(f["tied"]) > 1 for f in folds),
                delta=float(mean), difference=float(mean - fixed_delta), side=side(mean),
                min_delta=float(min(d)), max_delta=float(max(d)), split_counts=counts(d),
                min_mean_over_ties=float(avg("min_tie_delta")),
                max_mean_over_ties=float(avg("max_tie_delta")))


def project(rows, *, extended=False):
    require(len(rows) in (5, 10), "Cần 5 hoặc 10 lượt")
    seeds, trials, solve = matrix(rows, extended=extended)
    best, full = choose(trials)
    fixed = best[0]
    delta = average(x - row[fixed] for x, row in zip(solve, trials))
    n = len(rows)
    parts = {"loo": n - 1, "half": n // 2}
    if n % 2:
        parts["half_plus"] = n // 2 + 1
    splits = {}
    result = dict(seeds=seeds, priority=list(full), fixed=fixed, full_ties=best,
                  fixed_delta=float(delta), fixed_side=side(delta))
    for name, k in parts.items():
        folds = partition(seeds, trials, solve, k, fixed, full)
        result[name] = summarize(folds, fixed, delta, full)
        splits[name] = [{key: float(x) if isinstance(x, Fraction) else x for key, x in f.items()}
                        for f in folds]
    return result, splits
