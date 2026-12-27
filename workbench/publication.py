"""Rebuild the public dataset and a self-contained decision archive from verified runs.

The ZIP is never extracted. Archive entries are generated from the preregistered plan,
and the local checksums are the anchor when reviewing a downloaded archive.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
from pathlib import Path
from statistics import fmean, median
from zipfile import ZipFile, ZIP_STORED, ZipInfo
import hashlib

import lab  # noqa: F401
from retail_lab import DISCLAIMER
from .registry import STUDIES, SCENARIOS, ROOT, PRIMARY, canonical, identity, load_plan, digest, HEX
from .runner import read, put, require, atomic, unpack, validate, short
from .statistics import paired, summarize, holm

ARCHIVE = "decisions-1200.zip"
FIELDS = "study scenario seed n baseline reference candidate delta input_hash record_hash file_hash code_hash solve_s audit_s peak_mib".split()
PUBLIC = ROOT / "evidence"
WEB = ROOT / "docs/studio"
VERSION = 1


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        while data := f.read(1048576):
            h.update(data)
    return h.hexdigest()


def tabulate(entries):
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(entries)
    return out.getvalue().encode()


def item(name, row, meta):
    scores = {k: row["methods"][k]["score"] for k in PRIMARY}
    return dict(
        study=name,
        scenario=row["scenario"],
        seed=row["seed"],
        n=row["n"],
        **scores,
        delta=scores["candidate"] - scores["reference"],
        input_hash=row["input_hash"],
        **{k: meta[k] for k in ["record_hash", "file_hash", "code_hash"]},
        **{k: meta["timing"][k] for k in ["solve_s", "audit_s", "peak_mib"]},
    )


def check_record(name, seed, scenario, version, manifest, blob, deep):
    m = json.loads(manifest)
    require(
        (m["study"], m["seed"], m["scenario"], m["code_hash"]) == (name, seed, scenario, version)
        and type(m["seed"]) is int
        and m["exit_code"] == 0
        and m["status"] == "VERIFIED"
        and m["disclaimer"] == DISCLAIMER,
        "Manifest does not match run",
    )
    require(
        all(
            type(m["timing"][k]) in (int, float)
            and math.isfinite(m["timing"][k])
            and m["timing"][k] >= 0
            for k in ("solve_s", "audit_s", "cpu_s", "peak_mib")
        ),
        "Invalid timings",
    )
    require(len(blob) < 8 * 1024**2 and digest(blob) == m["file_hash"], "Record was altered")
    raw, envelope = unpack(blob)
    require(
        digest(raw) == m["record_hash"]
        and envelope["disclaimer"] == DISCLAIMER
        and envelope["study"] == name
        and envelope["code_hash"] == version
        and canonical(envelope) == raw,
        "Inconsistent record",
    )
    r = envelope["record"]
    validate(name, r, seed, scenario, deep)
    return short(r), m


def archive_entry(z, name, content):
    # Fixed file dates avoid changing the archive on a repeated export of the same run.
    z.writestr(ZipInfo(name), content, compress_type=ZIP_STORED)


def take(z, name, limit):
    entry = z.getinfo(name)
    require(
        entry.file_size <= limit and entry.compress_type == ZIP_STORED, "Invalid archive member"
    )
    return z.read(entry)


def check_status(folder, name, seeds, frozen):
    progress = read(folder / "progress.json")
    spec = read(folder / "spec.json")
    n = len(seeds) * len(SCENARIOS)
    require(
        progress["state"] == "VERIFIED" and progress["checked"] == progress["total"] == n,
        "Missing or incomplete run",
    )
    require(
        spec["study"] == name
        and spec["seeds"] == seeds
        and spec["identity"] == frozen
        and spec["scenarios"] == list(SCENARIOS)
        and spec["disclaimer"] == DISCLAIMER,
        "Unexpected run specification",
    )
    return spec["versions"]


def difference(rows):
    def gain(row):
        return row["methods"]["candidate"]["score"] - row["methods"]["reference"]["score"]

    return paired(gain(s) - gain(b) for b, s in zip(rows["base"], rows["shift"], strict=True))


def study_metrics(name, rows, index, code_hash):
    summaries = {s: summarize(r) for s, r in rows.items()}
    require(summaries["base"]["seeds"] == summaries["shift"]["seeds"], "Unmatched pairs")
    require(all(a["violations"] == 0 for a in summaries.values()), "Infeasible decisions")
    metrics = {
        k: [m["timing"][k] for m in index] for k in ("solve_s", "audit_s", "cpu_s", "peak_mib")
    }
    timing = {
        k: dict(mean=fmean(v), median=median(v), max=max(v), sum=sum(v)) for k, v in metrics.items()
    }
    del timing["peak_mib"]["sum"]
    return dict(
        code_hash=code_hash,
        summary=summaries,
        shift_effect=difference(rows),
        timing=timing,
        id=STUDIES[name][0],
        title=STUDIES[name][1],
    )


def collect(root, plan, frozen, archive, *, packaging, deep=True):
    entries = []
    stats = {}
    rows_out = {}
    versions = {}
    expected = set()
    for name in STUDIES:
        rows = {s: [] for s in SCENARIOS}
        index = []
        folder = root / name
        code_hash = frozen[name]["code_hash"]
        require(identity(name) == frozen[name], "Wrong sources for " + name)
        if packaging:
            versions[name] = check_status(folder, name, plan[name], frozen[name])
        for seed in plan[name]:
            for scenario in SCENARIOS:
                base = f"{name}/records/{seed}/{scenario}/"
                manifest = base + "run_manifest.json"
                payload = base + "record.json.gz"
                expected.update((manifest, payload))
                if packaging:
                    m = (root / manifest).read_bytes()
                    blob = (root / payload).read_bytes()
                else:
                    m = take(archive, manifest, 32768)
                    blob = take(archive, payload, 8 * 1024**2)
                row, meta = check_record(name, seed, scenario, code_hash, m, blob, deep)
                rows[scenario].append(row)
                index.append(meta)
                entries.append(item(name, row, meta))
                if packaging:
                    archive_entry(archive, manifest, m)
                    archive_entry(archive, payload, blob)
        result = study_metrics(name, rows, index, code_hash)
        if packaging:
            original = read(folder / "results.json")
            for field, value in [
                ("rows", rows),
                ("summary", result["summary"]),
                ("shift_effect", result["shift_effect"]),
                ("study", name),
                ("code_hash", code_hash),
                ("disclaimer", DISCLAIMER),
            ]:
                require(canonical(original[field]) == canonical(value), "Inconsistent " + field)
            require(index == read(folder / "index.json"), "Run index drift")
        stats[name] = result
        rows_out[name] = rows
        print(name, len(index), "checked", flush=True)
    require(
        len(archive.namelist()) == len(expected) and set(archive.namelist()) == expected,
        "Missing, duplicate or unexpected members",
    )
    p = holm(
        {k: s["summary"]["base"]["paired"]["reference"]["p_two_sided"] for k, s in stats.items()}
    )
    for name in stats:
        stats[name]["holm_p"] = p[name]
    return stats, entries, rows_out, versions


def fmt(x):
    return "—" if x is None else f"{x:,.3f}".replace(",", " ").replace(".", ",")


def report(data):
    lines = [
        "# Kết quả xác nhận theo cặp",
        "",
        DISCLAIMER,
        "",
        "Mỗi nghiên cứu dùng 100 hạt riêng. Mỗi hạt được chấm trong hai kịch bản. Phép so sánh chính là điểm phương án mới trừ điểm đối chứng chính ở điều kiện cơ sở. Điểm cao hơn tốt hơn. P13 lấy số đối của chi phí. Mỗi hàng dùng đơn vị riêng. Không cộng các hàng.",
        "",
        "[Giao thức](../studies/CONTRACT.md) · [Hạt](confirmation-plan.json) · [Phiên bản mã](freeze.json) · [Từng lần chấm](paired.csv) · [Thống kê đầy đủ](summary.json)",
        "",
        "Khoảng t 95% được tính theo hạt cho từng phép so sánh, chưa điều chỉnh đồng thời. Chỉ p hai phía của sáu phép chính được hiệu chỉnh Holm. Dấu gạch ngang chỉ trường hợp phương sai bằng 0. Dung sai đếm hòa là 10⁻⁸ theo giao thức cấp kho. Tất cả con số đều thuộc mô phỏng. Điểm phản ánh cả các giả định chi phí và hậu quả ngoài kế hoạch. Giá trị kinh doanh thực tế chưa xác minh.",
    ]
    for k in STUDIES:
        row = data["studies"][k]
        base = row["summary"]["base"]
        p = row["holm_p"]
        ph = "—" if p is None else f"{p:.4g}"
        lines += [
            "",
            f"## [{row['id']} · {row['title']}](../studies/{k}/README.md)",
            "",
            f"Đơn vị {base['unit']}. Quy mô đầu vào {base['n']}. Mỗi hạt dùng chung dữ liệu cho các chính sách trong cùng điều kiện. Xem [quy tắc chấm](../studies/{k}/PROTOCOL.md).",
            "",
            "| Kịch bản | So với | Điểm mới | Điểm đối chứng | Chênh TB | Khoảng 95% | Độ lệch chuẩn | Trung vị | P10 | Min | Max | Thắng / hòa / thua |",
            "|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|",
        ]
        for s in SCENARIOS:
            a = row["summary"][s]
            for method in ["reference", "baseline"] + sorted(
                set(a["paired"]) - {"reference", "baseline"}
            ):
                d = a["paired"][method]
                interval = " – ".join(map(fmt, d["ci95"])) if d["ci95"] else "—"
                values = (
                    [
                        "Cơ sở" if s == "base" else "Thay đổi",
                        method,
                        fmt(a["means"]["candidate"]["score"]),
                        fmt(a["means"][method]["score"]),
                        fmt(d["mean"]),
                        interval,
                    ]
                    + [fmt(d[z]) for z in ("sd", "median", "p10", "min", "max")]
                    + [f"{d['wins']} / {d['ties']} / {d['losses']}"]
                )
                lines += ["| " + " | ".join(values) + " |"]
        lines += [
            "",
            f"p sau hiệu chỉnh Holm là {ph}. Khi điều kiện thay đổi, chênh lệch so với đối chứng chính thay đổi trung bình {fmt(row['shift_effect']['mean'])}. "
            f"Trung vị thời gian tính là {fmt(row['timing']['solve_s']['median'])} giây, kiểm là {fmt(row['timing']['audit_s']['median'])} giây. "
            "Tất cả bản ghi qua kiểm tra ràng buộc khi lập kế hoạch. Rủi ro khi thực hiện vẫn có thể phát sinh.",
        ]
    lines += [
        "",
        "## Tái kiểm",
        "",
        "Từ thư mục gốc, chạy `python -m workbench.publication verify` để đối chiếu bảng và trang web. Tải `decisions-1200.zip` trong bản phát hành rồi thêm `--archive decisions-1200.zip` để kiểm tra từng quyết định. Không cần giải nén. Dùng cùng phiên bản mã với bản phát hành và môi trường trong [tệp khóa](../requirements.lock).",
        "",
    ]
    return "\n".join(lines).encode()


def web_data(data, entries):
    rows = {name: [] for name in STUDIES}
    for r in entries:
        rows[r["study"]].append(
            [
                r[k]
                for k in (
                    "seed",
                    "scenario",
                    "baseline",
                    "reference",
                    "candidate",
                    "delta",
                    "solve_s",
                    "audit_s",
                    "record_hash",
                )
            ]
        )
    return dict(
        disclaimer=DISCLAIMER,
        version=VERSION,
        archive=data["archive"],
        studies={name: dict(**data["studies"][name], rows=rows[name]) for name in STUDIES},
    )


def build(root, archive_path):
    plan = load_plan(PUBLIC / "confirmation-plan.json")
    frozen = read(PUBLIC / "freeze.json")
    # Only replace the destination after checking every input.
    archive_path = Path(archive_path)
    archive_path.parent.mkdir(exist_ok=True, parents=True)
    partial = archive_path.with_suffix(".partial")
    with ZipFile(partial, "w", compression=ZIP_STORED) as z:
        stats, entries, rows, versions = collect(Path(root), plan, frozen, z, packaging=True)
    require(
        all(v == next(iter(versions.values())) for v in versions.values()), "Environment mismatch"
    )
    partial.replace(archive_path)
    table = tabulate(entries)
    data = dict(
        disclaimer=DISCLAIMER,
        version=VERSION,
        versions=versions,
        studies=stats,
        rows=len(entries),
        paired_sha256=digest(table),
        archive=dict(name=ARCHIVE, bytes=archive_path.stat().st_size, sha256=sha(archive_path)),
    )
    atomic(PUBLIC / "paired.csv", table)
    put(PUBLIC / "summary.json", data)
    atomic(PUBLIC / "REPORT.md", report(data))
    put(WEB / "data.json", web_data(data, entries))
    verify()


def parse_csv(content):
    reader = csv.DictReader(io.StringIO(content.decode()))
    require(reader.fieldnames == FIELDS, "Columns differ from specification")
    entries = []
    for r in reader:
        require(set(r) == set(FIELDS), "Malformed row")
        for k in ("seed", "n"):
            r[k] = int(r[k])
        for k in ("solve_s", "audit_s", "peak_mib", "delta", *PRIMARY):
            r[k] = float(r[k])
            require(math.isfinite(r[k]), "Non-finite " + k)
        require(r["delta"] == r["candidate"] - r["reference"], "Incorrect difference")
        for k in ("record_hash", "file_hash", "code_hash", "input_hash"):
            require(HEX.fullmatch(r[k]), "Invalid hash")
        entries.append(r)
    return entries


def close(x, y):
    if type(x) in (float, int) and type(y) in (float, int):
        return math.isclose(x, y, rel_tol=1e-10, abs_tol=1e-12)
    if isinstance(x, dict) and isinstance(y, dict):
        return x.keys() == y.keys() and all(close(x[k], y[k]) for k in x)
    if isinstance(x, list) and isinstance(y, list):
        return len(x) == len(y) and all(close(a, b) for a, b in zip(x, y))
    return x == y


def verify(archive_path=None):
    plan = load_plan(PUBLIC / "confirmation-plan.json")
    frozen = read(PUBLIC / "freeze.json")
    data = read(PUBLIC / "summary.json")
    require(
        data["disclaimer"] == DISCLAIMER
        and data["version"] == VERSION
        and set(data["studies"]) == set(STUDIES),
        "Incorrect summary",
    )
    content = (PUBLIC / "paired.csv").read_bytes().replace(b"\r\n", b"\n")
    require(digest(content) == data["paired_sha256"], "Changed scores")
    entries = parse_csv(content)
    keys = [(k, j, s) for k in STUDIES for j in plan[k] for s in SCENARIOS]
    require(
        [(r["study"], r["seed"], r["scenario"]) for r in entries] == keys
        and data["rows"] == len(keys),
        "Unexpected run order or duplicate cases",
    )
    require(read(WEB / "data.json") == web_data(data, entries), "Site differs from evidence")
    require(
        (PUBLIC / "REPORT.md").read_bytes().replace(b"\r\n", b"\n") == report(data),
        "Report mismatch",
    )
    p = {}
    for k in STUDIES:
        require(
            identity(k) == frozen[k] and data["studies"][k]["code_hash"] == frozen[k]["code_hash"],
            "Frozen inputs changed",
        )
        shifts = {}
        for s in SCENARIOS:
            subset = [r for r in entries if r["study"] == k and r["scenario"] == s]
            a = data["studies"][k]["summary"][s]
            require(
                a["violations"] == 0
                and a["seeds"] == plan[k]
                and all(
                    r["n"] == a["n"] and r["code_hash"] == frozen[k]["code_hash"] for r in subset
                ),
                "Key mismatch",
            )
            for policy in PRIMARY:
                require(
                    close(a["means"][policy]["score"], fmean(r[policy] for r in subset)),
                    "Incorrect mean",
                )
            for policy in ("baseline", "reference"):
                require(
                    close(a["paired"][policy], paired(r["candidate"] - r[policy] for r in subset)),
                    "Paired statistics mismatch",
                )
            shifts[s] = [r["delta"] for r in subset]
        p[k] = data["studies"][k]["summary"]["base"]["paired"]["reference"]["p_two_sided"]
        effect = paired(x - y for x, y in zip(shifts["shift"], shifts["base"], strict=True))
        require(close(effect, data["studies"][k]["shift_effect"]), "Incorrect shift effect")
    require(
        close(holm(p), {k: data["studies"][k]["holm_p"] for k in STUDIES}),
        "Holm correction mismatch",
    )
    if archive_path is not None:
        path = Path(archive_path)
        require(
            path.stat().st_size == data["archive"]["bytes"]
            and sha(path) == data["archive"]["sha256"],
            "Archive checksum mismatch",
        )
        with ZipFile(path) as z:
            stats, recovered, _, _ = collect(PUBLIC, plan, frozen, z, packaging=False)
        require(
            close(recovered, entries) and close(stats, data["studies"]),
            "Archive and summary disagree",
        )
    print(
        len(entries),
        "verified rows.",
        "Full archive replay." if archive_path else "Public tables and website only.",
    )


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    b = sub.add_parser("build")
    b.add_argument("root", type=Path)
    b.add_argument("--archive", type=Path, default=ROOT / ".cache" / ARCHIVE)
    sub.add_parser("verify").add_argument("--archive", type=Path)
    args = p.parse_args(argv)
    print(DISCLAIMER, flush=True)
    if args.action == "build":
        build(args.root, args.archive)
    else:
        verify(args.archive)


if __name__ == "__main__":
    main()
