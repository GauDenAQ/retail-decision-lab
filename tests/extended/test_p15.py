"""Rolling, strict first-passage checks with no fitted parameters from production."""
from copy import deepcopy
from random import Random

import pytest

from tests.extended.review import check_contract, persist, plain

GRID = (0, 10, 20, 30, 40, 50, 70, 90)


def test_blind_smoke_p15(tmp_path):
    check_contract("P15", tmp_path)


def breach(account, week, adjustments):
    cash = account["balance"][week]
    for day, (plan, err) in enumerate(zip(account["plan"][week], adjustments), 1):
        cash += plan + err
        if cash < 0:
            return day
    return 0


def warn(account, week, rule, fixed_k=500):
    if not account["consent"] or account["recent"] >= 2 or rule == 0:
        return False
    if rule == "fixed":
        return account["balance"][week] <= fixed_k
    if rule == "planned":
        return bool(breach(account, week, [0] * 7))
    # Explicitly sort the low point of each path, independently of hit counts.
    cutoff = (week - 12) * 7
    visible = [account["residual"][t] for t in range(week) if account["known"][t] <= cutoff]
    if not visible:
        return bool(breach(account, week, [0] * 7))
    low_points = []
    for past in visible:
        balances = [account["balance"][week] + sum(account["plan"][week][:day]) + sum(past[:day])
                    for day in range(1, 8)]
        low_points.append(min(balances))
    low_points.sort()
    return low_points[(rule * len(visible) - 1) // 100] < 0


def reference(data, rule, fixed_k=500):
    reward = messages = 0
    targets = []
    for a in data["accounts"]:
        for w in (8, 9, 10, 11):
            if a["known"][w] > 0 or not warn(a, w, rule, fixed_k):
                continue
            messages += 1
            reward += 48 if breach(a, w, a["residual"][w]) else -22
        if warn(a, 12, rule, fixed_k):
            targets.append(a["id"])
    return reward, -messages, sorted(targets)


def expected_rule(data):
    return max(GRID, key=lambda q: (*reference(data, q)[:2], -q))


def envelope(i, value):
    return dict(id=i, consent=True, recent=0, scale=1,
                balance=[value] * 13, plan=[[0] * 7 for _ in range(13)],
                residual=[[0] * 7 for _ in range(12)], known=[(w-11)*7 for w in range(12)])


def compare(data, cfg):
    from projects.P15 import audit, model
    quantile = expected_rule(data)
    for policy, rule in [(model.baseline, "fixed"), (model.EXTRA["planned"], "planned"),
                         (model.solve, quantile)]:
        forecast, _, ids = reference(data, rule, cfg.get("fixed_k", 500))
        decision = policy(data, cfg)
        assert decision["objective"] == pytest.approx(forecast / 10)
        assert decision["q"] == (quantile if type(rule) is int else None)
        assert sorted(row["id"] for row in decision["rows"]) == ids
        assert all(row["day"] == 0 for row in decision["rows"])
        assert not audit.check(plain(data), plain(decision), cfg)


def test_known_late_and_quantile_historical_windows():
    rng = Random(319712)
    for run in range(12):
        accounts = []
        for i in range(7):
            x = envelope(i, 500)
            x.update(consent=bool(i % 4), recent=i % 3,
                     balance=[rng.randint(10, 33) * 20 for week in range(13)],
                     plan=[[rng.randrange(-200, 140) for day in range(7)] for week in range(13)])
            for t in range(12):
                x["known"][t] += rng.choice([0, 0, 1, 8, 9])
                x["residual"][t] = None if x["known"][t] > 0 else [rng.randrange(-200, 230) for day in range(7)]
            accounts.append(x)
        compare(dict(accounts=accounts), {"fixed_k": (0, 250, 500)[run % 3]})


def test_application_rejects_altered_files_p15(tmp_path):
    from tests.extended.review import check_runner
    check_runner("P15", tmp_path)


def recurring(i=0):
    a = envelope(i, 10000)
    for w in (0, 8, 9, 10, 11):
        # A single negative day counts even if the closing balance is positive.
        a["residual"][w] = [0, 0, -10001, 10001, 0, 0, 0]
    return a


def test_fixed_no_alert_beats_quantile_and_reverse(tmp_path):
    import numpy as np
    from projects.P15 import model, audit

    def score(data, plan):
        return model.evaluate(data, plan, {"rng": np.random.default_rng(151542)}, {})

    data = dict(accounts=[recurring()])
    compare(data, {})
    tuned = model.solve(data, {})
    fixed = model.baseline(data, {})
    assert tuned["q"] == 10 and tuned["objective"] == 19.2
    assert fixed["rows"] == [] and fixed["objective"] == 0.
    assert tuned["rows"] == [dict(id=0, day=0)]
    a = score(data, tuned)
    assert a["kpi"] == -2.2 < score(data, fixed)["kpi"] == 0.
    assert a["false_alerts"] == 1 and a["lead_days"] is None
    # Same history, but this time a later scheduled expense really causes a shortfall.
    adverse = deepcopy(data)
    adverse["accounts"][0]["plan"][12] = [0, 0, -20000, 20000, 0, 0, 0]
    assert model.solve(adverse, {}) == tuned
    b = score(adverse, tuned)
    assert b["kpi"] == 4.8 > score(adverse, fixed)["kpi"] == 0.
    assert b["true_alerts"] == 1 and b["lead_days"] == 3
    assert b["missed"] == 0 and b["nuisance_points"] == .2
    persist(tmp_path, "fixed_reversal.json", dict(plan=tuned, quiet=a, expense=b))
    for label, bad in (("absent", dict(tuned, rows=[])), ("wrong_day", dict(tuned, rows=[dict(id=0, day=1)])),
                       ("threshold", dict(tuned, q=90))):
        assert audit.check(data, persist(tmp_path, label + ".json", bad), {})


def test_delay_boundary_and_no_history():
    from projects.P15 import model, audit

    base = recurring()
    base["known"][0] = -28
    data = dict(accounts=[base])
    compare(data, {})
    timely = model.solve(data, {})
    delayed = deepcopy(data)
    delayed["accounts"][0]["known"][0] = -27
    compare(delayed, {})
    late = model.solve(delayed, {})
    assert timely["objective"] == 19.2 and late["objective"] == 14.4
    unknown = deepcopy(data)
    unknown["accounts"][0]["known"][11] = 1
    with pytest.raises(ValueError):
        model.solve(unknown, {})
    assert audit.check(unknown, timely, {})
    unknown["accounts"][0]["residual"][11] = None
    compare(unknown, {})
    assert model.solve(unknown, {})["objective"] == 14.4
    blank = envelope(0, 0)
    blank.update(known=[1] * 12, residual=[None] * 12)
    blank["plan"][12][3] = -1
    case = {"accounts": [blank]}
    compare(case, {"fixed_k": 0})
    assert model.solve(case, {})["q"] == 0
    assert not model.solve(case, {})["rows"]
    assert len(model.planned(case, {})["rows"]) == 1


def test_exact_zero_and_protected_accounts():
    import numpy as np
    from projects.P15 import model

    accounts = [recurring(i) for i in range(4)]
    for a in accounts:
        a["plan"][12][0] = -20000
    accounts[0]["consent"] = False
    accounts[1]["recent"] = 2
    accounts[2]["recent"] = 1
    accounts[3]["plan"][12][0] = -10000
    data = dict(accounts=accounts)
    compare(data, {})
    # A zero minimum is not a shortfall, so the planned rule warns only account 2.
    assert model.planned(data, {})["rows"] == [dict(id=2, day=0)]
    chosen = model.solve(data, {})
    assert {r["id"] for r in chosen["rows"]} == {2, 3}
    observed = model.evaluate(data, chosen, {"rng": np.random.default_rng(271)}, {})
    assert observed["missed_ineligible"] == 2 and observed["eligible"] == 2
    assert observed["true_alerts"] + observed["false_alerts"] == 2
    assert observed["missed"] == observed["missed_eligible"] + 2
    assert observed["late_notice_day1"] >= 1
    assert model.solve(data, {"shock_pct": 300}) == chosen
