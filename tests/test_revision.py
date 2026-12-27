"""Controls for replacing a single cohort without reusing rejected observations."""

from pathlib import Path

import pytest

from quality.conductor.conftest import init_lab, commitment, put, write_bytes, edit_json
from workbench import revision as r
from workbench import pilots as p


def build(base, mp):
    lab = init_lab(base, mp)
    for key, value in {
        "ROOT": base,
        "HOME": base / "pilots",
        "INITIAL": lab.plan,
        "LOCK": base / "pilots" / "revision.json",
        "NEW": base / "repair" / "deposits",
        "__file__": str(base / "workbench/revision.py"),
    }.items():
        mp.setattr(r, key, value)
    write_bytes(r.NEW.parent / "__init__.py", b"# test")
    for file in ("__init__.py", "solver.py", "api.py"):
        write_bytes(r.NEW / file, b"# test")
    write_bytes(Path(r.__file__), b"# test")
    write_bytes(r.HOME / "round1/README.md", b"incident")
    plan = dict(lab.seeds, deposits=list(range(18000000, 18000100)))
    commitment(base / "new.json", plan, r.HOME / "plan-2.sha256")
    mp.setattr(r, "solve", lab.fake[r.KEY].run)
    put(r.LOCK, r.identity())
    return lab, plan


@pytest.mark.parametrize(
    "change", ["earlier", "repeated", "small", "float", "old", "other", "one", "bad_size"]
)
def test_no_reuse(tmp_path, monkeypatch, change):
    lab, plan = build(tmp_path, monkeypatch)
    if change == "other":
        plan["pricing"] = plan["pricing"][::-1]
    elif change == "bad_size":
        plan[r.KEY].pop()
    elif change == "one":
        plan[r.KEY] = lab.seeds[r.KEY]
    else:
        plan[r.KEY][0] = {
            "earlier": p.read(r.ROOT / "evidence/confirmation-plan.json")["capital"][1],
            "repeated": plan[r.KEY][2],
            "small": 4501,
            "float": 1.2,
            "old": lab.seeds["refill"][1],
        }[change]
    commitment(tmp_path / "new.json", plan, r.HOME / "plan-2.sha256")
    with pytest.raises(ValueError):
        r.check_plan((tmp_path / "new.json").read_bytes())


def test_integration(tmp_path, monkeypatch):
    lab, plan = build(tmp_path, monkeypatch)
    for m in (r, p):
        monkeypatch.setattr(m, "atomic", write_bytes)
        monkeypatch.setattr(m, "put", put)
        monkeypatch.setattr(m, "resources", lambda: {"process_peak_MiB": 1.25})
    raw = (tmp_path / "new.json").read_bytes()
    replacement = tmp_path / "replacement"
    source = r.locks()[r.KEY]
    assert source != lab.frozen["code_hash"]
    for n in p.ROSTER:
        p.batch(lab.source, n, lab.seeds[n], lab.frozen)
    with pytest.raises(ValueError):
        r.publish(raw, lab.source, lab.source, lab.public, lab.archive)
    assert not lab.public.exists()
    r.batch(replacement, plan[r.KEY], source)
    r.batch(replacement, plan[r.KEY], source)
    assert r.read(replacement / r.KEY / "progress.json")["reused"] == 300
    archive = tmp_path / "success.zip"
    r.publish(raw, lab.source, replacement, lab.public, archive)
    r.verify(lab.public)
    r.verify(lab.public, archive, True)
    with (
        edit_json(lab.public / "summary.json", lambda d: d["studies"]["pricing"].update(n=-1)),
        pytest.raises(ValueError),
    ):
        r.verify(lab.public)
    with (
        edit_json(lab.public / "summary.json", lambda d: d["versions"].update(python="99.1.2")),
        pytest.raises(ValueError),
    ):
        r.verify(lab.public, archive)
    with (
        edit_json(
            lab.public / "summary.json",
            lambda d: d["studies"][r.KEY].update(source=lab.frozen["code_hash"]),
        ),
        pytest.raises(ValueError),
    ):
        r.verify(lab.public)
    write_bytes(r.NEW / "api.py", b"# changed")
    with pytest.raises(ValueError):
        r.verify(lab.public)
