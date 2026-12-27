"""ZIP round trips in memory. The real CLI has no small-sample or plan bypass."""
from copy import deepcopy
from io import BytesIO, StringIO
import csv
import json
import subprocess
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import pytest

from . import __main__ as cli
from . import archive as ar, summary as stats
from . import N, NOTICE, TERMS, digest, encode
from .solver_log import NODE_MESSAGE
from .test_appointment_review import dev_choices, dev_log, exploratory, load, routes

SAMPLE = [19701, 19706, 19723]


class Memory:
    def __init__(self, raw):
        self.raw = raw

    def is_file(self):
        return True

    def open(self, mode):
        assert mode == "rb"
        return BytesIO(self.raw)


def line(data):
    return encode(data) + b"\n"


def packed(parts):
    buffer = BytesIO()
    with ZipFile(buffer, "w", allowZip64=False) as z:
        for name, raw in parts.items():
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, raw, compress_type=ZIP_DEFLATED)
    return Memory(buffer.getvalue())


def make_fixture(cutoff=False, invalid=False):
    """Build a rehearsal from the old public ledger and stored ex ante fractions."""
    data = exploratory()
    parts = {"plan.json": encode(SAMPLE)}
    src = ar.sources()
    h, c = ar.sha(parts["plan.json"]), digest(src)
    lines, picks, timings, commits = [], [], [], []
    for i, seed in enumerate(SAMPLE):
        r = load(seed)
        prior = data[seed]
        solver = dev_log(r)
        if cutoff and i == 0:
            region = solver["regions"][1]
            assert region["source"] == "mip"
            region.update(kind="limit", status=4, message=NODE_MESSAGE, nodes=160)
            if invalid:
                region["x"][0] = 0.5
            r["diagnostics"]["nominal"].update(
                mip="limit", nodes=sum(q["nodes"] or 0 for q in solver["regions"]))
        selection = dev_choices(prior)
        time = {key: (i+1)*(j+1) for j, key in enumerate(ar.TIMES)}
        visible = digest(dict(problem=r["problem"], routes=routes(r)))
        commitment = digest(dict(index=i, seed=seed, input_hash=r["input_hash"],
                                 decisions=r["decisions"], proof=r["proof"], solver=solver,
                                 diagnostics=r["diagnostics"], choices=selection,
                                 visible_sha256=visible))
        wrapper = dict(index=i, record=r, choices=selection, solver=solver, timing=time, notice=NOTICE,
                       visible_sha256=visible, commitment=commitment)
        parts[f"records/{i:04d}.json"] = line(wrapper)
        picks.append(selection)
        timings.append(time)
        commits.append(commitment)
        for name, (delay, fee) in TERMS.items():
            chosen = "candidate" if name == "candidate" else selection[name]["selected"]
            row = dict(index=i, seed=seed, selected=chosen, policy=name, delay=delay, fee=fee,
                       cohort=prior["cohort"], timeout=int(cutoff and i == 0), notice=NOTICE)
            for key, prefix in [(chosen, ""), ("reference", "ref_")]:
                realized = prior["realized"][key]
                for field in ("score", "cancelled"):
                    row[prefix+field] = realized[field]
                for field in ("bad", "delayed"):
                    row[prefix+field] = realized[field][delay // 15]
                row[prefix+"utility"] = row[prefix+"score"] - fee * row[prefix+"bad"]
            for field in ("score", "utility", "bad"):
                row["d_"+field] = row[field] - row["ref_"+field]
            lines.append(row)
    b = digest(dict(code_sha256=c, plan_sha256=h, commitments=commits))
    metadata = dict(schema="p07-rehearsal/2", notice=NOTICE, count=len(SAMPLE),
                    code_sha256=c, plan_sha256=h, seal=b)
    out = StringIO(newline="")
    writer = csv.DictWriter(out, stats.COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(lines)
    parts["observations.csv"] = out.getvalue().encode()
    policies = {k: stats.policy(k, [r for r in lines if r["policy"] == k], picks) for k in TERMS}
    resources = stats.resources(timings, [(False, False, cutoff and k == 0) for k in range(len(SAMPLE))])
    parts["summary.json"] = line(dict(**metadata, primary=None, policies=policies, resources=resources))
    env = dict(python="3.10.7", system="Windows", solver_threads=1, pools=[["openblas", 1]],
               versions=dict(numpy="2.2.6", scipy="1.15.3", psutil="7.1.3", threadpoolctl="3.6.0"))
    parts["manifest.json"] = line(dict(**metadata, sources=src, environment=env,
                                      files={k: ar.sha(v) for k, v in parts.items()}))
    return parts, (h, c, b)


@pytest.fixture(scope="module")
def fixture():
    return make_fixture()


@pytest.fixture
def rehearsal(monkeypatch):
    """Three old development shifts only. The summary has no trial gate."""
    def read_dev(raw, h):
        if ar.sha(raw) != h or raw != encode(SAMPLE):
            raise ValueError("rehearsal pin")
        return SAMPLE
    monkeypatch.setattr(ar, "parse_plan", read_dev)
    monkeypatch.setattr(ar, "SCHEMA", "p07-rehearsal/2")
    monkeypatch.setattr(ar, "N", len(SAMPLE))
    monkeypatch.setattr(stats, "N", len(SAMPLE))
    monkeypatch.setattr(stats, "primary", lambda x, y: None)


def test_no_rehearsal_in_production(fixture):
    parts, tokens = fixture
    assert ar.N == N == stats.N == 1024
    with pytest.raises(ValueError, match="ZIP directory"):
        ar.review(packed(parts), *tokens)
    with pytest.raises(ValueError, match="plan size"):
        ar.parse_plan(parts["plan.json"], tokens[0])
    for invalid in (encode([19701] * N), encode([True] * N), encode({}), b"[false]"):
        with pytest.raises(ValueError):
            ar.parse_plan(invalid, ar.sha(invalid))


def test_review_cli_read_only(fixture, rehearsal, monkeypatch, capsys):
    parts, (h, c, b) = fixture
    args = ["mock.zip", "--sha256", h, "--code", c, "--seal", b]
    monkeypatch.setattr(cli, "Path", lambda path: packed(parts))
    assert cli.main(args) == 0
    reply = json.loads(capsys.readouterr().out)
    assert reply["verified"] and reply["primary"] is None
    assert reply["audited"]["method_items"] == len(SAMPLE) * 4 * 144
    assert reply["policies"] == json.loads(parts["summary.json"])["policies"]
    for flag in ("--code", "--sha256", "--seal"):
        with pytest.raises(SystemExit) as exc:
            cli.main([*args, flag + "=" + h])
        assert exc.value.code == 2
    capsys.readouterr()
    assert cli.main([*args[:-1], "a" * 64]) == 1
    out = capsys.readouterr()
    assert not out.out and json.loads(out.err)["verified"] is False


def test_module_without_author_imports():
    script = ("import sys,quality.appointment_review.__main__,quality.appointment_review.summary;"
              "assert not any(m.startswith(('research.', 'quality.appointment_cost')) "
              "for m in sys.modules)")
    subprocess.run([sys.executable, "-B", "-X", "utf8", "-c", script], check=True, cwd=ar.ROOT)


@pytest.mark.parametrize("defect", ["solver", "old_schema", "header", "extra", "missing", "order", "bad_hash",
                                    "duplicate_key", "seal", "plan", "commit", "visible",
                                    "index", "type", "clock", "threads", "unknown", "sources",
                                    "summary", "gate", "timeout", "csv", "score", "resources"])
def test_tampered_archive(fixture, rehearsal, defect):
    original, pins = fixture
    parts = deepcopy(original)
    manifest = json.loads(parts.pop("manifest.json"))
    summary = json.loads(parts["summary.json"])
    row = json.loads(parts["records/0000.json"])
    h, c, b = pins
    if defect == "solver":
        row["solver"]["regions"][0]["x"][0] += 1e-12
    elif defect == "old_schema":
        manifest["schema"] = summary["schema"] = "p07-rehearsal/1"
    elif defect == "header":
        manifest["count"] = 1024
    elif defect == "extra":
        parts["other.json"] = b"{}"
    elif defect == "missing":
        del parts["records/0002.json"]
    elif defect == "order":
        parts["plan.json"] = parts.pop("plan.json")
    elif defect == "seal":
        b = "0" * 64
        manifest["seal"] = summary["seal"] = b
    elif defect == "plan":
        parts["plan.json"] += b"\n"
    elif defect == "commit":
        row["commitment"] = "0" * 64
    elif defect == "visible":
        row["visible_sha256"] = "0" * 64
    elif defect == "index":
        row["index"] = 1
    elif defect == "type":
        row["index"] = False
    elif defect == "clock":
        row["timing"]["solve_ns"] = -1
    elif defect == "threads":
        manifest["environment"]["pools"] = [["openblas", 8]]
    elif defect == "unknown":
        row["undocumented"] = 0
    elif defect == "sources":
        manifest["sources"]["unexpected.py"] = "0" * 64
    elif defect == "summary":
        summary["policies"]["R30"]["d_utility"]["wins"] += 1
    elif defect == "gate":
        summary["primary"] = {"promising": True}
    elif defect == "timeout":
        summary["resources"]["limits"]["any"] += 1
    elif defect == "csv":
        parts["observations.csv"] = parts["observations.csv"].replace(b",R30,", b",R60,", 1)
    elif defect == "score":
        m = row["record"]["methods"]["candidate"]
        m["score"] += 1
        m["items"][0]["net"] += 1
    elif defect == "resources":
        row["timing"]["solve_ns"] += 1
    parts["records/0000.json"] = line(row)
    parts["summary.json"] = line(summary)
    if defect == "duplicate_key":
        parts["records/0000.json"] = b'{"index":0,' + parts["records/0000.json"][1:]
    manifest["files"] = {k: ar.sha(v) for k, v in parts.items()}
    if defect == "bad_hash":
        manifest["files"]["summary.json"] = "a" * 64
    parts["manifest.json"] = line(manifest)
    with pytest.raises(ValueError):
        ar.review(packed(parts), h, c, b)


def test_1024_row_arithmetic_only(fixture):
    """Exercise the full reduction without any trial seeds or new simulations.

    Repeat three already verified *rows* as pure number vectors. These cannot
    satisfy the unique plan or seed checks and never enter review().
    """
    parts, _ = fixture
    previous = list(csv.DictReader(StringIO(parts["observations.csv"].decode())))
    cases = [json.loads(parts[f"records/{i:04d}.json"]) for i in range(len(SAMPLE))]
    rows, choices, times, limited = [], [], [], []
    for i in range(N):
        j = i % len(SAMPLE)
        choices.append(cases[j]["choices"])
        times.append(cases[j]["timing"])
        limited.append((False, False, False))
        for row in previous[j*4:j*4+4]:
            item = {k: v if k in ("selected", "policy", "notice") else int(v)
                    for k, v in row.items()}
            rows.append(dict(item, index=i))
    out = StringIO(newline="")
    w = csv.DictWriter(out, stats.COLUMNS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    panels = {k: stats.policy(k, rows[j::4], choices) for j, k in enumerate(TERMS)}
    def bound(field, sign):
        q = panels["R30"][field]
        return q["mean"] + sign * float(stats.T) * q["sd"] / 32
    lower, upper = bound("d_utility", -1), bound("d_bad", 1)
    gate = dict(policy="R30", reference="reference", confidence=.95, df=1023,
                critical=float(stats.T), lower_utility=lower, upper_bad=upper,
                degenerate_utility=panels["R30"]["d_utility"]["sd"] == 0,
                degenerate_bad=panels["R30"]["d_bad"]["sd"] == 0,
                utility_ok=lower > 0, bad_ok=upper <= 0, promising=lower > 0 and upper <= 0)
    inputs = rows, choices, times, limited, out.getvalue().encode()
    summary = dict(primary=gate, policies=panels, resources=stats.resources(times, limited))
    result = stats.reconcile(*inputs, summary)
    assert result["audited"] == dict(shifts=1024, jobs=147456, method_ledgers=4096,
                                     method_items=589824, selections=3072, rows=4096)
    gate["promising"] = not gate["promising"]
    with pytest.raises(ValueError, match="primary"):
        stats.reconcile(*inputs, summary)


def test_crossed_timeout_reasons_and_cpu():
    times = [dict(plan_peak_bytes=7, grade_peak_bytes=4, solve_ns=10, score_ns=4,
                  plan_cpu_ns=2, grade_cpu_ns=1),
             dict(plan_peak_bytes=8, grade_peak_bytes=9, solve_ns=8, score_ns=1,
                  plan_cpu_ns=5, grade_cpu_ns=2)]
    result = stats.resources(times, [(True, True, False), (True, False, True)])
    assert result["limits"] == {"p07": 2, "lp": 1, "mip": 1, "any": 2}
    assert result["max_shift_ns"] == 14 and result["elapsed_ns"] == 23
    assert result["cpu_ns"] == 10 and result["process_peak_bytes"] == 9


def test_status_four_after_resealing(rehearsal):
    parts, pins = make_fixture(cutoff=True)
    result = ar.review(packed(parts), *pins)
    assert result["audited"]["regions"] == 4 * len(SAMPLE)
    assert result["audited"]["status4_regions"] == 1
    z = json.loads(parts["records/0000.json"])["solver"]["regions"][1]
    assert result["status4"] == [dict(index=0, region=1, nodes=160, columns=len(z["x"]),
                                      chosen=len(z["chosen"]), source="mip", max_error=0.0)]
    assert result["resources"]["limits"] == {"mip": 1, "lp": 0, "p07": 0, "any": 1}
    # Regenerate the per-record seals, B and manifest hashes around a forged x.
    bad, new_pins = make_fixture(cutoff=True, invalid=True)
    assert pins[:2] == new_pins[:2] and new_pins[2] != pins[2]
    with pytest.raises(ValueError, match="non-integral incumbent"):
        ar.review(packed(bad), *new_pins)
