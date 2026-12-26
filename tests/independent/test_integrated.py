"""Independent ledger reconciliation for the P02/03/04 -> P01 -> P07 chain."""
from collections import Counter
from copy import deepcopy
from math import fsum

import pytest

from .checks import persisted


def reconcile(d, plan):
    ids, minutes, channels = set(), Counter(), Counter()
    revenues, costs, reserves = [], [], []
    for row in plan["rows"]:
        assert 0 <= row["offer"] < len(d["offers"])
        o = d["offers"][row["offer"]]
        i, ch = o["id"], o["channel"]
        assert i not in ids and i == row["id"]
        ids.add(i)
        assert d["consent"][i] and d["recent"][i] < 2 and not o["reason"]
        assert ch in o["allowed"]
        assert 0 <= o["day"] < o["expires"] <= 30
        assert not (o["source"] == "P04" and ch != 0)
        assert o["expected"] + o["fee"] <= o["cost"] + 1e-9
        assert row["fee"] == pytest.approx(o["fee"])
        assert row["value"] == pytest.approx(o["raw_net"] - o["fee"])
        revenues.append(o["raw_net"] - o["fee"])
        costs.append(o["expected"] + o["fee"])
        reserves.append(o["cost"])
        channels[ch] += 1
        person = row["staff"]
        if o["minutes"]:
            assert isinstance(person, int) and 0 <= person < len(d["staff"])
            employee = d["staff"][person]
            assert employee["region"] == o["region"]
            assert o["product"] in employee["skills"]
            minutes[person] += o["minutes"]
            assert minutes[person] <= employee["minutes"]
        else:
            assert person is None
    assert len(ids) == plan["contacts"]
    assert plan["minutes"] == [minutes[j] for j in range(len(d["staff"]))]
    assert plan["channel_load"] == [channels[c] for c in range(len(d["capacities"]))]
    assert all(channels[c] <= limit for c, limit in enumerate(d["capacities"]))
    assert fsum(revenues) == pytest.approx(plan["net"])
    assert fsum(costs) == pytest.approx(plan["expected_cost"])
    assert fsum(reserves) == pytest.approx(plan["reserve"])
    assert plan["reserve"] <= d["budget"] + 1e-8
    assert plan["remaining_conflicts"] == 0


def test_integrated_saved_ledger_and_forgeries(tmp_path):
    from retail_lab.integrated import build, coordinate, check
    data = build("smoke", 98001, {"budget_each": 7, "staff_pct": 10})
    result = coordinate(data)
    saved = persisted(tmp_path, "linked_input.json", data)
    assert set(saved["upstream"]) == {"P02", "P03", "P04"}
    assert "independent" in result
    for key in ("repaired", "joint"):
        plan = persisted(tmp_path, "linked_" + key + ".json", result[key])
        assert check(saved, plan) == []
        reconcile(saved, plan)
    plan = result["joint"]
    assert plan["rows"]
    customer = plan["rows"][0]["id"]
    denied = deepcopy(saved)
    denied["consent"][customer] = False
    assert check(denied, plan)
    expired = deepcopy(saved)
    expired["offers"][plan["rows"][0]["offer"]]["expires"] = 0
    assert check(expired, plan)
    repeat = deepcopy(plan)
    repeat["rows"].append(dict(repeat["rows"][0]))
    assert check(saved, repeat)
    double = deepcopy(plan)
    first = double["rows"][0]
    first["value"] -= first["fee"]
    double["net"] -= first["fee"]
    assert check(saved, double)
    overload = deepcopy(saved)
    assigned = next(r for r in plan["rows"] if r["staff"] is not None)
    overload["staff"][assigned["staff"]]["minutes"] = 0
    assert check(overload, plan)


@pytest.mark.parametrize("settings", [{"budget_each": 0.},
                                      {"staff_pct": 0., "app_pct": 0., "sms_pct": 0., "rounds": 1}])
def test_no_capacity_no_double_benefit(settings):
    from retail_lab.integrated import build, coordinate, check
    data = build("smoke", 98001, settings)
    results = coordinate(data)
    for policy in ("repaired", "joint"):
        final = results[policy]
        assert check(data, final) == []
        reconcile(data, final)
        assert final["net"] == final["contacts"] == 0


def staff_bottleneck():
    """One viable call versus three higher combined scores that cannot be staffed."""
    from retail_lab.integrated import PRICES
    offers = []
    for client, product, ch, net, region in (
            (0, 0, 0, 11., 0), (0, 1, 1, 10., 0), (1, 1, 0, 10., 1),
            (2, 1, 0, 9., 1), (3, 1, 0, 8., 1)):
        fee = PRICES[ch]
        offers.append(dict(id=client, source=("P02", "P03")[product], product=product,
                           channel=ch, value=net, raw_net=net + fee, fee=fee, cost=fee,
                           expected=0., allowed=[ch], region=region, label="kiểm chéo",
                           reason=None, day=0, expires=23, minutes=0 if ch else 12 + 4*product,
                           proposal=f"probe-{client}-{product}-{ch}", group=f"client-{client}", risk=0.))
    return dict(n=4, offers=offers, staff=[dict(region=0, minutes=60, skills=[0, 1])],
                capacities=[1, 1, 0], rounds=3, budget=100., consent=[True]*4, recent=[0]*4)


def test_round_limit_and_ledger_when_staff_are_unavailable(tmp_path):
    from retail_lab.integrated import coordinate, check
    data = staff_bottleneck()
    outcome = coordinate(data)
    persisted(tmp_path, "staff_bottleneck.json", dict(input=data, result=outcome))
    assert outcome["independent"]["duplicates"] == 1
    for name in ("repaired", "joint"):
        plan = outcome[name]
        assert check(data, plan) == []
        reconcile(data, plan)
        assert plan["net"] <= 11.  # At most one placeable customer.
    assert len(outcome["joint"]["attempts"]) <= 3
    assert outcome["preferred"] in ("repaired", "joint")
    assert outcome[outcome["preferred"]]["net"] == 11.
    widened = coordinate({**data, "rounds": 4})
    assert widened["joint"]["net"] == 11.


def test_settlement_expectation_reconciles_with_reserved_cash():
    from retail_lab.integrated import build, coordinate, settle
    data = build("smoke", 511, {})
    policies = coordinate(data)
    n = data["n"]
    for name in ("repaired", "joint"):
        plan = policies[name]
        paid = settle(data, plan, {"u": [0.]*n, "demand": [1.]*n})
        skipped = settle(data, plan, {"u": [.99]*n, "demand": [1.]*n})
        assert paid["simulated_spend"] == pytest.approx(plan["reserve"])
        assert skipped["simulated_spend"] <= paid["simulated_spend"]
        for observed, forecast in (("simulated_spend", "expected_cost"), ("simulated_net", "net")):
            assert .6 * paid[observed] + .4 * skipped[observed] == pytest.approx(plan[forecast])
