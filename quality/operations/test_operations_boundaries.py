"""RDL-60. Distinguish real API retries from injected in-process faults."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from unittest.mock import patch

import lab  # noqa: F401
import pytest

from commercial.operations import api, gate, source

from .review import fingerprint, reconcile
from .test_operations_faults import command, stop


@pytest.mark.parametrize("calendar", ("night", "studio"))
@pytest.mark.parametrize("fault", ("return_flags", "history"))
def test_detect_mismatched_generated_context(calendar, fault):
    """First generation disagrees with the trusted replay outside the three tables."""
    generate = gate.generate
    injections = []

    def different_once(request):
        batch, history, flags = generate(request)
        if not injections:
            if fault == "return_flags":
                # These flags are unobserved in the original service ledger. Other
                # policies can get to the affected cases and their scores change.
                waiting = {
                    v["id"] for v in batch["visits"] if v["attempt"] == 0 and v["worker"] is None
                }
                changed = tuple(value and i not in waiting for i, value in enumerate(flags))
                injections.append(sum(flags) - sum(changed))
                flags = changed
            else:
                history[0][0] += 0.001
                injections.append(1)
        return batch, history, flags

    with patch.object(gate, "generate", different_once):
        code, report = command("compare", "--calendar=" + calendar)
    assert len(injections) == 1 and injections[0] > 0
    stop(code, report, fault)


@pytest.mark.parametrize("calendar", ("night", "studio"))
def test_capacity_must_not_rewrite_accepted_deadlines(calendar):
    capacity = gate.capacity
    injections = []

    def drift(normal):
        result = capacity(normal)
        waiting = {v["id"] for v in normal["visits"] if v["attempt"] == 0 and v["worker"] is None}
        for job in normal["jobs"]:
            relaxed = min(600, job["release"] + 180)
            if job["id"] in waiting and relaxed != job["due"]:
                job["due"] = relaxed
                injections.append(True)
        return result

    with patch.object(gate, "capacity", drift):
        code, report = command("compare", "--calendar=" + calendar)
    assert injections
    stop(code, report, "capacity_deadlines")


@pytest.mark.parametrize("calendar", ("night", "studio"))
@pytest.mark.parametrize("fault", ("accepted_job", "roster", "ledger", "actions"))
def test_detect_late_write_to_verified_objects(calendar, fault):
    """Simulate a reconciliation routine modifying an argument before returning."""
    original = api.check_actions
    injections = []

    def drift(jobs, people, visits, actions, method):
        result = original(jobs, people, visits, actions, method)
        if method == "candidate":
            injections.append(True)
            if fault == "accepted_job":
                jobs[0]["due"] += 1
            elif fault == "roster":
                people[0]["skill"] = 1
            elif fault == "ledger":
                visits.reverse()
            else:
                actions.clear()
        return result

    with patch.object(api, "check_actions", drift):
        code, report = command("compare", "--calendar=" + calendar)
    assert injections == [True]
    stop(code, report, fault)


@pytest.mark.parametrize("calendar", ("night", "studio"))
def test_late_mutation_during_metric_audit(calendar):
    """Simulate an accidental assignment at the end of the KPI checker."""
    original = api.audit
    injections = []

    def drift(jobs, people, visits, flags, stats, method, calendar):
        result = original(jobs, people, visits, flags, stats, method, calendar)
        if method == "candidate":
            stats["on_time"] = 750
            injections.append(True)
        return result

    with patch.object(api, "audit", drift):
        code, report = command("compare", "--calendar=" + calendar)
    assert injections == [True]
    stop(code, report, "auditor_mutated_on_time")


@pytest.mark.parametrize("calendar", ("night", "studio"))
def test_verified_metrics_cannot_change_on_the_way_out(calendar):
    """A scorer holds a stale mutable result. A late write cannot enter the output."""
    measure, check = api.measure, api.check_actions
    refs, injections = [], []
    finished, released = Event(), Event()

    def expose(*args, **kwargs):
        stats = measure(*args, **kwargs)
        refs.append(stats)
        return stats

    def pause(*args, **kwargs):
        result = check(*args, **kwargs)
        if len(refs) == 4:
            finished.set()
            if not released.wait(timeout=20):
                raise TimeoutError
        return result

    def late_writer():
        if not finished.wait(timeout=20):
            raise TimeoutError
        refs[-1]["repeat_done"] = 999
        injections.append(True)
        released.set()

    with (
        patch.object(api, "measure", expose),
        patch.object(api, "check_actions", pause),
        ThreadPoolExecutor(max_workers=1) as pool,
    ):
        stale_write = pool.submit(late_writer)
        code, report = command("compare", "--calendar=" + calendar)
        stale_write.result(timeout=25)
    assert injections == [True]
    if code == 0:
        # A detached snapshot is also safe. Check every metric, not just this key.
        assert report["methods"]["candidate"]["repeat_done"] != 999
        reconcile(source.Request(calendar=calendar), code, report)
    else:
        stop(code, report, "concurrent_scorer_write")


def test_no_pending_partial_result_when_dispatch_is_retried():
    """Fault injection only on the first attempt. Second attempt is unmodified."""
    dispatch = api.dispatch
    calls = []

    def fail_once(data, reveal, calendar, method):
        calls.append(method)
        if method == "candidate" and calls.count("candidate") == 1:
            data["jobs"].clear()
            raise RuntimeError("P09_PRIVATE_TEST")
        return dispatch(data, reveal, calendar, method)

    with patch.object(api, "dispatch", fail_once):
        stop(*command("compare"), "interrupted")
        code, response = command("compare")
    assert calls == ["baseline", "reference", "adaptive_edf", "candidate"] * 2
    reconcile(source.Request(), code, response)


@pytest.mark.parametrize("calendar", ("night", "studio"))
@pytest.mark.parametrize("scenario", ("base", "shift"))
def test_one_reveal_per_completed_first_visit_in_completion_order(calendar, scenario):
    """Observe calls only. The callback gives no clock, so only order is certified."""
    original = api.dispatch
    observed = []

    def record(data, reveal, calendar, method):
        calls = []

        def observe(i):
            calls.append(i)
            return reveal(i)

        people, visits, actions = original(data, observe, calendar, method)
        ends = {v["id"]: v["end"] for v in visits if not v["attempt"] and v["end"] is not None}
        assert len(calls) == len(ends) and set(calls) == set(ends)
        assert [ends[i] for i in calls] == sorted(ends.values())
        observed.append(method)
        return people, visits, actions

    request = source.Request(calendar=calendar, scenario=scenario)
    with patch.object(api, "dispatch", record):
        result = api.run(request, compare=True)
    assert observed == ["baseline", "reference", "adaptive_edf", "candidate"]
    reconcile(request, 0, result)


@pytest.mark.parametrize("same_request", (False, True))
def test_parallel_calls_and_follow_up_have_independent_outputs(same_request):
    """No injected fault, no patch and no shared stdout capture between callers."""
    first = source.Request()
    other = first if same_request else source.Request(3430, "shift", "studio")
    requests = (first, other)
    ready = Barrier(2, timeout=20)

    def invoke(request):
        ready.wait()
        return api.run(request, compare=True)

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(invoke, requests))
    for request, result in zip(requests, responses, strict=True):
        reconcile(request, 0, result)
    accepted = [fingerprint(result) for result in responses]
    responses[0]["request"]["seed"] = 1
    responses[0]["quality"]["errors"]["fake"] = True
    responses[0]["load"]["subsets"][0]["skills"].clear()
    responses[0]["methods"]["candidate"].clear()
    assert fingerprint(responses[1]) == accepted[1]
    assert fingerprint(api.run(first, compare=True)) == accepted[0]
