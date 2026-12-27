"""Build and replay a public development panel. One frozen decision for shared signals."""

from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
import platform
import sys
from time import perf_counter, process_time
import zipfile

from . import analysis, api, market
from .audit import Replay, _inputs
from .plan import Board, require
from .scoring import simulate

import numpy
import psutil
import scipy
from threadpoolctl import threadpool_info, threadpool_limits

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
ARTIFACTS = ("observations.csv", "summary.json", "records.zip", "timings.csv")
FORMAT = "shift-assignment-development/1"
TIMING = ("prepare_s", "decide_s", "execute_s", "audit_s", "total_s", "cpu_s", "peak_mib")


def _digest(b):
    return hashlib.sha256(b).hexdigest()


def _sources():
    extra = [BASE / p for p in ("lab.py", "requirements.lock", "src/retail_lab/world.py",
                                "projects/P07/model.py")]
    source = [*HERE.glob("*.py"), HERE / "PROTOCOL.md", HERE / "CONTRACT.md", *extra]
    return {p.relative_to(BASE).as_posix(): _digest(p.read_bytes().replace(b"\r\n", b"\n"))
            for p in sorted(source)}


def _peak():
    if sys.platform == "win32":
        return psutil.Process().memory_info().peak_wset / 2**20
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (2**20 if sys.platform == "darwin" else 1024)


def _cases():
    for profile in ("smoke", "small", "standard"):
        for seed in (market.DEVELOPMENT if profile == "small" else (market.DEVELOPMENT[0],)):
            for scenario in market.SCENARIOS:
                yield profile, seed, scenario


def _name(profile, seed, scenario):
    require((profile, seed, scenario) in set(_cases()), "Not a registered development case")
    return f"{profile}-{seed}-{scenario}.json"


def _show_one(profile, seed, scenario, reuse):
    begin, cpu_start = perf_counter(), process_time()
    p, times = market.prepare(seed, scenario, profile)
    prepared = perf_counter()
    if scenario == "cluster":
        require(reuse is not None and market.digest(p) == reuse["input_hash"], "Unequal paired signals")
        plan = tuple(reuse[k] for k in ("decisions", "proof", "diagnostics"))
    else:
        plan = api.decide(p)
    planned = perf_counter()
    rec = api.assemble(seed, scenario, profile, p, times, plan)
    executed = perf_counter()
    screen = _review(rec, p, times)
    end = perf_counter()
    metrics = dict(profile=profile, seed=seed, scenario=scenario,
                   reuse=int(scenario == "cluster"),
                   prepare_s=prepared - begin, decide_s=planned - prepared, execute_s=executed - planned,
                   audit_s=end - executed, total_s=end - begin, cpu_s=process_time() - cpu_start,
                   peak_mib=_peak(), notice=market.NOTICE)
    return rec, metrics, screen


def _review(rec, p, times):
    errors = api.audit(rec)
    if errors:
        raise ValueError((rec["seed"], rec["scenario"], errors))
    info = rec["diagnostics"]
    require(info["seconds"] == 2.0 and info["passes"] == 4, "Unexpected solver limits")
    require("error" not in (info["p07"], info["nominal"]["lp"], info["nominal"]["mip"]),
            "Solver error in development sample")
    screen = simulate(Board(p), info["screen"], times)
    Replay(p, times).method(info["screen"], screen)
    return screen


def _paired(rec, first, slower):
    if first is not None:
        for name in ("jobs", "staff", "prior", "locked"):
            require(market.encode(first["problem"][name]) == market.encode(rec["problem"][name]),
                    "Pre-event pairing failed")
    if rec["scenario"] == "cluster":
        for name in ("problem", "decisions", "proof", "diagnostics"):
            require(market.encode(slower[name]) == market.encode(rec[name]),
                    "Same signal produced different decisions")


def _build(folder):
    rows, timings = [], []
    first = slower = None
    with zipfile.ZipFile(folder / "records.zip", "x") as bundle:
        for profile, seed, scenario in _cases():
            r, m, screen = _show_one(profile, seed, scenario, slower)
            if scenario == "base":
                first, slower = r, None
            elif scenario == "slowdown":
                slower = r
            _paired(r, first, slower)
            timings.append(m)
            if profile == "small":
                rows.extend(analysis.flatten(r, screen))
            meta = zipfile.ZipInfo(_name(profile, seed, scenario))
            meta.create_system = 3
            meta.external_attr = 0o100644 << 16
            bundle.writestr(meta, market.encode(r) + b"\n", compress_type=zipfile.ZIP_DEFLATED,
                            compresslevel=6)
            if scenario == "cluster":
                print(f"{profile} {seed} · 4 ca khớp · {sum(q['total_s'] for q in timings[-4:]):.3f} s",
                      flush=True)
    (folder / "observations.csv").write_bytes(analysis.table(rows))
    (folder / "timings.csv").write_bytes(analysis.table(timings))
    (folder / "summary.json").write_bytes(market.encode(analysis.summarize(rows)) + b"\n")


def panel(folder):
    folder = Path(folder)
    print(market.NOTICE)
    sources = _sources()
    folder.mkdir(parents=True, exist_ok=False)
    with threadpool_limits(limits=1):
        _build(folder)
        threads = [dict(api=q["internal_api"], threads=q["num_threads"])
                   for q in threadpool_info()]
        require(all(q["threads"] == 1 for q in threads), "Unexpected thread count")
    require(sources == _sources(), "Sources changed during measurement")
    index = dict(schema=FORMAT, notice=market.NOTICE, files=_files(folder), sources=sources,
                 python=platform.python_version(), system=platform.system(), numpy=numpy.__version__,
                 scipy=scipy.__version__, cpu_threads=1, pools=threads, records=len(list(_cases())))
    (folder / "manifest.json").write_bytes(market.encode(index) + b"\n")
    print("Đã đo. Dùng check để mở lại từng bản ghi.")


def _files(folder):
    return {name: _digest((folder / name).read_bytes().replace(b"\r\n", b"\n")
                          if name.endswith((".csv", ".json")) else (folder / name).read_bytes())
            for name in ARTIFACTS}


def _manifest(folder, check_sources):
    raw = (folder / "manifest.json").read_bytes().replace(b"\r\n", b"\n")
    meta = json.loads(raw)
    require(market.encode(meta) + b"\n" == raw and meta["schema"] == FORMAT
            and meta["notice"] == market.NOTICE and meta["cpu_threads"] == 1
            and meta["records"] == len(list(_cases())), "Development manifest")
    require(_files(folder) == meta["files"], "Artifact digest mismatch")
    if check_sources:
        require(_sources() == meta["sources"], "Development sources differ")
    return meta


def _read(bundle, case):
    filename = _name(*case)
    info = bundle.getinfo(filename)
    require(info.file_size <= 2**21 and info.compress_type == zipfile.ZIP_DEFLATED,
            "Bad ZIP entry")
    raw = bundle.read(info)
    obj = json.loads(raw)
    require(market.encode(obj) + b"\n" == raw, "Record is not canonical JSON")
    require((obj["profile"], obj["seed"], obj["scenario"]) == case, "Swapped case")
    return obj


def _check_timing(row, case):
    from math import isclose, isfinite

    profile, seed, scenario = case
    require(set(row) == {"profile", "seed", "scenario", "reuse", "notice", *TIMING}
            and (row["profile"], row["seed"], row["scenario"]) == (profile, str(seed), scenario)
            and row["reuse"] == str(int(scenario == "cluster"))
            and row["notice"] == market.NOTICE, "Timing case mismatch")
    times = {k: float(row[k]) for k in TIMING}
    require(all(isfinite(x) and x >= 0 for x in times.values()) and times["peak_mib"] > 0,
            "Invalid timings")
    require(isclose(sum(times[k] for k in TIMING[:4]), times["total_s"], abs_tol=1e-9),
            "Inconsistent elapsed time")


def _inventory(bundle):
    require(bundle.namelist() == [_name(*q) for q in _cases()], "Missing or extra records")


def stored(folder, seed, scenario, profile):
    folder = Path(folder)
    _manifest(folder, True)
    with zipfile.ZipFile(folder / "records.zip") as bundle:
        _inventory(bundle)
        return _read(bundle, (profile, seed, scenario))


def verify(folder):
    folder = Path(folder)
    print(market.NOTICE)
    _manifest(folder, True)
    times = list(csv.DictReader(io.StringIO((folder / "timings.csv").read_text(encoding="utf-8"))))
    require(len(times) == len(list(_cases())), "Wrong number of timings")
    rows = []
    first = slower = None
    with zipfile.ZipFile(folder / "records.zip") as bundle:
        _inventory(bundle)
        for idx, case in enumerate(_cases()):
            _check_timing(times[idx], case)
            r = _read(bundle, case)
            profile, seed, scenario = case
            if scenario == "base":
                first, slower = r, None
            elif scenario == "slowdown":
                slower = r
            _paired(r, first, slower)
            # Replay from the stored input rather than calling announce(), greedy() or solve().
            p, elapsed = _inputs(r)
            screen = _review(r, p, elapsed)
            if profile == "small":
                rows.extend(analysis.flatten(r, screen))
    actual = (folder / "observations.csv").read_bytes().replace(b"\r\n", b"\n")
    require(actual == analysis.table(rows), "Observations differ")
    expected = market.encode(analysis.summarize(rows)) + b"\n"
    require(expected == (folder / "summary.json").read_bytes().replace(b"\r\n", b"\n"),
            "Summary differs")
    print("Đối chiếu 128 ca gồm 120 lượt phát triển và 8 lượt đo tải, 600 dòng điểm chính.")
