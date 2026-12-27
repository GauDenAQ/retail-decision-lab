"""Cross-check the scheduling CLI, including expected nonzero statuses."""

from contextlib import contextmanager
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

import pytest

from quality.certificate_review.contract import Book, canonical, stamp

from .audit import audit, exclude_increment, reconstruct
from .exercise import APP, HERE, child, degraded_guard, sample, zero_time_tamper


def example(name="combined"):
    return json.loads((APP / "examples" / name / "result.json").read_bytes())


@contextmanager
def workspace():
    with TemporaryDirectory(dir=HERE) as folder:
        yield Path(folder)


@pytest.mark.parametrize("case,code,score,upper", [
    ("combined", 0, 133_179, 133_179),
    ("exchange", 0, 10_075_000, 10_075_000),
    ("open", 3, 1_400_954, 1_401_095),
])
def test_static_examples(case, code, score, upper):
    x = sample(APP / "examples" / case, code)
    assert x["score"] == score and x["upper"] == upper
    assert x["gap"] == upper-score


@pytest.mark.parametrize("kind", [
    "staff", "blocked", "worker", "wrong_fee", "price", "digest", "wrong_gap", "same_client",
    "withdrawn_fee", "extra", "negative_price", "wrong_upper", "repeated_key_type", "false_winner",
])
def test_mutations(kind):
    data = example()
    p, s = data["payload"], data["summary"]
    if kind == "staff":
        s["context"]["staff"] = 99
    elif kind == "blocked":
        s["context"]["blocked"] = 3
    elif kind == "wrong_fee":
        s["methods"]["v0"]["penalty"] = 0
    elif kind == "withdrawn_fee":
        s["methods"]["v0"]["changes"]["dropped"] += 3
    elif kind == "digest":
        p["problem_sha256"] = "0"*64
    elif kind == "worker":
        p["v0"]["rows"][0][1] = 3  # absent employee
    elif kind == "price":
        p["v0"]["ceiling"] -= 1
    elif kind == "wrong_gap":
        s["decision"]["gap"] = False
    elif kind == "extra":
        p["source"]["outcome"] = 1
    elif kind == "negative_price":
        p["v3"]["proof"]["budget"] = -1
    elif kind == "wrong_upper":
        p["v3_evidence"]["summary"]["upper"] -= 1
    elif kind == "same_client":
        p["v3"]["rows"].append(p["v3"]["rows"][-1])
    elif kind == "repeated_key_type":
        p["initial"]["rows"][0][0] = True
    else:
        s["decision"]["method"] = "v3"
    data["payload_sha256"] = stamp(p)
    with pytest.raises(ValueError):
        audit(data)
    with workspace() as folder:
        file = folder / "lịch.json"
        file.write_bytes(canonical(data))
        child(["verify", "--input", file], 4, pure=True)


@pytest.mark.parametrize("bad", [
    b'{"payload":1,"payload":1}', b'{"value":1.0}', b'{"n":1e10}',
    b'{"v":NaN}', b'{"v":-Infinity}', b"\xff\xfe", b"0", b"[]",
    b"["*98 + b"]"*98, b"1"*33,
])
def test_malformed_wire_inputs(bad):
    with workspace() as folder:
        file = folder / "malformed.json"
        file.write_bytes(bad)
        child(["verify", "--input", file, "--json"], 4, pure=True)


def test_size_boundary_on_valid_structure():
    data = canonical(example())
    with workspace() as folder:
        file = folder / "case.json"
        with file.open("wb") as dst:
            dst.write(data)
            missing = 16*1024**2 - len(data)
            for _ in range(missing // 65536):
                dst.write(b" " * 65536)
            dst.write(b" " * (missing % 65536))
        command = ["verify", "--input", file, "--json"]
        assert child(command, 0, pure=True)["decision"]["score"] == 133_179
        with file.open("ab") as dst:
            dst.write(b" ")
        child(command, 4, pure=True)


def test_errors_existing_folder_and_unicode_output():
    with workspace() as folder:
        fresh = folder / "lịch thử"
        cmd = ["run", "--out", fresh, "--json"]
        child([*cmd, "--budget-pct", 101], 2)
        child([*cmd, "--seconds", -1], 2)
        child([*cmd, "--scenario", "invalid"], 2)
        child([*cmd, "--seed", 13600], 2)
        child(cmd, 5, pure=True)  # generation requires the installed packages
        child(["verify", "--input", fresh / "result.json"], 6, pure=True)
        assert not fresh.exists()
        x = child([*cmd, "--budget-pct", 0], 0)
        assert x["methods"]["v0"]["changes"]["withdrawn"] == 3
        assert x["methods"]["v0"]["changes"]["dropped"] == 15
        assert x["decision"]["score"] == -9000
        before = {path.name: path.read_bytes() for path in fresh.iterdir()}
        child(cmd, 6)
        assert before == {path.name: path.read_bytes() for path in fresh.iterdir()}
        summary = fresh / "summary.json"
        summary.write_text("{}", encoding="utf-8")
        verify = ["verify", "--input", fresh / "result.json", "--json"]
        assert child(verify, 0, pure=True) == x
        child([*verify, "--bundle"], 4, pure=True)



def test_relabelling_a_tree_as_zero_second_proof():
    # A different 80-client case also produced a no-proposal search tree.
    with workspace() as folder:
        output = folder / "initial"
        child(["run", "--scenario", "initial", "--seed", "13699", "--seconds", 5,
               "--out", output, "--json"], 0)
        data = json.loads((output / "result.json").read_bytes())
        x = audit(data)
        assert x["proof"] == "tree" and x["score"] == x["upper"] == 110_697
        zero_time_tamper(data, folder)


def test_seed_provenance_needs_rebuild():
    # An initial scenario has no random post-generation events. Changing its
    # seed does not change the claimed mathematical scheduling problem.
    with workspace() as folder:
        home = folder / "source"
        child(["run", "--scenario", "initial", "--seed", 13601, "--out", home, "--json"], 0)
        original = json.loads((home / "result.json").read_bytes())
        replacement = deepcopy(original)
        for obj in (replacement["payload"], replacement["summary"]):
            obj["recipe"]["seed"] = 13602
        replacement["payload_sha256"] = stamp(replacement["payload"])
        file = folder / "relabelled.json"
        file.write_bytes(canonical(replacement))
        assert audit(replacement)["problem_sha256"] == audit(original)["problem_sha256"]
        args = ["verify", "--input", file, "--json"]
        child(args, 0, pure=True)
        child([*args, "--rebuild"], 4)


def test_timeout_overrides_closed_interval():
    data = example()
    for row in (data["payload"], data["summary"]):
        row["signals"]["v3"] = "timeout"
    data["payload_sha256"] = stamp(data["payload"])
    data["summary"]["exit_code"] = 7
    assert audit(data)["gap"] == 0
    with workspace() as folder:
        report = folder / "timed.json"
        report.write_bytes(canonical(data))
        result = child(["verify", "--input", report, "--json"], 7, pure=True)
        assert result["decision"]["gap"] == 0 and result["exit_code"] == 7


def test_assignment_and_fee_permutation():
    # The old worker cannot handle the call. Swapping just the worker costs 50.
    p = dict(n=2, budget=100, capacity=[1, 1, 0], blocked=[], penalties=[600, 200, 50],
             staff=[dict(region=0, skills=[0], minutes=m) for m in (0, 12)], prior=[[0, 0]],
             offers=[dict(client=0, product=0, channel=c, region=0, minutes=12*(1-c),
                          gain=500, reserve=100) for c in (0, 1)])
    b = Book(p)
    assert b.ledger([[0, 1]])["score"] == 450
    assert b.ledger([[1, None]])["score"] == 300
    assert b.ledger([])["score"] == -600
    with pytest.raises(ValueError):
        b.ledger([[0, 0]])
    blocked = Book(dict(p, blocked=[0]))
    assert blocked.ledger([])["score"] == 0
    with pytest.raises(ValueError):
        blocked.ledger([[0, 1]])


def test_independent_exclusion_against_cartesian_product():
    r = Random(13617)
    for _ in range(80):
        n = 4
        budget = r.randrange(121)
        capacity = [r.randrange(5), r.randrange(5), 0]
        staff = [dict(region=0, skills=[0], minutes=r.choice([0, 12, 24])) for _ in range(2)]
        offers = [dict(client=i, product=0, channel=c, region=0, minutes=12*(1-c),
                       gain=r.randrange(-500, 850), reserve=r.randrange(100))
                  for i in range(n) for c in (0, 1)]
        blocked = [r.randrange(n)] if r.randrange(2) else []
        p = dict(n=n, budget=budget, capacity=capacity, blocked=blocked, penalties=[600, 200, 50],
                 staff=staff, prior=[[0, 0], [3, None]], offers=offers)
        best = -10_000
        for choices in product((-1, 0, 1, 2), repeat=n):
            # -1 = opt out, 0/1 = phone with that worker, 2 = SMS.
            if any(choices[i] != -1 for i in blocked):
                continue
            if any(choices.count(w)*12 > staff[w]["minutes"] for w in (0, 1)):
                continue
            if choices.count(2) > capacity[1] or sum(w in (0, 1) for w in choices) > capacity[0]:
                continue
            selected = [offers[2*i + int(w == 2)] for i, w in enumerate(choices) if w != -1]
            if sum(o["reserve"] for o in selected) > budget:
                continue
            score = sum(o["gain"] for o in selected)
            if 0 not in blocked:
                score -= {-1: 600, 0: 0, 1: 50, 2: 200}[choices[0]]
            if 1 not in blocked:
                score -= {-1: 600, 0: 200, 1: 200, 2: 0}[choices[1]]
            best = max(best, score)
        plan = {"proof": {"budget": r.randrange(9_000_000),
                          "capacity": [r.randrange(2_000_000_000) for _ in range(3)],
                          "staff": [r.randrange(100_000_000) for _ in range(2)]}}
        b = Book(p)
        assert not exclude_increment(b, plan, best-1)
        assert exclude_increment(b, plan, best)


def test_exchange_bound_witness_and_work_limit():
    payload = example("exchange")["payload"]
    book, _ = reconstruct(payload)
    assert not exclude_increment(book, payload["v0"], 10_074_999)
    assert exclude_increment(book, payload["v0"], 10_075_000)
    with pytest.raises(ValueError, match="operation limit"):
        exclude_increment(book, payload["v0"], 10_075_000, max_work=3)



def test_emergency_empty_plan_ineligible_for_strict_mode():
    with workspace() as folder:
        degraded_guard(folder)


@pytest.mark.parametrize("name", ["combined", "exchange", "open"])
def test_public_examples_exact_without_planner_or_tree(name):
    data = example(name)
    payload = data["payload"]
    book, _ = reconstruct(payload)
    feasible = data["summary"]["decision"]["score"]
    # Only raw action menus and the nonnegative resource prices are used.
    assert not exclude_increment(book, payload["v0"], feasible-1)
    stats = {}
    assert exclude_increment(book, payload["v0"], feasible, stats=stats)
    if name == "open":
        assert stats["decisions"] == 100
        assert 0 < stats["peak_states"] < 65_536
        assert data["summary"]["decision"]["gap"] == 141
        assert data["summary"]["exit_code"] == 3


def test_one_percent_on_identical_thousand_customer_source():
    # In the evidence matrix the 99%-of-capacity edge case uses smoke.
    # Repeat it here on the exact 1,000-customer source used for the cash shock.
    with workspace() as folder:
        reference = example("exchange")["payload"]["source"]
        for parameter, expected in (("capacity", 10_074_999), ("budget", 5_200_001)):
            home = folder / parameter
            child(["run", "--scenario", "exchange", "--profile", "small", "--seed", 13601,
                   f"--{parameter}-pct", 99, "--out", home, "--json"], 0)
            record = json.loads((home / "result.json").read_bytes())
            assert canonical(record["payload"]["source"]) == canonical(reference)
            row = audit(record)
            assert row["score"] == row["upper"] == row["enumerated"] == expected


def test_wording_change_preserves_existing_decisions():
    """Recover the pre-edit digest in memory, including all 17 rows and two negative controls."""
    from hashlib import sha256

    before = {
        "rules.py": "41ce5006ba7dd57c88aa2be6c81f043f6f41badce08f009aebe5a5ac139408fa",
        "report.py": "28ecb080b836502039e2633ef544f64ddda9c97c005281aaf900cd7d6edc1ad0",
        "examples/combined/report.md": "90f4e9aa44cca1364f6c9866621700866f1ac8ccb997f9d60bfd0338c8008819",
        "examples/exchange/report.md": "00d77c5da2b0f5ccb45d166eadf61cd9955a6da22bcdbe8eddeb4e91f83682ce",
        "examples/open/report.md": "6cbd0275d405bebff9bc42eebea66937fef644f93f11b5718607dc0b0a256ae7",
    }
    report = json.loads((HERE / "evidence.json").read_bytes())
    for name, old_hash in before.items():
        key = "scheduling_app/" + name
        text = (APP / name).read_text(encoding="utf-8")
        assert sha256(text.encode()).hexdigest() == report["files"][key]
        for current, old in (
            ("Chặn một số mã khách", "Rút quyền liên hệ"),
            ("Số mã bị chặn là", "Số khách bị chặn là"),
            ("Mã bị chặn phải loại khỏi lịch và không chịu phí.", "Rút quyền liên hệ không chịu phí."),
            ("Loại do bị chặn", "Rút quyền"),
        ):
            text = text.replace(current, old)
        assert sha256(text.encode()).hexdigest() == old_hash
        report["files"][key] = old_hash
    raw = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"
    assert sha256(raw.encode()).hexdigest() == "d7f5c25aff9b22a05f765927c818156337a9e9bbdc1c072ae5dd3f07b5f6f58e"
