"""Transport checks for the nine RDL-126 and six RDL-134 public records."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import math
import platform
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

from quality.stream_bound_review import review as small
from quality.stream_scale_review import review as big, records
from quality.stream_scale_review.replay import verify_response
from quality.scale_portability.replay import locked_lines, ARCHIVE, libraries
from quality.scale_portability.diff import encode
from quality.scale_portability.guard import guarded
from research.stream_bound import audit, master, trial
from research.stream_scale import check, pipeline, journal
from threadpoolctl import threadpool_limits
from . import DEV, KEYS, HERE, NOTICE, REFERENCE, need
from .compare import diff, journals
from .observe import local, compare

PIN = "fa819979ddfe32ccdc0faaf922268f1da4042ee6da03aeaa6fee3f541e8502de"
TRACE = "864f6ea98a0b620eae745774854d2cbf500a3108fa6058b873f0ec07c1e2f57b"
SMALL = "24570df8b1235759272e0a217dda081291d32b5650fd810eac4e7807bd61b075"
BIG = "262f73d801cb828cfc5394c20b57b298fd604e16e46fa386d109404dc9914dea"


def checked(path, pinned):
    raw = records.lf(path)
    need(sha256(raw).hexdigest() == pinned, "source " + path.name)
    data = records.read(raw)
    need(data["disclaimer"] == NOTICE, "disclaimer")
    return data["cases"]


def locked():
    records.lock()
    windows = checked(REFERENCE, PIN)
    traces = checked(big.HERE / "trace.json", TRACE)
    results = checked(big.HERE / "results.json", BIG) + checked(small.HERE / "results.json", SMALL)
    need(len(traces) == 15, "trace count")
    items = {}
    for key, win, review in zip(KEYS, windows, results, strict=True):
        s, n, _ = key
        records.same(list(key), win["key"], "reference case")
        records.same([s, n], [review["seed"], review["n"]], "review case")
        trace, = [t for t in traces if (t["seed"], t["n"]) == (s, n)]
        items[key] = win["blocks"], review, trace
    return items, dict(zip(small.CASES, locked_lines(), strict=True))


def rerun(key, path):
    """Observe live return codes, counts and abnormal stops without modifying locked code."""
    s, n, w = key
    p = records.identity(key)
    j = journal.Journal(path, p, records.hash_of(p), "run", journal.Meter())
    starts, counts, status, abnormal, lps = [], [], Counter(), [], []
    stream = trial.stream
    previous = sys.getprofile()

    def observe(frame, event, answer):
        if previous is not None:
            previous(frame, event, answer)
        if event != "return" or answer is None:
            return
        fn = frame.f_code
        if fn is stream.build_block.__code__:
            starts.append(answer[0]["offset"])
        elif fn is stream.model.solve.__code__:
            counts.append(verify_response(frame.f_locals["data"], answer))
        elif fn is stream.model.minimize.__code__:
            status[f"{int(answer.status)}: {answer.message}".strip()] += 1
            if not answer.success:
                k = len(counts)
                mode = "v0" if k < n//w else ("pooled", "free")[(k-n//w) % 2]
                abnormal.append(dict(mode=mode, start=starts[-1], status=int(answer.status),
                                     iterations=int(answer.nit), finite=all(map(math.isfinite, answer.x))))
        elif fn is master.linprog.__code__:
            need(answer.status == 0 and answer.success, "local LP status")
            lps.append(int(answer.status))

    sys.setprofile(observe)
    try:
        result = pipeline.advance(j)
    finally:
        sys.setprofile(previous)
    need(starts == list(range(0, n, w))*2 and len(counts) == 3*n//w
         and len(lps) == 2 and sum(status.values()) == len(counts), "call sequence")
    reopened = journal.Journal(path, p, records.hash_of(p), "check", journal.Meter(), j.head)
    records.same(check.verify(reopened), result, "live journal arithmetic")
    rows, _ = records.chain(path, key, j.head)
    return rows, dict(seed=s, n=n, head=j.head, reads=len(starts), calls=len(counts), lp=len(lps),
                      min_variables=min(counts), lbfgsb=dict(status), abnormal=abnormal)


def compare_case(key, source, line, out):
    s, n, w = key
    blocks, review, prior_trace = source
    issues, changes, inputs = out["issues"], out["float_changes"], out["observations"]
    for start, win in zip(range(0, n, w), blocks, strict=True):
        fresh = local(key, start)
        pin = dict(start=start, saved=win["fingerprint"], live=fresh["fingerprint"])
        inputs.append(pin)
        pin["changed"] = compare(win, fresh)
    if key in DEV:
        archived, report = records.archived(key)
        need(report["head"] == prior_trace["head"], "historical anchor")
        with TemporaryDirectory(dir=HERE) as folder:
            live, trace = rerun(key, Path(folder) / "case")
        out.update(saved_sha256=report["head"], live_sha256=trace["head"], trace=trace)
        diff(prior_trace, dict(trace, head=prior_trace["head"]), "trace", changes, issues)
        journals(archived, live, inputs, changes, issues)
        need((trace["head"] == report["head"]) == (archived == live and
             records.hash_of(archived) == records.hash_of(live)), "inconsistent journal digest")
        if trace["head"] != report["head"] and not (changes or any(i["changed"] for i in inputs)):
            issues.append("unexplained head")
        verified = big.scan(live, key)
        summary = live[-1]
    else:
        saved = records.read(line)
        need(encode(saved) == line, "archive encoding")
        ok, old_digest = guarded(key, 1, lambda: audit.validate(saved))
        live, digest = guarded(key, 2, lambda: trial.run(*key))
        checked_ok, check_digest = guarded(key, 1, lambda: audit.validate(live))
        need(ok and checked_ok and old_digest == digest == check_digest, "small certificate")
        out.update(saved_sha256=sha256(line).hexdigest(), live_sha256=sha256(encode(live)).hexdigest())
        diff(saved, live, "final", changes, issues)
        if out["saved_sha256"] != out["live_sha256"] and not changes:
            issues.append("unexplained record encoding or field change")
        verified = small.verify_case(live, key, replay=True, relax=True)
        summary = live
    diff(review, verified, "independent", changes, issues)
    out.update(independent_sha256=records.hash_of(verified), edges=verified["edges"],
               ticks={name: v["ticks"] for name, v in summary["schedules"].items()},
               bounds=summary["bounds"], prefix=summary["prefix"], final=summary["final"])
    out["exact_record"] = out["saved_sha256"] == out["live_sha256"]


def run():
    out = dict(disclaimer=NOTICE, post_hoc=True, ok=False, status="ERROR",
               system=platform.system(), python=platform.python_version(),
               versions={k: version(k) for k in ("numpy", "scipy", "threadpoolctl")},
               windows_sha256_lf=PIN, archive_sha256_lf=ARCHIVE, journal_manifest_lf=big.MANIFEST,
               review_sha256_lf=[SMALL, BIG, TRACE], cases=[])
    try:
        with threadpool_limits(1):
            out["libraries"] = libraries()
            need(all(lib["num_threads"] == 1 for lib in out["libraries"]), "thread count")
            data, lines = locked()
            for key in KEYS:
                case = dict(seed=key[0], n=key[1], block=key[2], issues=[], observations=[], float_changes=[])
                out["cases"].append(case)
                try:
                    compare_case(key, data[key], lines.get(key), case)
                except Exception as exc:
                    case["issues"].append(type(exc).__name__ + ": " + str(exc).replace(str(HERE.parents[1]), "."))
                case["ok"] = not case["issues"]
            need(locked() == (data, lines), "evidence changed during review")
        cases = out["cases"]
        changes = [change for c in cases for change in c["float_changes"]]
        observed = [i for c in cases for i in c["observations"]]
        out.update(ok=len(cases) == 15 and all(c["ok"] for c in cases),
                   exact_records=sum(c.get("exact_record", False) for c in cases),
                   exact_observations=sum(i["live"] == i["saved"] for i in observed),
                   blocks=len(observed), max_ulp=max((d["ulp"] for d in changes), default=0),
                   max_abs_kvnd=max((d["abs_delta"] for d in changes if d["unit"] == "kVND"), default=0.))
        out["status"] = ("DIFFERENT" if not out["ok"] else
                         "EXACT" if out["exact_records"] == 15 and out["exact_observations"] == 78
                         else "EQUIVALENT_DECISIONS")
    except Exception as exc:
        out["error"] = type(exc).__name__ + ": " + str(exc).replace(str(HERE.parents[1]), ".")
    return out
