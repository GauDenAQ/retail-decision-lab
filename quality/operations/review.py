"""Run from the repository root. In-memory CLI matrix and independent checks, no file inputs."""
from __future__ import annotations

from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import asdict
from hashlib import sha256
from io import StringIO
import json
from unittest.mock import patch

import lab  # noqa: F401
from commercial.operations import api, cli, source

from .oracle import NOTICE, POLICIES, normalize, percent, schedule, score, supply


def fingerprint(data):
    # Compare in memory only. Distinguish 0 from False, integers from floats and missing fields.
    wire = json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":")).encode("utf-8")
    return sha256(wire).digest()


def same(actual, expected, label):
    if fingerprint(actual) != fingerprint(expected):
        raise AssertionError(label)


def request_args(req):
    return ["compare", "--seed", str(req.seed), "--scenario="+req.scenario,
            "--fixture", req.fixture, "--calendar="+req.calendar]


def invoke(req):
    out, err = StringIO(), StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main(request_args(req))
    same(err.getvalue(), "", "unexpected diagnostic stream")
    return code, json.loads(out.getvalue())


def monitor(req):
    """Call through unchanged, retaining only in-memory fingerprints of dispatcher results."""
    original = api.dispatch
    observations = {}

    def tap(data, reveal, calendar, method):
        before = fingerprint(data)
        result = original(data, reveal, calendar, method)
        if method in observations or before != fingerprint(data):
            raise AssertionError("schedule inputs changed or duplicate decision")
        observations[method] = (before, fingerprint(result))
        return result

    with patch.object(api, "dispatch", tap):
        code, report = invoke(req)
    return code, report, observations


def reconcile(req, code, payload, observations=None):
    """Generate our own batch for the request. Never use CLI metrics to infer a schedule."""
    dirty, clean = req.fixture == "dirty", req.fixture == "clean"
    same(code, 0 if clean else 1, "exit")
    same(payload["status"], "READY" if clean else "BLOCK_DATA" if dirty else "BLOCK_LOAD", "status")
    same(payload["disclaimer"], NOTICE, "notice")
    same(payload["request"], asdict(req), "request")
    fields = {"status", "disclaimer", "request", "quality", "load"}
    if clean:
        fields.update(("matched_studio", "matched_baseline", "methods"))
    same(sorted(payload), sorted(fields), "public keys")
    if observations is not None:
        same(sorted(observations), sorted(POLICIES) if clean else [], "dispatch methods")
    if dirty:
        same(payload["load"], None, "must block before capacity")
        errors = payload["quality"]["errors"]
        expected = {"header.source_mismatch", "header.jobs_count", "jobs.timestamp",
                    "jobs.duplicate", "staff.shift", "visits.partial", "visits.overlap",
                    "visits.duplicate", "jobs.no_initial"}
        if not expected.issubset(errors):
            raise AssertionError("missing data diagnostics")
        # Damage can target the same case twice. If the first attempt is itself
        # incomplete, a retry has no valid parent from which to compute the delay.
        batch, _, _ = source.generate(req)
        initial = [v for v in batch["visits"] if v["attempt"] == 0 and v["id"] > 8
                   and v["start"] is not None and v["worker"] >= 3]
        repair = [v for v in batch["visits"] if v["attempt"] == 1 and v["id"] > 8]
        broken = initial[2]["id"]
        cause = "visits.rework_chain" if repair[0]["id"] == broken else "visits.rework_ready"
        if cause not in errors or (repair[1]["id"] != broken and "visits.missing_rework" not in errors):
            raise AssertionError("unexplained rework defect")
        return {}
    batch, history, flags = source.generate(req)
    jobs, staff, ledger = normalize(batch)
    n = {"jobs": 750, "visits": len(ledger), "staff": 68 if clean else 34}
    same(payload["quality"], dict(rows=n, errors={}, affected=dict.fromkeys(["header", *n], 0)),
         "row sizes and errors")
    load = supply(jobs, staff)
    same(payload["load"], load, "all hours and subsets")
    same(load["insufficient"], not clean, "capacity decision")
    if not clean:
        return {}
    same(payload["matched_studio"], req.calendar == "studio", "studio control")
    same(payload["matched_baseline"], True, "baseline control")
    expected, counts = {}, Counter()
    data = dict(jobs=jobs, staff=[p["skill"] for p in staff], history=history,
                rework_delay=12, long_wait=120)
    for method in POLICIES:
        persons, log, actions = schedule(jobs, data["staff"], history, flags, req.calendar, method)
        if observations is not None:
            if observations[method] != (fingerprint(data), fingerprint((persons, log, actions))):
                raise AssertionError("dispatch input, roster, visits or actions: "+method)
        if method == "baseline":
            same(persons, staff, "baseline roster")
            same(log, sorted(ledger, key=lambda v: (v["id"], v["attempt"])), "baseline visits")
        expected[method] = score(jobs, log)
        m = expected[method]
        m["delta_cases"] = m["on_time"]-expected["baseline"]["on_time"]
        m["delta_pp"] = percent(m["delta_cases"], 750)
        same(payload["methods"][method], m, "KPI "+method)
        counts.update(methods=1, comparisons=len(m), actions=len(actions),
                      cross_midnight=sum(v["start"] is not None and v["start"] < 240 < v["end"]
                                         for v in log),
                      retry_after_close=sum(v["attempt"] == 1 and v["ready"] > 600 for v in log),
                      exact_due=m["on_time"]-m["strict"],
                      backlog=m["backlog"], pending_retries=m["repeat_pending"])
    same(payload["methods"], expected, "method names")
    return counts


def main():
    if not __debug__:
        raise RuntimeError("Run without Python optimization")
    total = Counter()
    for seed in range(3401, 3431):
        for scenario in ("base", "shift"):
            for calendar in ("night", "studio"):
                for fixture in ("clean", "dirty", "overload"):
                    req = source.Request(seed, scenario, calendar, fixture)
                    code, response, observed = monitor(req)
                    try:
                        total.update(reconcile(req, code, response, observed))
                    except Exception:
                        print(json.dumps(dict(disclaimer=NOTICE, failed_request=asdict(req)),
                                         ensure_ascii=False))
                        raise
                    total[response["status"]] += 1
    print(json.dumps(dict(disclaimer=NOTICE, checks=dict(total)), ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
