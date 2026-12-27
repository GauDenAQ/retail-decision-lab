"""Exhaustive forecast certificate for the original three-group P12 specification.

No import of the V1 planner, auditors, simulator, or the sequential study.
"""

from itertools import product
from math import erfc, fsum, isfinite, sqrt
from statistics import NormalDist

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
EPS = 1e-7  # absolute, in thousands of VND
PROFILES = dict(tiny=3, smoke=80, small=1000, standard=10000, stress=100000)
DEFAULT = dict(budget_k=950, alpha=.05, max_days=28, effect_scale=1.,
               uncertainty=.12, replications=5000)
LIMITS = dict(budget_k=(0,5000), alpha=(.001,.2), max_days=(0,60),
              effect_scale=(-1,2), uncertainty=(0,.6), replications=(100,40000))


def require(ok, why):
    if not ok:
        raise ValueError(why)


def number(x):
    return type(x) in (float, int) and isfinite(x)


def expected_data(counts, scale=1.):
    require(type(counts) is list and len(counts) == 3 and
            all(type(n) is int and n >= 0 for n in counts), "counts")
    n = sum(counts)
    require(n <= 10_000_000, "population limit")
    rates = []
    for count in counts:
        # Integer ties-to-even, independent of NumPy rounding.
        q, r = divmod(240*(count+10), n+30)
        if 2*r > n+30 or (2*r == n+30 and q % 2):
            q += 1
        rates.append(max(8, q) if n else 0)
    return dict(counts=counts, traffic=rates, capacity=[a//7 for a in rates],
                effect=[scale*x for x in (.65, 1.7, 1.9)], sd=[4.,7.,10.],
                unit_cost=[1,2,3], day_cost=[4,6,8])


def validate(data, cfg):
    require(type(cfg) is dict and set(cfg) <= {*DEFAULT, "n", "profile"}, "settings")
    p = {**DEFAULT, **cfg}
    for field, (low, high) in LIMITS.items():
        x = p[field]
        require(number(x) and low <= x <= high, field)
        if type(DEFAULT[field]) is int:
            require(x == int(x), "integer "+field)
            p[field] = int(x)
    require(type(data) is dict, "input")
    expected = expected_data(data["counts"], p["effect_scale"])
    require(set(data) == set(expected), "input fields")
    for k, want in expected.items():
        require(type(data[k]) is list and data[k] == want and all(
            number(v) if k in ("effect","sd") else type(v) is int for v in data[k]), k)
    if "n" in cfg:
        require(type(cfg["n"]) is int and cfg["n"] == sum(data["counts"]), "population")
    if "profile" in cfg:
        require(type(cfg["profile"]) is str and
                PROFILES.get(cfg["profile"]) == sum(data["counts"]), "profile")
    return p


def menu(data, p, g):
    """Key is (total pairs, looks, total recruiting days). Skip has zero liability."""
    cap = data["capacity"][g]
    options = {(0,0,0): (0,0.)}
    if cap < 1:
        return options
    delta = data["effect"][g]
    for looks in (1, 2):
        critical = -NormalDist().inv_cdf(p["alpha"] / (3*looks))
        for total in range(20*looks, 241, 20*looks):
            n = total//looks
            days = (n+cap-1)//cap
            fee = n*data["unit_cost"][g] + days*data["day_cost"][g]
            if days*looks > p["max_days"] or fee*looks > p["budget_k"]:
                break
            m = delta*sqrt(n/2)/data["sd"][g]
            win = erfc((critical-m)/sqrt(2))/2
            fail = erfc((critical+m)/sqrt(2))/2
            # Expected counts of enrollments and deployed person-days.
            onward = max(0.,1.-win-fail) if looks == 2 else 0.
            exposure = n*(1+onward)
            deployed = data["traffic"][g]*win*((90-days)+onward*(90-2*days))
            value = (exposure+deployed)*delta - (1+onward)*fee
            options[total,looks,days*looks] = fee*looks, value
    return options


def enumerate_portfolio(groups, budget):
    """No dominance pruning or dynamic-programming recursion. Also return a witness."""
    count, best = 0, None
    for triple in product(*groups):
        bills = [book[key] for book,key in zip(groups,triple)]
        cost = sum(c for c,_ in bills)
        if cost > budget:
            continue
        count += 1
        candidate = (-fsum(v for _,v in bills), cost, triple)
        if best is None or candidate < best:
            best = candidate
    require(best is not None, "missing empty plan")
    return count, -best[0], best[1], best[2]


def inspect(data: dict, decision: dict, cfg: dict) -> dict:
    """Return the independent upper bound and a maximizing witness, or raise."""
    p = validate(data, cfg)
    required = {"rows","objective","committed","status","bound","gap"}
    require(type(decision) is dict and set(decision) in (required, required | {"expanded"}),
            "decision fields")
    if "expanded" in decision:
        x = decision["expanded"]
        require(type(x) is int and x >= 0, "expanded")
    rows = decision["rows"]
    require(type(rows) is list and len(rows) == 3, "rows")
    groups = [menu(data,p,g) for g in range(3)]
    values, cost = [], 0
    for g, row in enumerate(rows):
        require(type(row) is dict and set(row) == {"segment","pairs","days","looks"}
                and all(type(v) is int for v in row.values()) and row["segment"] == g,
                "row schema or order")
        key = row["pairs"],row["looks"],row["days"]
        require(key in groups[g], "forbidden schedule")
        c, v = groups[g][key]
        cost += c
        values.append(v)
    forecast = fsum(values)
    require(type(decision["committed"]) is int and
            decision["committed"] == cost <= p["budget_k"], "commitment")
    claimed = decision["objective"]
    require(number(claimed) and abs(claimed-forecast) <= EPS, "forecast")
    count, upper, price, witness = enumerate_portfolio(groups, p["budget_k"])
    status, bound, gap = (decision[k] for k in ("status","bound","gap"))
    if status == "FEASIBLE":
        require(bound is None and gap is None, "feasible metadata")
    else:
        require(status == "OPTIMAL", "status")
        require(number(bound) and number(gap) and bound == claimed and gap == 0,
                "optimal metadata")
        require(abs(upper-forecast) <= EPS and abs(upper-bound) <= EPS,
                f"false OPTIMAL: attainable {upper:.9f}, selected {forecast:.9f}")
    return dict(disclaimer=NOTICE, forecast_k=forecast, committed_k=cost, feasible=count,
                upper_k=upper, shortfall_k=max(0.,upper-forecast), witness_cost_k=price,
                witness=[dict(segment=g,pairs=n,looks=l,days=d)
                         for g,(n,l,d) in enumerate(witness)])


def check(data: dict, decision: dict, cfg: dict) -> list[str]:
    try:
        inspect(data,decision,cfg)
        return []
    except (KeyError, ValueError, IndexError, TypeError, ArithmeticError, RecursionError) as exc:
        return [str(exc)[:160] or "invalid P12 record"]

