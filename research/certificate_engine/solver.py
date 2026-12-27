"""Produce a portable claim about a frozen schedule, optionally finding a better one."""

from __future__ import annotations

from .kernels import dynamic, envelope, halves, obstruction
from .limits import DEFAULT, DEPTH, MAX_GROUP_VISITS, SCALE, Meter, Stop
from .reduction import branch, mandatory_excess, need, reduce
from .suggest import Suggestions, warm
from .verify import _plan, assemble, normalize

_NUMERIC = (ImportError, ValueError, ArithmeticError, RuntimeError, MemoryError, TypeError,
            LookupError, AttributeError, TimeoutError)


class Search:
    def __init__(self, p, schedule, limits, log):
        self.meter = Meter(limits)
        self.log = log
        log.update(events=[], mip=None, warm=False, lp_calls=0, obstructions=0,
                   residual_groups=0, residual_actions=0)
        self.p = p
        self.original = schedule
        self.initial = normalize(p, schedule)
        self.best = self.priced = self.initial
        self.floor = self.best["score"]
        self.proof = dict(prices=self.initial["proof"], floor=self.floor, method="price")
        self.upper = self.initial["ceiling"]

    def note(self, reason):
        if reason not in self.log["events"]:
            self.log["events"].append(reason)

    def consider(self, rows, *, numeric=False):
        try:
            candidate = _plan(self.p, rows, self.priced["proof"])
        except ValueError:
            if not numeric:
                raise
            self.note("invalid_suggestion")
            return
        if candidate["score"] <= self.best["score"]:
            return
        original = dict(self.initial["rows"])
        restored = [[j, original.get(j, a)] for j, a in rows]
        if restored != rows:
            try:
                alt = _plan(self.p, restored, self.priced["proof"])
            except ValueError:
                pass
            else:
                if alt["score"] >= candidate["score"]:
                    candidate = alt
        self.best = candidate

    def take(self, columns, *, numeric=False):
        m = self.m
        if not columns and m.groups and numeric:
            return
        if (len(columns) != len(m.groups)
                or any(type(i) is not int or not 0 <= i < len(m.options) for i in columns)
                or len({m.owner[k] for k in columns}) != len(m.groups)):
            if numeric:
                self.note("invalid_suggestion")
                return
            raise ArithmeticError("Bad exact witness")
        value = m.constant + sum(m.options[k].value for k in columns)
        if value <= self.best["score"]:
            return
        pairs = list(m.fixed)
        pairs.extend(m.options[k].pair for k in columns if m.options[k].pair is not None)
        self.consider(sorted(list(a) for a in pairs), numeric=numeric)
        if not numeric:
            need(self.best["score"] >= value, "Witness lost score")

    def use_price(self, q):
        priced = _plan(self.p, self.initial["rows"], q)
        if priced["ceiling"] < self.upper:
            self.priced = priced
            self.upper = priced["ceiling"]
            self.proof["prices"] = q
            if self.best is not self.initial:
                self.best = _plan(self.p, self.best["rows"], q)

    def prepare(self):
        self.meter.tick()
        if self.upper == self.floor:
            return
        self.use_price(dict(budget=0, capacity=[0, 0, 0], staff=[0] * len(self.p["staff"])))
        self.consider([])
        if self.best["score"] == self.upper:
            return
        price = self.priced["proof"]
        weak = not any([price["budget"], *price["staff"], *price["capacity"]])
        if (weak or self.upper - self.best["score"] > max(5_000, abs(self.best["score"]) // 2)
                ) and len(self.p["offers"]) >= 1000:
            self.log["warm"] = True
            try:
                hint = warm(self.p, self.meter)
                if hint is not None:
                    self.use_price(hint[0])
                    self.consider(hint[1], numeric=True)
                else:
                    self.note("warm_unavailable")
            except _NUMERIC:
                self.note("warm_error")
        self.floor = self.proof["floor"] = self.best["score"]

    def run(self):
        self.prepare()
        if self.upper <= self.best["score"]:
            return
        m = self.m = reduce(self.p, self.initial, self.priced, self.floor, self.meter)
        if m is None or not m.groups:
            if m is not None:
                self.take([])
            self.proof["method"] = "forced"
            self.upper = self.floor if m is None else max(self.floor, min(m.constant, self.upper))
            return
        self.log.update(residual_groups=len(m.groups), residual_actions=len(m.options))
        for method, kernel in (("dp", dynamic), ("halves", halves)):
            if method == "halves" and len(m.caps) != 1:
                continue
            try:
                optimum = kernel(m, self.meter, witness=True)
            except Stop as exc:
                self.note(str(exc))
            else:
                if optimum is not None:
                    self.take(optimum[1])
                self.proof["method"] = method
                self.upper = self.floor if optimum is None else max(self.floor, min(optimum[0], self.upper))
                return
        self.meter.tick()
        try:
            self.hints = Suggestions(m)
        except _NUMERIC:
            self.note("matrix_error")
            return
        try:
            columns, status, count = self.hints.mip(self.meter)
            self.log["mip"] = dict(status=status, nodes=count)
            self.take(columns, numeric=True)
        except Stop as exc:
            self.note(str(exc))
        except _NUMERIC:
            self.note("mip_error")
        if self.upper <= self.best["score"]:
            return
        node, bound = self.visit(m.groups, self.upper)
        self.proof.update(method="tree", tree=node)
        self.upper = bound

    def visit(self, menus, inherited, depth=0, pending=0):
        meter, m = self.meter, self.m
        meter.visit(len(menus))
        if mandatory_excess(m, menus):
            return {"infeasible": True}, self.floor
        price, split = [0] * len(m.caps), None
        self.log["lp_calls"] += 1
        try:
            guessed = self.hints.lp(menus, meter)
            if guessed is not None:
                price, split, columns = guessed
                self.take(columns, numeric=True)
            else:
                self.note("lp_unavailable")
        except _NUMERIC:
            self.note("lp_error")
        raw = envelope(m, menus, price)
        upper = max(self.floor, min(inherited, raw // SCALE))
        node = dict(prices=price)
        if upper <= self.best["score"]:
            return node, upper
        if split is None and not any(price):
            split = next((g[0] for g in menus if len(g) > 1), None)
        reason = ("depth" if depth >= DEPTH else "nodes"
                  if meter.nodes + 2 + pending > meter.limits.nodes else "visits"
                  if meter.visits + (2 + pending) * len(menus) > MAX_GROUP_VISITS else None)
        can_branch = split is not None and reason is None
        low = self.best["score"]
        # A loose relaxation benefits from an early split before spending
        # millions of operations on a weak projection.
        if not (can_branch and depth == 0 and upper - low > 250):
            claim = low
            for attempt in range(4 if not can_branch else 1):
                if claim >= upper:
                    break
                try:
                    self.log["obstructions"] += 1
                    excluded = obstruction(m, menus, price, raw, claim + 1, meter)
                except Stop as exc:
                    self.note(str(exc))
                    break
                if excluded:
                    node.update(exclude_above=claim)
                    upper = claim
                    if claim == low:
                        return node, upper
                else:
                    if claim + 1 >= upper:
                        break
                    low = claim + 1
                claim = (low + upper) // 2
        if can_branch:
            try:
                yes, a = self.visit(branch(m, menus, split, True), upper, depth + 1, pending + 1)
                no, b = self.visit(branch(m, menus, split, False), upper, depth + 1, pending)
            except Stop as exc:
                self.note(str(exc))
            else:
                if max(a, b) < upper:
                    node.update(key=split, yes=yes, no=no)
                    upper = max(a, b)
        elif split is not None and reason:
            self.note(reason)
        return node, upper

    def finish(self):
        meter = self.meter
        self.log.update(expanded=meter.expanded, nodes=meter.nodes, dp_peak=meter.dp_peak,
                        half_peak=meter.half_peak, operations=meter.ops,
                        open=self.upper > self.best["score"])
        proposal = self.best if self.best["score"] > self.initial["score"] else None
        return assemble(self.p, self.original, self.initial, proposal, self.proof, self.upper)


def prove(problem, schedule, *, limits=DEFAULT, stats=None):
    """Return a portable certificate. Numeric telemetry is never part of the claim."""
    if stats is not None and (type(stats) is not dict or stats or stats is problem or stats is schedule):
        raise ValueError("Use an empty telemetry dict")
    search = Search(problem, schedule, limits, {} if stats is None else stats)
    try:
        search.run()
    except Stop as exc:
        search.note(str(exc))
    return search.finish()
