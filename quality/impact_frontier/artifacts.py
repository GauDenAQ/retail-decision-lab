"""Read-only validation of development inputs and portable evidence."""

import csv
from hashlib import sha256
import io
import json

import numpy as np
from threadpoolctl import threadpool_info, threadpool_limits

from . import NOTICE, SEEDS, TOL, need
from .assess import HERE, ROOT, inspect
from .summary import EXACT, Sweep

DEVELOPMENT = "research/uplift/development.jsonl"
PINNED = {
    "quality/impact_frontier/PROTOCOL.md": "e87acd8f9f09452aceaf9680c2d4dd9e1d628be55df51a57de49330684c51b8b",
    "research/uplift/FREEZE.json": "d608beab19b83e08b88e69623ea0195319b732d078a969bc9e340d411e7f3eb2",
    "docs/impact/solver.js": "acf59b92271df427d2b9ec5a16e811a9be8b154532061b76f389a3018b96b82d",
    "impact/examples.py": "416d68be45407b86bad1a3b91e73d455aba68f0f99757b83954b2fb92ac42256",
    DEVELOPMENT: "7cc0568ce8f5dd399ad8c4b970494de876fa313594acfade7cf354afc9ce2706",
}
OUTPUT = ("frontier.csv", "report.json", "manifest.json")


def lf(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def digest(data):
    return sha256(data).hexdigest()


def pretty(obj):
    return (
        json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False, indent=2)
        + "\n"
    ).encode("utf-8")


def sources():
    for name, h in PINNED.items():
        need(digest(lf(ROOT / name)) == h, "changed input " + name)
    lock = json.loads(lf(ROOT / "research/uplift/FREEZE.json"))
    need(
        lock["development_seeds"] == list(SEEDS)
        and lock["development_sha256_lf"][".jsonl"] == PINNED[DEVELOPMENT],
        "development lock",
    )
    for name, h in lock["source_sha256_lf"].items():
        need(digest(lf(ROOT / name)) == h, "changed source " + name)
    code = {
        p.name: digest(lf(p))
        for p in HERE.iterdir()
        if p.suffix in (".py", ".cjs") and not p.name.startswith("test_")
    }
    return dict(notice=NOTICE, inputs=PINNED, implementation=code)


def collect():
    from impact import examples

    need(tuple(examples.DEVELOPMENT) == SEEDS, "wrong development cohort")
    sweep = Sweep()
    with (
        threadpool_limits(limits=1),
        (ROOT / DEVELOPMENT).open(encoding="utf-8") as records,
    ):
        need(
            all(r["num_threads"] == 1 for r in threadpool_info()),
            "single thread required",
        )
        for seed in SEEDS:
            sweep.consume(*inspect(seed, records))
        need(next(records, None) is None, "extra development rows")
    return sweep.finish()


def tabular(table):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([*table, "notice"])
    for cells in zip(*table.values(), strict=True):
        values = [
            str(int(a)) if isinstance(a, np.integer) else f"{a:.6f}" for a in cells
        ]
        writer.writerow([*values, NOTICE])
    return buf.getvalue().encode("utf-8")


def compare_csv(original, regenerated):
    # Requiring six decimals leaves at most 1e-6 VND of rounding across two runs.
    old = csv.reader(io.StringIO(original.decode("utf-8")))
    cur = csv.reader(io.StringIO(regenerated.decode("utf-8")))
    keys = next(cur)
    need(next(old) == keys, "CSV header")
    for i, (prior, now) in enumerate(zip(old, cur, strict=True), 1):
        for key, x, y in zip(keys, prior, now, strict=True):
            if x == y:
                continue
            exact = (
                "_beats_" in key
                or key.endswith("_among_best")
                or key in ("budget_vnd", "notice")
                or key.endswith(tuple("_" + k for k in EXACT))
            )
            need(not exact and abs(float(x) - float(y)) <= TOL, f"CSV {i} {key}")


def compare_json(original, regenerated, key="report"):
    need(type(original) is type(regenerated), "type " + key)
    if type(original) is dict:
        need(original.keys() == regenerated.keys(), "fields " + key)
        for k, v in original.items():
            compare_json(v, regenerated[k], k)
    elif type(original) is list:
        need(len(original) == len(regenerated), "length " + key)
        for x, y in zip(original, regenerated, strict=True):
            compare_json(x, y, key)
    elif type(original) is float:
        need(abs(original - regenerated) <= TOL, "amount " + key)
    else:
        need(original == regenerated, "value " + key)


def evidence(folder, source, writing):
    for name in OUTPUT:
        path = folder / name
        need(not path.is_symlink(), "symlink " + name)
        if writing:
            need(not path.exists(), "refusing to overwrite " + name)
        else:
            need(path.is_file(), "missing evidence " + name)
    if writing:
        return None
    saved = {name: lf(folder / name) for name in OUTPUT}
    hashes = {name: digest(saved[name]) for name in OUTPUT[:2]}
    need(
        saved["manifest.json"] == pretty(dict(source, outputs=hashes)),
        "artifact manifest",
    )
    return saved


def execute(*, writing=False):
    before = sources()
    existing = evidence(HERE, before, writing)
    table, report = collect()
    current = {"frontier.csv": tabular(table), "report.json": pretty(report)}
    need(
        before == sources() and existing == evidence(HERE, before, writing),
        "files changed during replay",
    )
    if writing:
        current["manifest.json"] = pretty(
            dict(before, outputs={k: digest(v) for k, v in current.items()})
        )
        for name, data in current.items():
            with (HERE / name).open("xb") as f:
                f.write(data)
        existing = evidence(HERE, before, False)
        need(existing == current, "read-back differs")
    compare_csv(existing["frontier.csv"], current["frontier.csv"])
    compare_json(json.loads(existing["report.json"]), report)
    return dict(
        notice=NOTICE,
        verified=True,
        seeds=report["seeds"],
        effective_limits=report["effective_limits"],
        schedules=report["schedules"],
        js_plans=report["js_plans_checked"],
        exact_lf=all(existing[k] == data for k, data in current.items()),
        manifest_sha256_lf=digest(existing["manifest.json"]),
    )
