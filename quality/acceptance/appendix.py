"""Independent checks of the load experiments behind the historical acceptance report."""
from .records import NOTICE, digest, fields, finite, lf, match, need, read

# Retain the original publication snapshot. These two supporting artifacts are
# checked separately so --json can tell the two scopes apart.
FILES = {
    "reports/loads.json": "697cf21cd05eb68230bcb3aee58dc8ac77c5ba0abb68fc73f45d75082268926f",
    "reports/time_limit.json": "cc0f3bdb6eb52c544f334fc0df3fb9ecc848483819b1b36fa9f0085bbd26394a",
}
ACCEPTED = ("OPTIMAL", "FEASIBLE", "TIME_LIMIT_FEASIBLE")


def solved(metrics, name):
    fields(metrics, name, violations=0)
    result = metrics["methods"]["solve"]
    need(result["status"] in ACCEPTED, f"{name} · status")
    need(finite(result["kpi"]), f"{name} · kpi")
    return result["kpi"]


def verify(root, freeze):
    loads = read(root / "reports/loads.json")
    names = ("P01", "P02", "P03", "P04")
    fields(loads, "loads", notice=NOTICE, state="VERIFIED",
           freeze={p: freeze[p] for p in names})
    expected = [(p, profile) for profile in ("small", "standard", "stress") for p in names]
    match([(r["project"], r["profile"]) for r in loads["runs"]], expected, "loads · scope")
    for r in loads["runs"]:
        key = f"loads · {r['project']} · {r['profile']}"
        fields(r, key, seed=42)
        solved(r, key)
    base = loads["runs"][-1]

    trials = read(root / "reports/time_limit.json")
    fields(trials, "time_limit", disclaimer=NOTICE)
    match([x["config"]["seconds"] for x in trials["runs"]], [4.0, 30], "time_limit · scope")
    values = []
    for trial in trials["runs"]:
        fields(trial["manifest"], "time_limit", state="VERIFIED", exit_code=0, project="P04",
               seed=42, profile="stress", n=base["n"], data_hash=base["input_hash"],
               code_hash=freeze["P04"])
        fields(trial["metrics"], "time_limit", project="P04", disclaimer=NOTICE)
        values.append(solved(trial["metrics"], "time_limit"))
    match(values[1] - values[0], trials["delta_k"], "time_limit · delta_k")
    for name, pin in FILES.items():
        match(digest(lf(root / name)), pin, f"{name} · khác bản lưu")
    return dict(loads=len(expected), time_limits=len(values), files_checked=len(FILES))
