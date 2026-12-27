"""Read-only replay of the published P10 confirmation in this checkout."""

from hashlib import sha256
import json
import math
from pathlib import Path
import platform
import sys

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / "research" / "uplift"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
FREEZE = "d608beab19b83e08b88e69623ea0195319b732d078a969bc9e340d411e7f3eb2"
SOURCE = "c758fb244ba42ef99b2319b8606609807dc16c94dd7b2118950869e374e179e0"
PLAN = "772a099fe3dcf7ea5b550488a7dc7a293d34aeaeb132af2b3668cd0d9b6bcbb2"
OUTPUTS = {
    ".json": "a38fd3796dfb4814b06708a467700c5d7f6aeb12acf1c270b4a1e46195e5195c",
    ".jsonl": "e328162284bfee082376c631a3daa356889f4599923eafa91877bd7686191eca",
    ".csv": "2e7352e50a7cf7d373f4991f29440161d1414953ddd67aa630bee5c8be833742",
}
FIELDS = ("conditional_sd_of_mean_k", "standardized_error")
LIMIT = 1e-12


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def lf(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def pretty(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False,
                       indent=2) + "\n").encode("utf-8")


def references():
    """Verify all locked inputs before importing any estimator, and again on exit."""
    raw = lf(STUDY / "FREEZE.json")
    require(digest(raw) == FREEZE, "FREEZE.json")
    lock = json.loads(raw)
    paths = lock["source_sha256_lf"]
    require(len(paths) == 25 and digest(canonical(paths)) == SOURCE, "source manifest")
    require(lock["notice"] == NOTICE and lock["n"] == 100, "scope")
    for name, h in paths.items():
        require(digest(lf(ROOT / name)) == h, name)
    listed = {ROOT / p for p in paths if p.startswith("research/uplift/") and p.endswith(".py")}
    require(listed == set(STUDY.glob("*.py")), "unexpected study modules")
    for ext, h in lock["development_sha256_lf"].items():
        require(digest(lf(STUDY / ("development" + ext))) == h, "development" + ext)
    raw = (STUDY / "confirmation_seeds.json").read_bytes()
    require(digest(raw) == PLAN == lock["plan_sha256"], "published plan bytes")
    seeds = json.loads(raw)
    require(type(seeds) is list and len(seeds) == 100
            and all(type(s) is int and 0 < s < 2**32 for s in seeds)
            and len(set(seeds)) == 100 and set(seeds).isdisjoint(lock["development_seeds"]),
            "published cohort")
    files = {}
    for ext, h in OUTPUTS.items():
        files[ext] = lf(STUDY / ("confirmation" + ext))
        require(digest(files[ext]) == h, "reference confirmation" + ext)
    return tuple(seeds), files


def check_modules():
    """Do not run against a module loaded from another worktree."""
    for name in ("src.retail_lab.world", "projects.P10.learning", "research.uplift.api",
                 "research.uplift.analysis", "research.uplift.allocate", "research.uplift.learn",
                 "research.uplift.moments", "research.uplift.simulate", "research.uplift.schema",
                 "research.uplift.off_policy", "research.uplift.score", "research.uplift.verify"):
        path = ROOT.joinpath(*name.split(".")).with_suffix(".py")
        require(Path(sys.modules[name].__file__).resolve() == path, "wrong checkout: " + name)


def compare_summary(reference, replayed):
    """Only the two named regenerated floats may differ. Stored bytes stay pinned."""
    original, fresh = json.loads(reference), json.loads(replayed)
    require(pretty(original) == reference and pretty(fresh) == replayed, "summary serialization")
    prior = original["environments"]["future"]["moment_check"]
    now = fresh["environments"]["future"]["moment_check"]
    changes = []
    for field in FIELDS:
        label = "environments.future.moment_check." + field
        a, b = prior[field], now[field]
        require(type(a) is float and type(b) is float and math.isfinite(a) and math.isfinite(b),
                label + " requires finite floats")
        if a != b:
            delta = abs(a - b)
            require(delta <= LIMIT, label + " exceeds 1e-12")
            changes.append(dict(path=label, reference=a, replay=b, absolute_delta=delta))
            now[field] = a
    # Reserialize with the same encoder. This rejects even 1 versus 1.0, a
    # different sign on zero or any last-bit drift in an unlisted field.
    require(pretty(fresh) == reference, "confirmation.json outside allowed fields")
    return changes


def compare_outputs(reference, fresh):
    require(reference.keys() == fresh.keys() == OUTPUTS.keys(), "artifact set")
    for ext in (".jsonl", ".csv"):
        require(fresh[ext] == reference[ext], "replayed confirmation" + ext)
    return compare_summary(reference[".json"], fresh[".json"])


def regenerate(seeds):
    from threadpoolctl import threadpool_info, threadpool_limits
    from research.uplift import analysis, api

    check_modules()
    with threadpool_limits(limits=1):
        require(all(item["num_threads"] == 1 for item in threadpool_info()), "thread limit")
        records = []
        for seed in seeds:
            row = api._experiment(seed)
            require(type(row["seed"]) is int and row["seed"] == seed, "record order")
            records.append(row)
        fresh = {
            ".jsonl": b"".join(canonical(row) + b"\n" for row in records),
            ".csv": analysis.tabular(records).encode("utf-8"),
        }
        summary = analysis.summarize(records, "confirmation", seeds)
        summary.update(source_sha256=SOURCE, plan_sha256=PLAN,
                       outputs={key: digest(raw) for key, raw in fresh.items()})
        fresh[".json"] = pretty(summary)
    check_modules()
    return fresh


def check():
    seeds, reference = references()
    fresh = regenerate(seeds)
    require(references() == (seeds, reference), "changed during replay")
    changes = compare_outputs(reference, fresh)
    return dict(notice=NOTICE, verified=True, python=platform.python_version(),
                platform=platform.system(), n=len(seeds), source_sha256=SOURCE,
                reference_sha256_lf=OUTPUTS, replay_sha256_lf={k: digest(v) for k, v in fresh.items()},
                byte_identical=not changes, differences=changes,
                status="exact" if not changes else "two_fields_policy",
                message=("Khớp từng byte sau chuẩn hóa LF." if not changes else
                         "JSONL và CSV khớp tuyệt đối. JSON khác ở các trường phụ đã liệt kê."))


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        require(list(sys.argv[1:] if argv is None else argv) == ["--check"],
                "python -m quality.impact.replay --check")
        result = check()
    except (OSError, ImportError, TypeError, KeyError, ValueError, RuntimeError, ArithmeticError,
            IndexError, AttributeError, AssertionError) as exc:
        result = dict(notice=NOTICE, verified=False, error=type(exc).__name__,
                      message=str(exc)[:200] if type(exc) is ValueError else "Không thể kiểm chứng.")
    print(json.dumps(result, allow_nan=False, ensure_ascii=False))
    return 0 if result["verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
