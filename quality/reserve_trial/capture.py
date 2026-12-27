"""Test harness only: observe RDL-100's otherwise unsaved solver outputs.

The independent book, certificates, probabilities and ledgers never import this module.
"""

from unittest.mock import patch

from .book import DEV, N, PAIRS, STEPS
from .gates import require


def capture(seed, *, historical=True):
    require(type(seed) is int and seed in DEV, "development seed required")
    from research.reserve_design import design
    from pilots.reserves import api
    from studies.capital import api as original

    world, _ = original.make_world(N, seed)
    data = original.model.generate(world, {})
    traced = []

    class Probe(design.Robust):
        def solve(self, *args, **kw):
            result = super().solve(*args, **kw)
            traced.append(result)
            return result

    with patch.object(design, "Robust", Probe):
        fallback, paths = design.solve_grid(data)
    ordered = [fallback, *(x for family in PAIRS for x in paths[family])]
    require(len(traced) == 43, "RDL-100 plan trace")
    plans = []
    for key, plan, response in zip(STEPS, ordered, [traced[0], *traced[1::2], *traced[2::2]],
                                   strict=True):
        require(key == plan.key and tuple(response.picks) == plan.picks
                and response.value == plan.value, "RDL-100 trace binding")
        plans.append(dict(key=key, picks=list(plan.picks), plan_value_k=plan.value,
                          upper_k=response.upper, prices=response.prices, status=response.status))
    controls = {}
    if historical:
        _, _, controls, labels, _ = api.plan(data)
        require(set(labels.values()) == {"FEASIBLE"}, "legacy status")
    return plans, controls
