"""Integer path probabilities, independent proxy schedule and conditional valuation."""

from functools import lru_cache
from itertools import product
from math import prod

from .cash import CASES, FIXED, METHODS, N, OFF, account, check, np, tickets

PRIOR = (5, 3, 2)
P = ((85, 9, 6), (15, 79, 6), (15, 9, 76))
E = ((35, 3, 2), (5, 33, 2), (5, 3, 32))
DEN = 640_000_000_000
STATES = tuple(product(range(3), repeat=4))
NODES = tuple("".join(p) for t in range(4) for p in product("012", repeat=t))
LEAVES = NODES[-27:]
SETTINGS = CASES + ("accurate", "uninformative")


def follow(u, case):
    def select(x, masses):
        point = x*sum(masses)
        return 0 if point < masses[0] else 1 if point < sum(masses[:2]) else 2
    z = [select(u[0], PRIOR)]
    for x in u[1:4]:
        z.append(dict(base=select(x, P[z[-1]]), iid=select(x, PRIOR),
                      reversal=int(z[-1] == 0), shift=2)[case])
    return z, [select(x, E[i]) for x, i in zip(u[4:], z, strict=True)]


@lru_cache(None)
def mass(case):
    # 81 x 27. All decisions are made before signal 4.
    check(case in SETTINGS or case == "reversal_exact", "scenario")
    redraw = tuple(tuple(10*x for x in PRIOR) for _ in PRIOR)
    transition = dict(shift=((0, 0, 100),)*3, iid=redraw,
                      reversal=((0, 100, 0), (100, 0, 0), (100, 0, 0))).get(
                          "reversal" if case == "reversal_exact" else case, P)
    channel = dict(accurate=((40, 0, 0), (0, 40, 0), (0, 0, 40)),
                   uninformative=((20, 12, 8),)*3).get(
                       "accurate" if case == "reversal_exact" else case, E)
    result = np.empty((81, 27), dtype="int64")
    for j, path in enumerate(STATES):
        state_mass = PRIOR[path[0]] * prod(transition[a][b] for a, b in zip(path, path[1:]))
        result[j] = [state_mass * prod(channel[z][int(s)] for z, s in zip(path, seq))
                     for seq in LEAVES]
    check(int(result.sum()) == DEN, "probability")
    result.flags.writeable = False
    return result


@lru_cache(None)
def marginal(h, observe):
    """Unconditional joint masses for the observed prefix and the relevant states."""
    t = len(h)
    idx = [i for i, seq in enumerate(LEAVES) if not observe or seq.startswith(h)]
    weights = mass("base")[:, idx].sum(axis=1)
    joint = np.zeros((3, 3) if t % 2 else 3, dtype=object)
    for path, w in zip(STATES, weights):
        joint[path[t-1:t+1] if t % 2 else path[t]] += int(w)
    return joint


@lru_cache(None)
def proxies(exact=False):
    # Use the declared binary64 digit expansion order before truncating to basis points.
    rows = []
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41):
        def inverse(k):
            unit, value = 1., 0.
            num, den = 0, 1
            while k:
                k, digit = divmod(k, p)
                unit /= p
                value += digit*unit
                num, den = num*p+digit, den*p
            return num*10000//den if exact else int(value*10000)
        rows.append([inverse(k) for k in range(1, 4*N+1)])
    points = np.array(rows, dtype="int64")
    taste = 700 + points[1, :2*N]*6//100
    return [(800 + block[0]//25, taste, block[2], block[3:])
            for block in np.hsplit(points, 2)]


def proxy_table(cards, rules, exact=False):
    # Twice the reward, preserving half-VNDs. Replace only the specific cards which
    # brought forward a bill. Sum the corrections by sparse row selection.
    profiles = tuple(np.concatenate([x, x]) for x in cards)
    first, second = proxies(exact)
    m = len(rules)
    odd = np.empty((3, m), dtype="int64")
    even = np.empty((3, m, 3, m), dtype="int64")
    delta = np.empty((3, m, 2*N), dtype="int64")
    for z in range(3):
        pack = tickets(profiles, second, z)
        for b, rule in enumerate(rules):
            free, _ = account(pack, rule)
            minus, _ = account(pack, rule, True)
            even[:, :, z, b] = free.sum()
            delta[z, b] = minus-free
    for z in range(3):
        pack = tickets(profiles, first, z)
        for a, rule in enumerate(rules):
            gain, moved = account(pack, rule, allow=True)
            odd[z, a] = gain.sum()
            even[z, a] += delta[:, :, moved].sum(axis=2)
    return odd.astype(object), even.astype(object)


def returns_at(h, table, observe):
    joint = marginal(h, observe)
    odd, even = table
    if len(h) % 2:
        return sum(joint[i, j]*even[i, :, j, :] for i, j in product(range(3), repeat=2))
    return joint @ odd


def optimal(rules, table, kind, reserve=140000):
    """Bottom-up maximisation of UNnormalised total path mass with exact integer values."""
    observe = kind != "static"
    check(all(c % 5000 == 0 for _, _, c in rules) and reserve % 5000 == 0, "grid")
    costs = [c//5000 for _, _, c in rules]
    b = reserve//5000
    ids = [a for a, rule in enumerate(rules) if kind != "flat_dp" or not rule[0]]
    # Only evaluate states with admissible next actions. If tied, retain first.
    values, chosen = {}, {}
    for h in reversed(NODES):
        if not observe and h != "0"*len(h):
            continue
        now = returns_at(h, table, observe)
        if len(h) < 3:
            later = sum(values[h+s] for s in ("012" if observe else "0"))
        best = np.full((len(rules), b+1) if len(h)%2 else (b+1,), -10**30, dtype=object)
        idx = np.zeros(best.shape, dtype=int)
        for a in ids:
            c = costs[a]
            if c > b:
                continue
            if len(h)%2:
                score = now[:, a, None]
                if len(h) == 3:
                    score = np.broadcast_to(score, (len(rules), b+1-c))
                else:
                    score = score + later[:b+1-c]
            else:
                score = now[a] + later[a, :b+1-c]
            better = score > best[..., c:]
            best[..., c:][better] = score[better]
            idx[..., c:][better] = a
        values[h], chosen[h] = best, idx
    solution = {}
    for h in NODES:
        remaining = b - sum(costs[solution[h[:i]]] for i in range(len(h)))
        row = chosen[h if observe else "0"*len(h)]
        solution[h] = int(row[solution[h[:-1]], remaining] if len(h)%2 else row[remaining])
    return solution, values[""][b]


def replan(cards, rules, anchors, exact=False):
    table = proxy_table(cards, rules, exact)
    fixed = dict(none=OFF, threshold=FIXED, **anchors)
    trees = {k: dict.fromkeys(NODES, rules.index(v)) for k, v in fixed.items()}
    trees["simple"] = {h: rules.index(anchors["reference"]) if not h or h[-1]=="0" else 0
                       for h in NODES}
    opt = {}
    for k in ("candidate", "static", "flat_dp"):
        trees[k], opt[k] = optimal(rules, table, k)
    forecast = dict.fromkeys(METHODS, 0)
    for h in NODES:
        prices = returns_at(h, table, True)
        for k, tr in trees.items():
            forecast[k] += prices[tr[h[:-1]], tr[h]] if len(h)%2 else prices[tr[h]]
    check(all(forecast[k] == v for k, v in opt.items()), "DP price")
    check(max(forecast.values()) == forecast["candidate"], "domination")
    return trees, {k: v/(2*DEN) for k, v in forecast.items()}


def schedule(tree, signals):
    history = "".join(map(str, signals))
    return tuple(tree[history[:t]] for t in range(4))


def conditional(packs, rules, trees):
    # Integrate each schedule over all market paths, summing probabilities of
    # indistinguishable signal sequences first. Never multiply VND by mass in int64.
    @lru_cache(None)
    def start(t, z, a):
        gain, due = account(packs[t][z], rules[a], allow=True)
        return int(gain.sum()), due

    @lru_cache(None)
    def pair(t, z, y, a, b):
        value, carry = start(t, z, a)
        return value + int(account(packs[t+1][y], rules[b], carry)[0].sum())

    @lru_cache(None)
    def paths(plan):
        a, b, c, d = plan
        return np.array([pair(0, z, y, a, b)+pair(2, x, w, c, d)
                         for z, y, x, w in STATES], dtype=object)

    result = {case: {} for case in (*SETTINGS, "reversal_exact")}
    for k, tree in trees.items():
        groups = {}
        for j, h in enumerate(LEAVES):
            groups.setdefault(schedule(tree, h), []).append(j)
        for case in result:
            total = loss = 0
            for plan, cols in groups.items():
                amounts = paths(plan)
                weight = mass(case)[:, cols].sum(axis=1)
                total += amounts @ weight.astype(object)
                loss += int(weight[amounts < 0].sum())
            result[case][k] = dict(score_num=total, loss_num=loss)
    start.cache_clear()
    pair.cache_clear()
    paths.cache_clear()
    return result
