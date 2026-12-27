"""Compare the two application paths on the sealed public panel."""
from threadpoolctl import threadpool_limits
from .comparison import comparison
from .inputs import parse
from .__main__ import HERE
from .replay import compare


def test_negative_controls_reproduced_and_fixed():
    with threadpool_limits(limits=1):
        result = comparison()
    assert result["historical"]["copied_score_k"] == 1e8
    assert result["verified_rejections"] == dict(score=True,fee=True,price=True,buffer=True)


def test_repaired_panel_vs_independent_replay():
    from research.funding_stress.verified.api import check_all
    observed = check_all()
    reference = parse((HERE/"evidence.json").read_bytes())
    assert observed["plans_checked"] == 120 and observed["cohorts"] == 30
    for name in ("fixed","full"):
        before = reference["bridge"][name]
        after = observed["paired"][name]
        compare(after["break_even_bp"], before["break_even_bp"],name,1e-6)
        for level,values in before["effect_k"].items():
            compare(after["effect_k"][level],values,name,1e-6)
