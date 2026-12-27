"""Replay the four non-solver control schedules against a shared planning book."""

from fractions import Fraction

CONTROLS = ("protect", "value", "incremental", "density")
NAMES = (*CONTROLS, "rebuild", "candidate")


def replay(d, rule):
    """Rank once per pass, but reevaluate net improvement and fit at each booking."""
    offers, staff = d["offers"], d["staff"]
    old = {offers[j]["client"]: (j, agent) for j, agent in d["prior"]} if rule != "value" else {}
    dropped, changed, moved = d["penalties"]
    unavailable = set(d["blocked"])
    minutes = [0] * len(staff)
    used = [0, 0, 0]
    spent = 0
    selected = {}
    trained = {
        (region, product): [
            i for i, w in enumerate(staff) if w["region"] == region and product in w["skills"]
        ]
        for region in range(4)
        for product in range(3)
    }

    def option(j, protect=False):
        o = offers[j]
        client, channel = o["client"], o["channel"]
        if (
            client in unavailable
            or spent + o["reserve"] > d["budget"]
            or used[channel] >= d["capacity"][channel]
        ):
            return None
        past = old.get(client)
        worker = None
        if not channel:
            ranking = []
            for a in trained[o["region"], o["product"]]:
                left = staff[a]["minutes"] - minutes[a]
                if left >= o["minutes"]:
                    ranking.append((past != (j, a), len(staff[a]["skills"]), left, a))
            if not ranking:
                return None
            worker = min(ranking)[-1]
        if protect and past != (j, worker):
            return None
        gain = o["gain"]
        if past:
            gain += dropped
            if past[0] != j:
                gain -= changed
            elif past[1] != worker:
                gain -= moved
        return (gain, worker) if gain > 0 else None

    def accept(order, protect=False):
        nonlocal spent
        for j in order:
            proposal = option(j, protect)
            if proposal:
                a = proposal[1]
                o = offers[j]
                unavailable.add(o["client"])
                used[o["channel"]] += 1
                spent += o["reserve"]
                if a is not None:
                    minutes[a] += o["minutes"]
                selected[j] = a

    if rule == "protect":
        incumbent = sorted((j for j, _ in d["prior"]), key=lambda j: (-offers[j]["gain"], j))
        accept(incumbent, protect=True)

    # Python's stable sort keeps the smaller index first when both priorities tie.
    keys = {}
    for j, o in enumerate(offers):
        proposal = option(j)
        if proposal:
            gain = proposal[0]
            key = Fraction(gain, max(1, o["reserve"])) if rule == "density" else gain
            keys[j] = (key, gain)
    accept(sorted(keys, key=keys.get, reverse=True))
    return [[j, selected[j]] for j in sorted(selected)]
