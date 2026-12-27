"""Write once or reconcile all saved traces. No network or external file arguments."""
from __future__ import annotations

import csv
import io
import json
import tempfile
import zipfile
from hashlib import sha256
from pathlib import Path

from .certificate import insist, same
from .experiment import DISCLAIMER, LABELS, SEEDS, day, evaluate, paired_days, plan
from .policy import DELTAS
from .report import LEGACY_DIR, summarize
from retail_lab.engine import code_hash, dump

HERE = Path(__file__).resolve().parent
OUT = HERE / "evidence"
PROTOCOL_SHA = "eeecfdfb6cc97def8cce10980a8a12c45aa3ffeab835afce6ded48c73193bdbf"
FILES = ("plans.json", "days.csv", "summary.json", "traces.zip", "manifest.json")
SCRIPTS = ("__init__.py", "__main__.py", "archive.py", "certificate.py", "policy.py",
           "experiment.py", "report.py")


def hash_lf(path):
    return sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def inputs():
    insist(hash_lf(HERE / "PROTOCOL.md") == PROTOCOL_SHA, "changed protocol")
    prior = json.loads((LEGACY_DIR / "summary.json").read_bytes())
    fingerprint = code_hash("P09")
    insist(fingerprint == prior["source_hash"], "P09 version mismatch")
    insist(prior["scripts"]["trace.py"] == hash_lf(LEGACY_DIR / "trace.py"), "old replay code")
    return dict(protocol_sha256=PROTOCOL_SHA, source_hash=fingerprint,
                scripts={p: hash_lf(HERE / p) for p in SCRIPTS},
                previous={k: hash_lf(LEGACY_DIR / k) for k in ("days.csv", "summary.json", "trace.py")})


def member(delta, seed, label):
    return f"{delta}/{seed}/{label}.json"


def encode_json(obj):
    return (json.dumps(obj, allow_nan=False, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def encode_csv(rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def strict_envelope(raw):
    insist(len(raw) < 256_000, "oversized trace")
    record = json.loads(raw)
    insist(dump(record) == raw, "noncanonical trace")
    return record


def check_file(folder, name, expected):
    data = (folder / name).read_bytes().replace(b"\r\n", b"\n")
    insist(data == expected, name + " mismatch")


def panel(folder, *, writing=False):
    provenance = inputs()
    if not writing:
        insist({f.name for f in folder.iterdir()} == set(FILES), "wrong file set")
    plans = plan()
    plan_blob = encode_json(plans)
    if not writing:
        check_file(folder, "plans.json", plan_blob)
    untouched = dump(plans)
    rows = []
    content = sha256()
    expected_names = [member(d, i, k) for i in SEEDS for d in DELTAS for k in LABELS]
    with zipfile.ZipFile(folder / "traces.zip", "x" if writing else "r",
                         compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        if not writing:
            same(z.namelist(), expected_names, "missing, repeated or reordered trace")
            insist(all(0 < info.file_size < 256_000 for info in z.infolist()), "trace sizes")
        for seed in SEEDS:
            for delta, (data, draws) in paired_days(seed).items():
                for label in LABELS:
                    shifts = plans["policies"][label]["shifts"]
                    name = member(delta, seed, label)
                    saved = None if writing else strict_envelope(z.read(name))
                    row, evidence = evaluate(data, draws, shifts, seed, delta, label, saved)
                    raw = dump(evidence)
                    if writing:
                        entry = zipfile.ZipInfo(name, date_time=(2000, 1, 1, 0, 0, 0))
                        entry.create_system = 3
                        z.writestr(entry, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
                    content.update(name.encode("ascii") + b"\0" + sha256(raw).digest())
                    rows.append(row)
    insist(dump(plans) == untouched, "mutated shifts")
    same(inputs(), provenance, "changed source during measurement")
    rows.sort(key=lambda r: (r["delta"], r["seed"], LABELS.index(r["policy"])))
    summary = summarize(rows)
    texts = {"plans.json": plan_blob, "days.csv": encode_csv(rows), "summary.json": encode_json(summary)}
    manifest = dict(notice=DISCLAIMER, schema="roster_balance/1", **provenance,
                    seeds=list(SEEDS), deltas=list(DELTAS), policies=list(LABELS),
                    traces=len(rows), members_sha256=content.hexdigest(),
                    text_sha256_lf={k: sha256(v).hexdigest() for k, v in texts.items()})
    texts["manifest.json"] = encode_json(manifest)
    for name, payload in texts.items():
        if writing:
            with (folder / name).open("xb") as stream:
                stream.write(payload)
        check_file(folder, name, payload)
    return summary


def record():
    insist(not OUT.exists(), "evidence exists, use --check")
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        stage = Path(tmp) / "evidence"
        stage.mkdir()
        summary = panel(stage, writing=True)
        same(panel(stage), summary, "read-back mismatch")
        insist(not OUT.exists(), "destination in use")
        stage.rename(OUT)
    return summary


def one(seed, delta, label, *, full=False):
    insist(label in LABELS, "unknown policy")
    source = inputs()
    manifest = json.loads((OUT / "manifest.json").read_bytes())
    same({k: manifest[k] for k in source}, source, "source drift")
    for name in ("plans.json", "days.csv"):
        insist(hash_lf(OUT / name) == manifest["text_sha256_lf"][name], "file hash")
    plans = plan()
    check_file(OUT, "plans.json", encode_json(plans))
    data, draws = day(seed, delta)
    shifts = plans["policies"][label]["shifts"]
    name = member(delta, seed, label)
    with zipfile.ZipFile(OUT / "traces.zip") as z:
        insist(z.namelist().count(name) == 1 and z.getinfo(name).file_size < 256_000, "trace file")
        saved = strict_envelope(z.read(name))
    row, envelope = evaluate(data, draws, shifts, seed, delta, label, saved)
    with (OUT / "days.csv").open(encoding="utf-8", newline="") as stream:
        matches = [r for r in csv.DictReader(stream)
                   if (r["seed"], r["delta"], r["policy"]) == (str(seed), str(delta), label)]
    same(matches, [{k: str(v) for k, v in row.items()}], "saved day")
    return dict(row, **({"trace": envelope["trace"], "shifts": shifts} if full else {}))
