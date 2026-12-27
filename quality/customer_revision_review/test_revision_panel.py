"""Check every disclosed number, including sign reversals, against independent replay."""
import json
from statistics import fmean

import pytest

from .checks import verify, PHASES, NOTICE


def effects(result):
    return tuple(round(result[k]["mean"], 2) for k in ("old_gap","new_gap","change_in_gap")) + (
        result["new_gap"]["wins"], result["new_gap"]["ties"], result["new_gap"]["losses"])


@pytest.mark.parametrize("phase", PHASES)
def test_replay_revised_panel(phase):
    panel, details = verify(phase)
    print(json.dumps(dict(disclaimer=NOTICE, phase=phase, **details), ensure_ascii=False))
    j = panel["journey"]["after"]
    m = panel["merchant"]
    summary = m["summary"]
    result = summary["equal"]
    assert details["journey"]["switched"] > 0
    assert details["merchant"]["return_on_idle_day_cells"] > 0
    if phase == "development":
        assert round(j["mean"], 4) == -.0833
        assert (m["filtered_cells"],m["filtered_k"]) == (2117,4710600)
        assert effects(result) == (-256.69,-289.60,-32.91,2,0,10)
        assert round(result["new_gap"]["mean"],6) == -289.598115
        return
    assert j["mean"] == pytest.approx(.09) and (j["wins"],j["ties"],j["losses"]) == (27,51,22)
    assert [round(x,3) for x in j["ci95"]] == [-.072,.252]
    e = details["merchant"]
    assert (e["matched_cells"],e["matched_k"],e["truth_k"]) == (198518,993875450,923138350)
    assert (m["filtered_cells"],m["filtered_k"]) == (18162,40837750)
    assert (e["residual_cells"], e["residual_k"]) == (13420,29899350)
    assert effects(summary["stable"]) == (1618.46,1598.98,-19.48,100,0,0)
    assert effects(summary["cycling"]) == (1323.43,1306.58,-16.84,100,0,0)
    assert effects(summary["switch"]) == (-3787.44,-3774.36,13.08,0,0,100)
    assert effects(result) == (-281.85,-289.60,-7.75,19,0,81)
    assert round(result["new_gap"]["mean"],6) == -289.598174
    assert [round(x,2) for x in result["new_gap"]["ci95"]] == [-359.97,-219.23]
    delta = result["change_in_gap"]
    assert [round(x,2) for x in delta["ci95"]] == [-27.71,12.22]
    assert (delta["wins"],delta["losses"]) == (49,51)
    for key, claim in {
        "reference":(7749.65,7782.98,33.33,4.58,64,7,29),
        "candidate":(7467.80,7493.38,25.58,7.91,67,0,33),
        "covered":(7328.30,7349.32,21.02,7.52,59,0,41),
        "greedy":(5652.98,5651.65,-1.33,5.24,49,1,50),
    }.items():
        r = result["methods"][key]
        d = r["delta"]
        assert (round(r["before"],2),round(r["after"],2),round(d["mean"],2),round(r["changed"],2),
                d["wins"],d["ties"],d["losses"]) == claim
    for name, rates in (("candidate",[4.035,3.832]),("reference",[25.893,25.335])):
        totals = summary["stable"]["methods"][name]["totals"]
        assert [round(100*t["misdirected_rate"],3) for t in totals] == rates
        assert all(t["newly_active"] == 0 for t in totals)
    reversals = [0,0]
    for row in m["rows"]:
        def mean(name, arm):
            return fmean(s[name]["score"][arm] for s in row["branches"].values())
        old, new = [mean("candidate",i)-mean("reference",i) for i in range(2)]
        reversals[0] += old > 0 > new
        reversals[1] += old < 0 < new
        if row["seed"] == 727706586103:
            assert round(mean("candidate",1)-mean("candidate",0),2) == -167.54
            assert round(mean("reference",1)-mean("reference",0),2) == 105.07
            assert round(new-old,2) == -272.61
    assert reversals == [10,4]

