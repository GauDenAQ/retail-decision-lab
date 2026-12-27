"""Independent finite-domain proof check. No optimizer or planner imports."""

import numpy as np

# Keep only a bounded number of live prefixes, even for adversarial certificates.
BATCH = 4096
MAX_NODES = 60_000_000
EPS = 1e-5


def certify(program, marks, upper, shadow, score):
    """Reject unless the submitted value covers all feasible leaves within EPS.

    The dual prices imply an additive loss for each group, including omission.
    Discard only branches where the LP envelope already rules out improvement,
    or a nonnegative resource vector exceeds the exact integer capacities.
    Verify all uncovered leaves directly, without tracking any best decision.
    """
    ceiling = upper - score + EPS
    caps = program.caps
    by_group = {}
    for key, mark in marks.items():
        by_group.setdefault(key[0], [(None, 0.0)]).append((key, mark))
    if not by_group:
        if abs(score) > EPS:
            raise ValueError("Objective differs from empty plan")
        return 0, 1
    groups = []
    for choices in by_group.values():
        top = max(mark for key, mark in choices)
        # A branch with reduced loss above the gap can be discarded at the root.
        options = [(k, top - m) for k, m in choices if top - m <= ceiling]
        if not options or len(options) > 10:
            raise ValueError("Invalid group domain")
        groups.append(sorted(options, key=lambda pair: pair[1]))
    groups.sort(key=len)
    size = len(groups)
    charges = []
    penalties = []
    means = np.zeros((size, 10, len(program.w), 3))
    costs = np.zeros((size, 10))
    for i, group in enumerate(groups):
        penalties.append(np.array([loss for k, loss in group]))
        use = np.zeros((len(group), 4), np.int64)
        for j, (key, _) in enumerate(group):
            if key is not None:
                use[j] = program.use[key]
                means[i, j] = program.flows[key]
                costs[i, j] = program.fees[key]
        charges.append(use)
    suffix = np.zeros((size + 1, 4), np.int64)
    for i in reversed(range(size)):
        suffix[i] = suffix[i + 1] + charges[i].max(axis=0)
    unit = shadow / np.maximum(1, caps)
    nodes = leaves = 0
    reached = False

    def inspect(codes):
        nonlocal leaves, reached
        leaves += len(codes)
        flow = np.zeros((len(codes), len(program.w), 3))
        fees = np.zeros(len(codes))
        for i in reversed(range(size)):
            codes, index = np.divmod(codes, 10)
            flow += means[i, index]
            fees += costs[i, index]
        covered = np.minimum(flow, program.need)
        surplus = flow - covered
        returns = (program.w @ covered) @ program.rates.T
        values = (
            returns.min(axis=1)
            - program.idle_bp * (program.w @ surplus).sum(axis=1)
            - fees
        )
        if np.any(~np.isfinite(values)) or np.any(values > score + EPS):
            raise ValueError("Feasible choice exceeds submitted integer objective")
        reached |= bool(np.any(np.abs(values - score) <= EPS))

    def visit(i, codes, available, room):
        nonlocal nodes
        nodes += len(codes) * len(charges[i])
        if nodes > MAX_NODES:
            raise ValueError("Proof budget exhausted, no certification")
        left, right = np.nonzero(room[:, None] >= penalties[i])
        remaining = available[left] - charges[i][right]
        valid = (remaining >= 0).all(axis=1)
        budget = room[left] - penalties[i][right]
        # An unavoidable unused reserve further tightens the dual envelope.
        valid &= np.maximum(0, remaining - suffix[i + 1]) @ unit <= budget
        if not np.any(valid):
            return
        codes = codes[left[valid]] * 10 + right[valid]
        remaining = remaining[valid]
        budget = budget[valid]
        for start in range(0, len(codes), BATCH):
            s = slice(start, start + BATCH)
            if i == size - 1:
                inspect(codes[s])
            else:
                visit(i + 1, codes[s], remaining[s], budget[s])

    visit(0, np.zeros(1, np.int64), caps[None, :], np.array([ceiling]))
    if not reached:
        raise ValueError("No surviving leaf verifies the submitted value")
    return nodes, leaves
