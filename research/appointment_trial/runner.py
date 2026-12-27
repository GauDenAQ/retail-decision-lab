"""Two separate invocations. The second phase cannot start without the first-phase seal."""

from pathlib import Path

from . import COUNT, archive, cases, journal
from .registry import environment, need, one_thread, same, source_check, valid_hash


def _progress(phase, count, size):
    if count == size or count % 32 == 0:
        print(f"{phase} {count}/{size}", flush=True)


def _capture(store, kind, i, operation, *args):
    try:
        result = operation(*args)
    except Exception as error:
        # Retain ordinary technical failures. KeyboardInterrupt or a power cut does not
        # turn an uncommitted partial calculation into a second observation.
        bottom = error.__traceback__
        while bottom.tb_next is not None:
            bottom = bottom.tb_next
        code = bottom.tb_frame.f_code
        diagnostic = dict(stage=kind, index=i, error=type(error).__name__,
                          file=Path(code.co_filename).name, function=code.co_name, line=bottom.tb_lineno)
        if isinstance(error, cases.solver.SolverFailure):
            diagnostic["solver"] = error.detail
        store.append(journal.FAILED, i, diagnostic)
        raise
    store.append(kind, i, result)
    return result


def _checkpoint(reg, env):
    source_check(reg.c)
    same(environment(), env, "Môi trường tính toán thay đổi")


def _recover(store, reg, seeds, plans, sealed):
    commitments = []
    for i in range(plans):
        saved = store.load(journal.PLAN, i)
        commitments.append(cases.check_plan(saved, i, seeds[i]))
    if sealed:
        same(store.load(journal.SEAL, 0), reg.seal(commitments), "Sổ chưa khớp dấu B")
    return commitments


def run(reg, out, *, resume=False, plan_only=False, seal=None, limit=COUNT, progress=_progress):
    sources = source_check(reg.c)
    seeds = reg.seeds()
    n = len(seeds)
    need(type(limit) is int and 1 <= limit <= COUNT, "Giới hạn số ca không hợp lệ")
    need((plan_only and seal is None) or (not plan_only and resume and valid_hash(seal)),
         "Cần --plan-only hoặc --resume --seal B")
    with one_thread() as env:
        meta = dict(**reg.header(), sources=sources, environment=env)
        with journal.session(out, resume, meta) as store:
            plans, sealed, scored = store.progress(n)
            keys = _recover(store, reg, seeds, plans, sealed)
            if plan_only:
                need(scored == 0, "Đã sang pha chấm")
                for i in range(plans, min(n, plans + limit)):
                    result = _capture(store, journal.PLAN, i, cases.decision, i, seeds[i])
                    keys.append(result["commitment"])
                    progress("plan", i + 1, n)
                    if (i + 1) % 32 == 0:
                        _checkpoint(reg, env)
                _checkpoint(reg, env)
                if len(keys) < n:
                    return 3, dict(stage="planning", completed=len(keys))
                same(_recover(store, reg, seeds, n, sealed), keys, "Đọc lại cam kết không khớp")
                final = reg.seal(keys)
                if not sealed:
                    store.append(journal.SEAL, 0, final)
                same(store.load(journal.SEAL, 0), final, "Dấu B sau ghi không khớp")
                return 3, dict(stage="sealed", completed=n, seal=final)
            need(sealed and reg.seal(keys) == seal, "Chưa đóng đủ lựa chọn hoặc sai dấu B")
            last = min(n, scored + limit)
            for i in range(scored, last):
                saved = store.load(journal.PLAN, i)
                same(saved["commitment"], keys[i], "Đổi lịch sau chốt")
                _capture(store, journal.SCORED, i, cases.grade, saved, i, seeds[i])
                progress("audit", i + 1, n)
                if (i + 1) % 32 == 0:
                    _checkpoint(reg, env)
            _checkpoint(reg, env)
            if last != n:
                return 3, dict(stage="grading", completed=last)
            summary = archive.pack(out, store, reg, env, seal)
            return 0, dict(stage="complete", completed=n, seal=seal, primary=summary["primary"])


def verify(path, h, c, seal):
    with one_thread():
        return archive.inspect_archive(path, (h, c, seal), progress=_progress)
