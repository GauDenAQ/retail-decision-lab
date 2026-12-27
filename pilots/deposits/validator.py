"""Independent checks. No imports from planning, scoring or solver modules."""

import calendar
from datetime import timedelta
import math

import numpy as np
from scipy.special import ndtr, ndtri

from retail_lab.world import AS_OF, make_world

from . import population as p
from .proof import certify


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def equal(record, expected, location):
    if type(expected) is dict:
        require(
            type(record) is dict and record.keys() == expected.keys(),
            f"Fields differ at {location}",
        )
        for key, v in expected.items():
            equal(record[key], v, f"{location}/{key}")
    elif type(expected) is float:
        require(
            type(record) in (float, int)
            and math.isclose(record, expected, abs_tol=2e-6, rel_tol=2e-12),
            f"Number differs at {location}",
        )
    else:
        require(
            type(record) is type(expected) and record == expected,
            f"Mismatch at {location}",
        )


def _rebuild(seed):
    w, f = make_world(p.N, seed)
    idx = np.flatnonzero(w["consent"] & (w["recent"] <= 1) & (w["deposit"] != 0))
    day = 1 + idx % 30
    a = w["activity"][idx]
    d = w["digital"][idx]
    g = 4 * w["segment"][idx] + (a > 0.5) * 2 + (day >= 16)

    def span(start, m):
        yr, month = divmod(12 * start.year + start.month - 1 + m, 12)
        day = min(start.day, calendar.monthrange(yr, month + 1)[1])
        return (start.replace(year=yr, month=month + 1, day=day) - start).days

    lengths = np.array(
        [
            [span(AS_OF.date() + timedelta(days=i), m) for m in p.TERMS]
            for i in range(1, 31)
        ]
    )
    q = p.Known(
        g,
        np.rint(w["deposit"][idx] * 100).astype(np.int64),
        np.rint(w["balance"][idx] * 100).astype(np.int64),
        np.where(a > 0.82, 1.0, 0.26 + 0.4 * a + 0.13 * d),
        0.01 + 0.021 * d,
        lengths[day - 1],
    )
    prob0 = q.p0 * f["demand"][idx]
    prob0[q.p0 == 1] = 1
    z = f["rng"].standard_normal((p.DRAWS // 2, len(idx) + 1))
    held = p.Hidden(
        np.minimum(prob0, 1.0), q.elasticity * f["sensitivity"][idx], z[:, 0], z[:, 1:]
    )
    return idx, q, held


def _limits(q):
    total = sum(map(int, q.cents))
    return np.array(
        [p.BUDGET * 365 * total] + [pct * total for pct in p.CAPS], dtype=np.int64
    )


def _quota(q):
    return (
        int(q.cents.sum()) * np.multiply(p.QUOTA, p.STANDARD_DAYS) / (365 * 10000 * 100)
    )


class Witness:
    """A second construction using customer slices and direct (min, max) settlement."""

    def __init__(self, q, robust):
        if robust:
            self.rates = (1 - p.ROBUST) * np.average(
                p.CURVES, axis=0, weights=p.MASS
            ) + p.ROBUST * np.array(p.CURVES)
            z, w = np.polynomial.hermite_e.hermegauss(5)
            z = z[:, None]
            self.w = w / math.sqrt(2 * math.pi)

            def cond(a):
                return ndtr((ndtri(a) - math.sqrt(p.RHO) * z) / math.sqrt(1 - p.RHO))
        else:
            self.rates = np.array([p.CURVES[0]])
            self.w = np.ones(1)

            def cond(a):
                return a.reshape((1, -1))

        self.caps = _limits(q)
        self.idle_bp = p.IDLE_BP
        self.need = _quota(q)
        self.use = {}
        self.flows = {}
        self.fees = {}
        for g in map(int, np.unique(q.group)):
            mask = q.group == g
            principal = q.cents[mask]
            balance = q.balance[mask]
            transfer = np.minimum(principal * p.TRANSFER, balance)
            before = cond(q.p0[mask])
            calls = int(mask.sum()) * p.CALL_CENTS
            for t, months in enumerate(p.TERMS):
                duration = q.days[mask, t]
                for extra in p.BP:
                    key = g, months, extra
                    after = cond(
                        1
                        - (1 - q.p0[mask])
                        * np.exp(-q.elasticity[mask] * p.FIT[t] * extra)
                    )
                    induced = after - before
                    amount = (principal - transfer) * duration / (365 * 10000 * 100)
                    flow = np.zeros((len(self.w), 3))
                    flow[:, t] = induced @ amount
                    self.flows[key] = flow
                    fees = (
                        after * extra * principal + induced * p.CHEAP_BP * transfer
                    ) * duration
                    self.fees[key] = float(
                        self.w @ fees.sum(axis=1) / (365 * 10000 * 100) + calls / 100
                    )
                    use = np.zeros(4, np.int64)
                    use[0] = int(principal @ duration) * extra + calls * 365 * 10000
                    use[t + 1] = 100 * int(principal.sum())
                    self.use[key] = use

    def fits(self, keys):
        return len(set(key[0] for key in keys)) == len(keys) and bool(
            np.all(sum(self.use[k] for k in keys) <= self.caps)
        )

    def value(self, keys):
        if not keys:
            return 0.0
        funding = sum(self.flows[k] for k in keys)
        covered = self.w @ np.minimum(self.need, funding)
        unused = self.w @ np.maximum(funding - self.need, 0.0)
        return float(
            min(self.rates @ covered)
            - p.IDLE_BP * unused.sum()
            - sum(self.fees[k] for k in keys)
        )

    def greedy(self, policy):
        result = []

        def add(keys, ratio):
            best = None
            start = self.value(result)
            best_rank = (0.0, 0.0)
            for k in sorted(keys):
                if self.fits(result + [k]):
                    profit = self.value(result + [k]) - start
                    rank = (profit / int(self.use[k][0]) if ratio else profit, profit)
                    if rank > best_rank:
                        best_rank = rank
                        best = k
            if best is not None:
                result.append(best)
            return best

        if policy == "uniform":
            for k in self.use:
                if k[1:] == (6, 10) and self.fits(result + [k]):
                    result.append(k)
        if policy == "balance":
            totals = {k[0]: int(self.use[k][1:].sum()) for k in self.use}
            for g in sorted(totals, key=lambda g: (-totals[g], g)):
                add([k for k in self.use if k[0] == g], False)
        if policy == "marginal":
            while add(self.use, True) is not None:
                pass
        return sorted(result)

    def verify_bound(self, cert, score):
        require(
            type(cert) is dict
            and set(cert) == {"mixture", "quota_prices", "resource_prices", "upper"},
            "Certificate format",
        )

        def vector(name, n):
            v = cert[name]
            require(
                type(v) is list
                and len(v) == n
                and all(
                    type(x) in (int, float) and math.isfinite(x) and 0 <= x <= 1e9
                    for x in v
                ),
                name,
            )
            return np.array(v, dtype=float)

        mix = vector("mixture", len(self.rates))
        require(abs(mix.sum() - 1) < 1e-12, "Invalid curve mixture")
        shadow = vector("resource_prices", 4)
        quota = vector("quota_prices", len(self.w) * 3).reshape((-1, 3))
        rates = (mix / mix.sum()) @ self.rates
        ceiling = self.w[:, None] * (rates + p.IDLE_BP)
        require(np.max(quota - ceiling) < 1e-8, "Invalid excess price")
        quota = np.minimum(ceiling, quota)
        constant = shadow.sum() + (quota @ self.need).sum()
        by_group = np.zeros(12)
        marks = {}
        for k, flow in self.flows.items():
            mark = (self.w @ flow) @ rates - self.fees[k] - (quota * flow).sum()
            mark -= shadow @ (self.use[k] / np.maximum(1, self.caps))
            marks[k] = mark
            by_group[k[0]] = max(by_group[k[0]], mark)
        upper = float(constant + by_group.sum())
        # Bound floating-point cancellation by rejecting gratuitously loose dual prices.
        # On this pilot even ignoring all caps and excess penalties bounds the objective.
        require(upper <= 1e7, "Dual certificate exceeds numerical range")
        equal(cert["upper"], upper, "certificate/upper")
        require(upper + 1e-5 >= score, "Objective exceeds certificate")
        return certify(self, marks, upper, shadow, score)


def _check_decisions(q, decisions):
    require(type(decisions) is dict and set(decisions) == set(p.POLICIES), "Policy set")
    single = Witness(q, False)
    multiple = Witness(q, True)
    all_rows = {}
    for m, d in decisions.items():
        require(
            type(d) is dict and set(d) == {"rows", "objective", "certificate"},
            "Decision fields",
        )
        program = multiple if m == "candidate" else single
        rows = d["rows"]
        require(type(rows) is list and len(rows) <= 12, "Decision length")
        keys = []
        for row in rows:
            require(
                type(row) is dict
                and set(row) == {"group", "months", "bp"}
                and all(type(x) is int for x in row.values()),
                "Invalid choice",
            )
            key = row["group"], row["months"], row["bp"]
            require(key in program.use, "Missing offer")
            keys.append(key)
        require(
            keys == sorted(keys) and program.fits(keys),
            "Duplicate or infeasible choice",
        )
        score = program.value(keys)
        equal(d["objective"], score, f"{m}/objective")
        if m in ("reference", "candidate"):
            program.verify_bound(d["certificate"], score)
        else:
            require(
                d["certificate"] is None and keys == single.greedy(m),
                "Incorrect simple policy",
            )
        all_rows[m] = keys
    # A challenger need only be better on its own training objective.
    for m, program in [("reference", single), ("candidate", multiple)]:
        require(
            program.value(all_rows[m]) + 1e-5
            >= max(program.value(v) for v in all_rows.values()),
            "Dominated plan",
        )
    return all_rows


def _ledger(q, held, scenario, keys, objective):
    rates, rho = p.SCENARIOS[scenario]
    # Test the latent value against a normal quantile, not the scoring CDF.
    draw = math.sqrt(1 - rho) * held.individual + math.sqrt(rho) * held.common[:, None]
    shocks = np.r_[draw, -draw]
    months = np.full(len(q.group), -1, np.int64)
    bps = np.zeros(len(months), np.int64)
    for g, m, b in keys:
        months[q.group == g] = p.TERMS.index(m)
        bps[q.group == g] = b
    ids = np.flatnonzero(bps)
    t = months[ids]
    offer = bps[ids]
    counter = held.base[ids]
    offered = 1 - (1 - counter) * np.exp(-held.slope[ids] * np.take(p.FIT, t) * offer)
    original = shocks[:, ids] < ndtri(counter)
    active = shocks[:, ids] < ndtri(offered)
    changes = active.astype(np.int8) - original
    require(np.min(changes, initial=0) >= 0, "Non-monotone indicators")
    principal = q.cents[ids] / 100.0
    days = q.days[ids, t]
    moved = np.minimum(q.balance[ids] / 100.0, principal * p.TRANSFER)
    net = principal - moved
    scale = days / (365 * 10000)
    rate_fee = principal * scale * offer
    cost = active @ rate_fee
    old = original @ rate_fee
    transferred = changes @ moved
    internal = changes @ (moved * scale * p.CHEAP_BP)
    products = changes @ principal
    net_days = np.column_stack([changes @ (net * days * (t == a)) for a in range(3)])
    y = net_days / (365 * 10000)
    surplus = np.maximum(0, y - _quota(q))
    value = (np.minimum(y, _quota(q)) * rates).sum(axis=1)
    penalty = surplus.sum(axis=1) * p.IDLE_BP
    call = len(ids) * p.CALL_CENTS / 100
    total = cost + internal + call + penalty
    net_score = value - total

    def avg(a):
        return float(a.sum() / p.DRAWS)

    return dict(
        score=avg(net_score),
        violations=0,
        value_k=avg(value),
        cost_k=avg(total),
        interest_k=avg(cost),
        organic_interest_k=avg(old),
        contact_k=call,
        internal_cost_k=avg(internal),
        surplus_cost_k=avg(penalty),
        reserved_k=float(rate_fee.sum() + call),
        product_k=avg(products),
        internal_k=avg(transferred),
        bank_k=avg(products - transferred),
        negative_paths=int((net_score < 0).sum()),
        surplus_paths=int((surplus.sum(axis=1) > 0).sum()),
        p10_k=float(np.percentile(net_score, 10)),
        contacts=len(ids),
        groups=len(keys),
        nominal_or_robust_k=float(objective),
        bank_3m_days_k=avg(net_days[:, 0]),
        bank_6m_days_k=avg(net_days[:, 1]),
        bank_12m_days_k=avg(net_days[:, 2]),
    )


def audit(record: dict) -> list[str]:
    """Fail closed for malformed JSON or a mismatch. No optimizer call."""
    try:
        require(type(record) is dict, "Expected dict")
        require(
            set(record)
            == {
                "seed",
                "scenario",
                "n",
                "eligible",
                "paths",
                "unit",
                "explanation",
                "input_hash",
                "outcome_hash",
                "decisions_hash",
                "decisions",
                "methods",
            },
            "Record fields",
        )
        seed = record["seed"]
        scenario = record["scenario"]
        p.validate(seed, scenario)
        idx, q, held = _rebuild(seed)
        expected = dict(
            n=p.N,
            eligible=len(idx),
            paths=p.DRAWS,
            unit=p.UNIT,
            explanation=p.EXPLANATION,
            input_hash=p.inputs_hash(idx, q),
            outcome_hash=p.outcomes_hash(scenario, held),
            decisions_hash=p.digest(record["decisions"]),
        )
        for k, v in expected.items():
            equal(record[k], v, k)
        keys = _check_decisions(q, record["decisions"])
        require(
            type(record["methods"]) is dict
            and set(record["methods"]) == set(p.POLICIES),
            "Metrics",
        )
        for m, rows in keys.items():
            score = _ledger(
                q, held, scenario, rows, record["decisions"][m]["objective"]
            )
            equal(record["methods"][m], score, m)
        return []
    except (
        ValueError,
        TypeError,
        KeyError,
        OverflowError,
        IndexError,
        ArithmeticError,
        RecursionError,
    ) as exc:
        return [str(exc) or type(exc).__name__]
