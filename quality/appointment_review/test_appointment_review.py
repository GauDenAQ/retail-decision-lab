"""Development panel and tiny mathematical checks only. No trial files or new seeds."""
import json
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from itertools import product
from zipfile import ZipFile

import pytest

from quality.shift_review import DEV, NOTICE
from quality.shift_review.ledger import Shift
from . import N, ORDER, REF, TERMS, digest
from .archive import ROOT
from .replay import _protected, choose, outcome, replay
from .summary import T, contrast, levels, policy, primary


def load(seed):
    assert seed in DEV
    with ZipFile(ROOT / "research/shift_assignment/development/records.zip") as z:
        return json.loads(z.read(f"small-{seed}-absence.json"))


def routes(r):
    return {k: r["decisions"][k]["routes"] for k in ORDER}


def dev_log(r):
    """Compatible simulated solver receipts, not evidence of a past solver call.

    The public v1 records lack raw vectors. Translate the stored reference into
    feasible binary columns. A fallback that tied can be used as a MIP witness.
    """
    b = Shift(r["problem"])
    diag = r["diagnostics"]["nominal"]
    chosen = set()
    for j, line in enumerate(routes(r)[REF]):
        end = b.ready[j]
        for i in line:
            end += b.minutes[i]
            chosen.add((i, j, end <= b.jobs[i]["due"]))
    cols = []
    for i, j in product(b.pending, b.people):
        if j not in b.can[i] or b.minutes[i] > b.room[j]:
            continue
        d = b.jobs[i]["due"]
        if b.ready[j] + b.minutes[i] <= d and b.net(i, j, d) > b.unscheduled[i]:
            cols.append((i, j, True))
        if b.ready[j] + b.room[j] > d and b.net(i, j, d+1) > b.unscheduled[i]:
            cols.append((i, j, False))
    assert len(cols) == diag["edges"] and chosen.issubset(cols)
    success = "Optimization terminated successfully. (HiGHS Status 7: Optimal)"
    lp = dict(status=0, nodes=0, kind="finished", message=success, prices=r["proof"]["prices"][:])
    records = []
    for region, label in enumerate(diag["region_sources"]):
        ix = [k for k, (i, _, _) in enumerate(cols) if b.jobs[i]["region"] == region]
        keep = [k for k in ix if cols[k] in chosen]
        x = [float(k in keep) for k in ix]
        row = dict(region=region, chosen=keep, source=label)
        if ix:
            row.update(kind="finished", message=success, status=0, x=x,
                       nodes=diag["nodes"] if not any(a["nodes"] for a in records) else 0)
        else:
            row.update(kind="empty", message=None, status=None, x=None, nodes=None)
        records.append(row)
    return dict(scipy="1.15.3", lp=lp, regions=records)


def dev_choices(case):
    # Read archived fractions from the exploratory study solely as an external
    # test oracle. The verifier has no dependency on these data.
    result = {}
    for name, (h, fee) in TERMS.items():
        if name == "candidate":
            continue
        p = case["plans"]
        ix = h // 15

        def utility(k, m):
            return Fraction(p[k][m]["score"]) - fee * Fraction(p[k][m]["bad"][ix])

        deltas = {k: [utility(k, m) - utility(REF, m) for m in ("I", "C")] for k in ORDER}
        gain = max(map(min, deltas.values()))
        tied = [k for k in ORDER if min(deltas[k]) == gain]
        pick = case["rules"]["R"]["selected"][ix][0 if fee == 0 else 2]
        assert pick == tied[0]
        result[name] = dict(selected=pick, tied=tied, law="IC"[deltas[pick].index(gain)],
                            gain=str(gain))
    return result


def exploratory():
    data = json.loads((ROOT / "quality/appointment_cost/cases.json").read_bytes())
    assert data["delays"] == [0, 15, 30, 45, 60] and data["fees"] == [0, 6000, 14000]
    return {q["seed"]: q for q in data["cases"] if q["scenario"] == "absence"}


def test_all_public_development_records():
    data = exploratory()
    assert sorted(data) == list(DEV)
    rows, choices = [], []
    for i, seed in enumerate(DEV):
        sample = data[seed]
        claimed = dev_choices(sample)
        r = load(seed)
        choices.append(claimed)
        for row in replay(r, seed, i, claimed, dev_log(r)):
            expected = sample["realized"][row["selected"]]
            ix = row["delay"] // 15
            assert (row["bad"], row["score"], row["cohort"], row["cancelled"], row["delayed"]) == (
                expected["bad"][ix], expected["score"], sample["cohort"], expected["cancelled"],
                expected["delayed"][ix])
            rows.append(row)
    # S, N, U, utility W/T/L, and selection counts (reference, candidate, P07, patch).
    expected = {"R30": (226011, -1, 240011, 8, 19, 3, 18, 10, 2, 0),
                "candidate": (596444, 46, -47556, 12, 1, 17, 0, 30, 0, 0),
                "R0": (559362, 38, 559362, 13, 11, 6, 3, 27, 0, 0),
                "R60": (65341, 8, -46659, 5, 17, 8, 17, 11, 2, 0)}
    for name in TERMS:
        report = policy(name, [x for x in rows if x["policy"] == name], choices)
        u = report["d_utility"]
        assert report["chosen"]["cohort"] == report["reference"]["cohort"] == 1959
        assert (report["d_score"]["sum"], report["d_bad"]["sum"], u["sum"],
                u["wins"], u["ties"], u["losses"], *report["selected"].values()) == expected[name]


def test_count_only_pending_old_appointments_and_strict_boundary():
    def item(start, booked=0, phase="pending"):
        return dict(start=start, booked=booked, appointment=100, phase=phase)

    items = [item(130), item(131), item(160), item(161), item(None), item(None, None),
             item(180, phase="active"), item(190, phase="done"), item(95)]
    assert outcome(items, 30) == (6, 1, 3)
    assert outcome(items, 60) == (6, 1, 1)
    assert outcome([], 30) == (0, 0, 0)


def test_backward_counts_against_exhaustive_draws():
    # One 20-minute active job at t=15. Duration 15 is incompatible.
    # Order 2,3,1 after the lock creates a late start for original appointment 1
    # in some paths. The last job may also be blocked. A common shock persists.
    jobs = [dict(id=i, minutes=v, value=30000, due=80, switch=0, previous=None, skill=0,
                 region=0) for i, v in enumerate([20, 15, 15, 15])]
    p = dict(cut=15, horizon=75, jobs=jobs, staff=[dict(region=0, skills=[0])],
             absent=[], extra=0, change_fee=6000, queue_fee=8000, late_pct=40,
             prior=[[0, 1, 2, 3]], locked=[[0, 0, 0, None]])
    b = Shift(p)
    order = [2, 3, 1]
    assert b.valid([order]) == []
    for common in (True, False):
        totals = Counter()
        m = 0
        for start in (20, 20, 20, 25):
            for draws in product((-5, 0, 0, 0, 5), repeat=1 if common else 3):
                m += 1
                clock = start
                for i, noise in zip(order, draws * 3 if common else draws):
                    if clock + 20 <= 75:
                        for h in (30, 60):
                            totals[h] += clock <= (20, 35, 50)[i-1] + h
                        clock += 15 + noise
        assert _protected(b, 0, order, common) == tuple(Fraction(totals[h], m) for h in (30, 60))
    tied = choose(p, {k: [order] for k in reversed(ORDER)})
    assert all(q == dict(tied=list(ORDER), selected=REF, gain="0", law="I") for q in tied.values())


def test_zero_variance_direction_ties_and_rate_denominators():
    a = primary([0] * N, [0] * N)
    assert not a["utility_ok"] and a["bad_ok"] and not a["promising"]
    assert a["degenerate_utility"] and a["degenerate_bad"]
    assert primary([1] * N, [0] * N)["promising"]
    assert not primary([1] * N, [1] * N)["promising"]
    q = [dict(seed=k, d_bad=v) for k, v in [(19703, -1), (19702, 0), (19701, -1)]]
    s = contrast(q, "d_bad")
    assert (s["wins"], s["ties"], s["losses"], s["min_seed"]) == (2, 1, 0, 19703)
    def row(n, bad):
        return dict(cohort=n, score=0, utility=0, cancelled=bad, bad=bad, delayed=0)
    assert levels([row(0, 0)], "")["pooled_bad_rate"] is None
    rates = levels([row(0, 0), row(1, 1), row(9, 0)], "")
    assert rates["pooled_bad_rate"] == .1 and rates["mean_bad_rate"] == .5
    with pytest.raises(ValueError):
        primary([1] * (N-1), [0] * N)


def test_t_exact_contacts_not_rounded():
    # Pure arithmetic stress, not observations. One outlier gives SE=b exactly.
    a, b = T.numerator, T.denominator
    contact = [a-b] * (N-1) + [a+(N-1)*b]
    at = primary(contact, [-x for x in contact])
    assert not at["utility_ok"] and at["bad_ok"]
    up = [x + 1 for x in contact]
    assert primary(up, [-x for x in up])["promising"]
    down = primary([x - 1 for x in contact], [1-x for x in contact])
    assert not down["utility_ok"] and not down["bad_ok"]


@pytest.mark.parametrize("defect", ["previous", "clock", "assignment", "absence", "items", "nominal",
                                    "gap", "upper", "move", "frozen", "schedule", "tied",
                                    "law", "gain", "stray", "timeout", "policy"])
def test_mutations_even_after_record_rehash(defect):
    r = load(19727)
    receipt = dev_log(r)
    p, a, m = r["problem"], r["decisions"]["candidate"], r["methods"]["candidate"]
    picks = dev_choices(exploratory()[19727])
    if defect == "previous":
        p["prior"][3].reverse()
    elif defect == "clock":
        p["cut"] = 126
    elif defect == "assignment":
        a["routes"][11].append(26)
    elif defect == "absence":
        a["routes"][3].append(a["routes"][11].pop())
    elif defect == "items":
        m["items"][26]["net"] += 1
        m["score"] += 1
    elif defect == "nominal":
        a["nominal"] += 1
        a["gap"] -= 1
    elif defect == "gap":
        a["status"] = "BOUND_MET"
    elif defect == "upper":
        r["proof"]["staff"][11] += 1
    elif defect == "move":
        r["diagnostics"]["search"]["checked"] += 1
    elif defect == "frozen":
        p["locked"][0][2] = False
    elif defect == "schedule":
        m["items"][26]["reason"] = "deferred"
    elif defect == "tied":
        picks["R0"]["tied"].append("baseline")
    elif defect == "law":
        pick = picks["R60"]
        pick["law"] = "C" if pick["law"] == "I" else "I"
    elif defect == "gain":
        picks["R30"]["gain"] = "0/1"
    elif defect == "stray":
        r["extra"] = NOTICE
    elif defect == "timeout":
        r["diagnostics"]["seconds"] = 1.0
    elif defect == "policy":
        r["decisions"]["reference"] = deepcopy(a)
        r["methods"]["reference"] = deepcopy(m)
    r.update(input_hash=digest(p), decisions_hash=digest(r["decisions"]))
    with pytest.raises(ValueError):
        replay(r, 19727, 0, picks, receipt)


def test_fractional_legacy_cannot_claim_optimal():
    r = load(19716)
    assert r["diagnostics"]["p07"] == "FEASIBLE"
    r["diagnostics"]["p07"] = "OPTIMAL"
    with pytest.raises(ValueError, match="P07 OPTIMAL"):
        replay(r, 19716, 0, dev_choices(exploratory()[19716]), dev_log(r))


def test_degenerate_rates_empty_cohort_no_selection_bias():
    # Pure arithmetic across n shifts. Harm rises in a single shift, all others tie.
    harms = [0] * N
    harms[0] = 1
    summary = primary([1] * N, harms)
    assert summary["utility_ok"] and not summary["bad_ok"] and not summary["promising"]
    assert summary["upper_bad"] == (1 + float(T)) / N
    values = [0] * N
    values[0] = 1
    assert not primary(values, [0] * N)["promising"]
