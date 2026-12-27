"""Optional linkage to the original run directories, also distributed as portfolio-100.zip, without executing their code."""

from hashlib import sha256

from .records import CORE, EXT, NOTICE, digest, fields, file_bytes, match, need, read
from .scores import manifest, run_id


def _hash_input(path):
    need(path.is_file() and not path.is_symlink(), "Thiếu input.json")
    h = sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _one(folder, seed, model, version, plan, record):
    p = model["project"]
    label = f"runs · {p}/{seed}"
    methods = model["methods"]
    meta = read(folder / "run_manifest.json")
    manifest(meta, model, version, seed, plan)
    command = file_bytes(folder / "command.log")
    match(command.decode("utf-8").replace("\r\n", "\n"), " ".join(meta["command"]) + "\nexit=0", label)
    match(file_bytes(folder / "integrity.sha256").decode("ascii"),
          digest(file_bytes(folder / "run_manifest.json") + b"\n" + command), label + " · toàn vẹn")
    match(_hash_input(folder / "input.json"), meta["data_hash"], label + " · dấu dữ liệu")
    for name in ("config", "metrics", "validator", "test_report"):
        match(digest(file_bytes(folder / (name + ".json"))), meta[name + "_hash"], f"{label} · {name}")
    fields(read(folder / "config.json"), label, n=model["n"], profile="standard")
    fields(read(folder / "test_report.json"), label, passed=True)
    match(read(folder / "validator.json"), dict(violations=0, issues={k: [] for k in methods}),
          label + " · khả thi lưu sẵn")
    metrics = read(folder / "metrics.json")
    if p in EXT:
        match(dict(metrics, meta=meta), record, label + " · lệch sổ mở rộng")
    else:
        fields(meta, label, data_hash=record["input_hash"], decisions=record["decision_hashes"],
               timing_s=record["timing"], wall_s=record["wall_s"])
        fields(meta["resources"], label, process_peak_MiB=record["peak_MiB"])
        scores = record["scores"]
        d = scores["solve"] - scores["baseline"]
        fields(metrics, label, project=p, title=model["title"], kpi=model["kpi"], unit=model["unit"],
               methods=record["details"], violations=0, disclaimer=NOTICE, delta=d,
               delta_pct=100 * d / scores["baseline"] if scores["baseline"] > 0 else None)
    for name in methods:
        path = folder / (name + ".json")
        match(digest(file_bytes(path)), meta["decisions"][name], f"{label} · dấu quyết định {name}")
        choice = read(path)
        fields(metrics["methods"][name], label + " · " + name,
               **{k: choice.get(k) for k in ("status", "objective", "gap", "bound")})


def check(runs, model, version, plan, group):
    """Only open the exact, already-published series. Do not discover or select a later run."""
    p = model["project"]
    run_id(group["evidence"], p)
    root = runs.resolve(strict=True)
    folder = root / group["evidence"]
    need(folder.resolve(strict=True).parent == root and not folder.is_symlink(), f"{p} · thư mục lượt")
    series = read(folder / "series.json")
    expected = dict(group)
    if p in CORE:
        del expected["evidence"]
        expected["runs"] = [{k: v for k, v in q.items() if k not in ("details", "decision_hashes")}
                            for q in group["runs"]]
    match(series, expected, f"{p} · series.json")
    for seed, r in zip(group["seeds"], group["runs"]):
        sub = folder / str(seed) / p
        need(sub.resolve(strict=True) == sub, f"{p}/{seed} · thư mục hạt")
        _one(sub, seed, model, version, plan, r)
    return len(group["runs"]) * len(model["methods"])
