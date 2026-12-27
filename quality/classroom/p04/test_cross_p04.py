"""Reviewer-side checks. No arithmetic or optimality evidence comes from the owner."""

from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

import pytest

from training.labs.p04 import cli
from training.labs.p04.answers.solution import solve

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LAB = ROOT / "training/labs/p04"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SAMPLE = random.Random(20261227).sample(range(1, 2**31 - 1), 20)
SEEDS = [0, 42, 2**31 - 1, *SAMPLE]
FROZEN = {
    "__init__.py": "5dad050f0dbbcb55495d2286524ea481f978a2388e0773d38610c860a0e7d387",
    "cli.py": "ea37e4215afc7e03efaa3fe39ffed6c26b6cedb22137f23feda4d25f1ac9700f",
    "test_p04_classroom.py": "7550440b7cb64bf9faeee7c4bf65b690ecc288b578c3e409ffc659d8c22121d7",
    "README.md": "39333e4738e0d79cfe666f5c00fe8cc0d480105e6e493e81e3942f3083bc4056",
    "answers/__init__.py": "e589c5c9cb43e23254d9059be9070e47c10f6042ee210dc61131f44bba4335e1",
    "answers/solution.py": "3f12f0d88a4fc018d9fa8d7b1a8bc6e7b8a6a3d38056fa354bf4fafe154fafb3",
    "answers/README.md": "a60e4eb27e080cc4ecf6e3064c4557abab70402e07e8a4685296d4d1d791e2af",
}


def test_reviewed_version():
    for path, expected in FROZEN.items():
        content = (LAB / path).read_bytes().replace(b"\r\n", b"\n")
        assert sha256(content).hexdigest() == expected, f"Re-review required for {path}"


def half_up(amount):
    return int(amount + F(1, 2))


def independent(p):
    """The coefficients here are the published exercise, not values copied from case.terms."""
    actions = {"keep": (0, 0, 0, 0)}
    if p["eligible"] is not True:
        return actions
    actions["review"] = (0, 0, 1, p["info_k"] - 12)
    for key, divisor in [("low", 5), ("high", 2)]:
        change = p["old_k"] // divisor
        if not 0 < change <= p["room_k"]:
            continue
        expected = F(p["use_bp"], 10000) * F(p["draw_bp"], 10000)
        debt = half_up(change * expected)
        exposure = half_up(F(69, 100) * debt + F(31, 100) * change)
        capital = half_up(F(3, 25) * exposure)
        risk = F(p["pd_bp"], 10000) + (F(1, 100) if key == "high" else 0)
        loss = half_up(F(12, 25) * exposure * risk)
        value = half_up(F(83, 1000) * debt) - half_up(F(capital, 10)) - 9 - loss
        actions[key] = capital, loss, 0, value
    return actions


def ledger(case, actions):
    region = dict.fromkeys("ABC", 0)
    expected = {p["id"] for p in case["profiles"]}
    assert set(actions) == expected
    el = tickets = net = 0
    for p in case["profiles"]:
        k, e, r, v = independent(p)[actions[p["id"]]]
        region[p["region"]] += k
        el += e
        tickets += r
        net += v
    return dict(capital_k=sum(region.values()), region_k=region, loss_k=el,
                reviews=tickets, net_k=net)


def limits(totals):
    actual = (totals["capital_k"], max(totals["region_k"].values()),
              totals["loss_k"], totals["reviews"])
    return tuple(a-b for a, b in zip(actual, (1800, 780, 165, 2)))


def oracle(case):
    """Condition on credit increases only. Fill unused review slots by marginal value."""
    profiles = case["profiles"]
    choices = [independent(p) for p in profiles]
    regions = [ord(p["region"]) - ord("A") for p in profiles]
    tickets = sorted(((m["review"][3], i) for i, m in enumerate(choices)
                      if "review" in m and m["review"][3] > 0), reverse=True)
    best = -1
    count = 0
    for row in product(*[[a for a in m if a != "review"] for m in choices]):
        count += 1
        caps = [0, 0, 0]
        el = gain = 0
        for i, a in enumerate(row):
            k, e, _, v = choices[i][a]
            caps[regions[i]] += k
            el += e
            gain += v
        if sum(caps) > 1800 or max(caps) > 780 or el > 165:
            continue
        reviews = [(v, i) for v, i in tickets if row[i] == "keep"][:2]
        gain += sum(v for v, _ in reviews)
        if gain > best:
            best = gain
            plan = dict(zip([p["id"] for p in profiles], row))
            for _, i in reviews:
                plan[profiles[i]["id"]] = "review"
    assert count == 4374
    return best, plan


def pack(case, actions):
    return dict(case_sha256=case["case_sha256"], disclaimer=NOTICE,
                decisions=[dict(id=k, action=v) for k, v in actions.items()])


def actions_for(case, **updates):
    result = {p["id"]: "keep" for p in case["profiles"]}
    result.update(updates)
    return result


def compare(case, plan, target):
    actual = ledger(case, plan)
    valid = max(limits(actual)) <= 0
    score = max(0, 100 * actual["net_k"] // target) if valid else 0
    record = json.loads(json.dumps(pack(case, plan)))
    record["decisions"].reverse()
    result = cli.grade(case, record)
    assert result["totals"] == actual
    assert result.get("optimum_k") == (target if valid else None)
    assert type(result["score"]) is int and result["score"] == score
    assert result["passed"] is (score >= 80)
    assert result["feedback"] and result["disclaimer"] == NOTICE
    return result


@pytest.mark.parametrize("seed", SEEDS)
def test_whole_portfolio(seed):
    case = cli.make_case(seed)
    original = deepcopy(case)
    assert case["limits"] == dict(capital_k=1800, region_k=780, loss_k=165, reviews=2)
    assert case["version"] == "RDL-30.P04.v1" and case["disclaimer"] == NOTICE
    assert len(case["profiles"]) == 10
    for p in case["profiles"]:
        assert independent(p) == dict(cli.menu(p, case["terms"]))
    best, witness = oracle(case)
    assert best > 0
    assert compare(case, witness, best)["score"] == 100
    owner = solve(case, cli.menu)
    assert compare(case, owner, best)["score"] == 100
    rng = random.Random(seed)
    for _ in range(4):
        sample = {p["id"]: rng.choice(list(independent(p))) for p in case["profiles"]}
        compare(case, sample, best)
    assert case == original


@pytest.mark.parametrize("seed, pattern, index, over", [
    (15, "hhlkklklkk", 0, 0),
    (166, "kkhlhklkkk", 0, 1),
    (0, "kkhhkkhkkk", 1, 0),
    (1814841797, "klkkkhhkkk", 1, 1),
    (42, "llhlkkkkkk", 2, 0),
    (789218056, "hkkllhklkk", 2, 1),
    (42, "lllrkhrkkk", 3, 0),
    (42, "lllrkhrkrk", 3, 1),
])
def test_one_limit_in_isolation(seed, pattern, index, over):
    case = cli.make_case(seed)
    codes = dict(k="keep", h="high", l="low", r="review")
    actions = {p["id"]: codes[c] for p, c in zip(case["profiles"], pattern, strict=True)}
    exceed = limits(ledger(case, actions))
    assert exceed[index] == over and max(exceed[:index] + exceed[index+1:]) <= 0
    target, _ = oracle(case)
    result = compare(case, actions, target)
    assert ("optimum_k" in result) is (over == 0)


@pytest.mark.parametrize("pattern,score", [("klhkhkkkkk", 0), ("klhhklkkkk", 79),
                                            ("kkhhlklkkk", 80)])
def test_threshold(pattern, score):
    case = cli.make_case(0)
    codes = dict(k="keep", h="high", l="low")
    actions = {p["id"]: codes[c] for p, c in zip(case["profiles"], pattern, strict=True)}
    result = compare(case, actions, oracle(case)[0])
    assert result["score"] == score
    assert result["passed"] is (score >= 80)


def test_hand_calculation_and_same_file_mutation():
    case = cli.make_case(42)
    high = independent(case["profiles"][0])["high"]
    assert half_up(F(9633, 2)) == 4817
    assert high == (752, 120, 0, 196)
    plan = actions_for(case, H01="low", H02="low", H03="low", H04="review",
                       H06="high", H07="review")
    target, _ = oracle(case)
    assert target == 373
    before = compare(case, plan, target)
    assert before["totals"] == dict(capital_k=1342, region_k={"A": 301, "B": 285, "C": 756},
                                     loss_k=152, reviews=2, net_k=373)
    plan["H01"] = "high"
    after = compare(case, plan, target)
    assert after["totals"]["loss_k"] == 236 and after["totals"]["net_k"] == 484
    assert after["score"] == 0 and not after["passed"]
    assert "EL" in after["feedback"]


def reject(case, answer):
    report = cli.grade(case, answer)
    assert report["passed"] is False and report["score"] == 0
    assert report["feedback"] and report["disclaimer"] == NOTICE


def test_mutate_a_real_optimum_and_reject_otherwise_passing_files():
    c = cli.make_case(42)
    good = pack(c, oracle(c)[1])
    assert cli.grade(c, good)["passed"]
    rows = good["decisions"]
    for change in ({"action": None}, {"action": "keep "}, {"id": "H02"}, {"action": 0},
                   {"action": ["keep"]}, {"net_k": 373}, {"action": {"value": "keep"}},
                   {"action": True}, {"id": None}, {"id": "H01\u200b"}):
        bad = deepcopy(good)
        bad["decisions"][0].update(change)
        reject(c, bad)
    for ident, action in [("H10", "review"), ("H09", "low"), ("H08", "high")]:
        bad = deepcopy(good)
        next(x for x in bad["decisions"] if x["id"] == ident)["action"] = action
        reject(c, bad)
    for bad in ([], None, {}, dict(good, score=100), dict(good, passed=True), dict(good, totals={}),
                dict(good, case_sha256="0"*64), dict(good, disclaimer=None)):
        reject(c, bad)
    for bad_rows in (None, rows[:-1], rows+[rows[0]], [rows[0]]*10, [None]+rows[1:]):
        reject(c, dict(good, decisions=bad_rows))
    reject(cli.make_case(0), good)


def test_regeneration_even_with_consistent_edited_hash():
    case = cli.make_case(42)
    witness = oracle(case)[1]
    for edit in (lambda c: c["limits"].update(loss_k=999), lambda c: c["profiles"].pop(),
                 lambda c: c["profiles"][0].pop("draw_bp"),
                 lambda c: c["profiles"][0].update(eligible=1),
                 lambda c: c["profiles"][0].update(room_k=0),
                 lambda c: c["terms"].update(lgd_bp=0),
                 lambda c: c.update(version="other"), lambda c: c.update(seed=True)):
        edited = deepcopy(case)
        del edited["case_sha256"]
        edit(edited)
        raw = json.dumps(edited, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        edited["case_sha256"] = sha256(raw.encode("utf-8")).hexdigest()
        reject(edited, pack(edited, witness))


def invoke(*args):
    p = subprocess.run([sys.executable, "-B", "-S", "-m", "training.labs.p04.cli", *map(str, args)],
                       cwd=ROOT, capture_output=True, timeout=10)
    assert not p.stderr
    out = json.loads(p.stdout.decode("utf-8"))
    assert out["disclaimer"] == NOTICE and out["feedback"]
    return p.returncode, out


@pytest.fixture
def on_disk():
    with TemporaryDirectory(dir=HERE, prefix="thử p04 ") as tmp:
        folder = Path(tmp)
        case, blank, sample = [folder / name for name in ("case.json", "submission.json", "answer.json")]
        assert invoke("new", "--seed", 42, "--out", folder)[0] == 0
        assert invoke("solve", "--case", case, "--out", sample)[0] == 0
        yield case, blank, sample


def test_disk_corruption_and_incomplete_submission(on_disk):
    case, blank, sample = on_disk
    original = sample.read_bytes()
    c = json.loads(case.read_bytes())
    decisions = json.loads(original)["decisions"]
    actions = {r["id"]: r["action"] for r in decisions}
    assert ledger(c, actions)["net_k"] == oracle(c)[0]
    assert invoke("grade", "--case", case, "--submission", blank)[0] == 1
    assert invoke("grade", "--case", case, "--submission", sample)[1]["score"] == 100
    # A single edit invalidates an otherwise correct file, without touching case.json.
    next(r for r in decisions if r["id"] == "H10")["action"] = "review"
    mutated = json.loads(original)
    mutated["decisions"] = decisions
    sample.write_text(json.dumps(mutated), encoding="utf-8")
    exitcode, report = invoke("grade", "--case", case, "--submission", sample)
    assert exitcode == 1 and report["passed"] is False and "H10" in report["feedback"]
    duplicate = original.replace(b'"action":', b'"action": "bad", "action":', 1)
    assert json.loads(duplicate) == json.loads(original)
    for payload in (duplicate, original + b" " * 131072, b"\xff", b"NaN", b"{}",
                    b"1e999", b"[", b"["*1800+b"]"*1800, b'{"score":100,"passed":true}'):
        sample.write_bytes(payload)
        code, result = invoke("grade", "--case", case, "--submission", sample)
        assert code == 1 and result["score"] == 0 and result["passed"] is False
    sample.write_bytes(original.ljust(131072, b" "))
    assert invoke("grade", "--case", case, "--submission", sample)[0] == 0
    sample.write_bytes(original.ljust(131073, b" "))
    assert invoke("grade", "--case", case, "--submission", sample)[0] == 1


def test_repeated_submission_never_replaces_the_blank_silently(on_disk):
    case, blank, sample = on_disk
    result = invoke("grade", "--case", case, "--submission", blank, "--submission", sample)
    assert result[0] == 1 and result[1]["passed"] is False and result[1]["score"] == 0, result


@pytest.mark.parametrize("flag", ["case", "seed", "out"])
def test_other_ambiguous_arguments_are_rejected_before_io(on_disk, flag):
    case, blank, sample = on_disk
    folder = case.parent
    before = {f.name: f.read_bytes() for f in folder.iterdir()}
    commands = {
        "case": ["grade", "--case", folder / "absent.json", f"--case={case}",
                 "--submission", sample],
        "seed": ["new", "--seed", 2**31, "--seed=42", "--out", folder / "other"],
        "out": ["solve", "--case", case, "--out", blank, "--out", folder / "other.json"],
    }
    code, report = invoke(*commands[flag])
    assert code == 1 and report["passed"] is False and report["score"] == 0, report
    assert {f.name: f.read_bytes() for f in folder.iterdir()} == before


# P04-CLI-01 recheck. Keep all four original failures above as separate regression tests.
@pytest.fixture(scope="module")
def flag_inputs():
    with TemporaryDirectory(dir=HERE, prefix="đề=42 ") as tmp:
        folder = Path(tmp)
        case = folder / "case.json"
        blank = folder / "submission.json"
        sample = folder / "đáp án=42.json"
        assert invoke("new", "--seed=42", "--out", folder)[0] == 0
        assert invoke("solve", f"--case={case}", f"--out={sample}")[0] == 0
        code, report = invoke("grade", "--case", case, f"--submission={sample}")
        assert code == 0 and report["score"] == 100 and report["passed"] is True
        yield folder, case, blank, sample


def snapshot(folder):
    return {p.relative_to(folder).as_posix(): (None if p.is_dir() else p.read_bytes())
            for p in folder.rglob("*")}


@pytest.mark.parametrize("command,key", [
    ("grade", "submission"), ("grade", "case"),
    ("solve", "case"), ("solve", "out"), ("new", "out"), ("new", "seed"),
])
@pytest.mark.parametrize("joined_first,joined_last", list(product([False, True], repeat=2)))
@pytest.mark.parametrize("identical", [False, True], ids=["different", "same"])
def test_repeated_option_matrix(flag_inputs, command, key, joined_first, joined_last,
                                identical, monkeypatch):
    folder, case, blank, sample = flag_inputs
    out = folder / ("new=case" if command == "new" else "new=answer.json")
    final = dict(seed="42", case=case, submission=sample, out=out)
    other = dict(seed="2147483648", case=folder / "missing.json", submission=blank,
                 out=folder if command == "new" else blank)
    partner = {("grade", "case"): "submission", ("grade", "submission"): "case",
               ("solve", "case"): "out", ("solve", "out"): "case",
               ("new", "seed"): "out", ("new", "out"): "seed"}[command, key]

    def arg(name, value, attached):
        return [f"--{name}={value}"] if attached else ["--" + name, str(value)]

    args = [command, *arg(key, (final if identical else other)[key], joined_first),
            *arg(partner, final[partner], not joined_first), *arg(key, final[key], joined_last)]
    before = snapshot(folder)
    # A real process must fail even when the last value by itself would be valid.
    code, outcome = invoke(*args)
    assert code == 1 and outcome["passed"] is False and outcome["score"] == 0
    assert "lặp" in outcome["feedback"] and "totals" not in outcome
    assert snapshot(folder) == before

    # Also fail on an attempted read, even if it leaves no observable file change.
    def forbidden(*args, **kwargs):
        pytest.fail("ambiguous input reached a path, data generator, grader or solver")

    for attr in ("Path", "make_case", "read_json", "write_new", "grade"):
        monkeypatch.setattr(cli, attr, forbidden)
    monkeypatch.setattr(sys.modules[solve.__module__], "solve", forbidden)
    with pytest.raises(ValueError, match="lặp"):
        cli.dispatch(args)
    assert snapshot(folder) == before


@pytest.mark.parametrize("args", [
    ("--help", "-h"),
    ("new", "-hh"),
    ("grade", "--help", "--submission=x", "--submission", "y"),
    ("solve", "--case=", "--case=valid", "--out=sample"),
    ("new", "--seed", "42", "-h", "--seed=42"),
    ("grade", "--case=a", "--submission=s", "--case", "b", "--case=c"),
])
def test_no_early_help_or_empty_option_bypass(args):
    code, result = invoke(*args)
    assert code == 1 and result["passed"] is False and result["score"] == 0
    assert "totals" not in result

