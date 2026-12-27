"""Build relative, static assets. No solver, data service, or material outside the checkout."""
import argparse
import hashlib
import json
from pathlib import Path

from quality.appointment_cost import NOTICE, UNIT
from quality.appointment_cost.readback import verify

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
COST = ROOT / "quality" / "appointment_cost"
TARGET = ROOT / "docs" / "appointments"
PUBLIC = ("index.html", "app.css", "model.js", "app.js")
DIGESTS = {
    "cases.json": "54a4494747112c2460e8536038b4db881abdcb61acda53defc52f92de8aa15e7",
    "summary.csv": "8f524fbe5c0e4b9e208f091955bf916f78104367272720241d83a9ea7f3c49b7",
    "PROTOCOL.md": "05235345e3eb0866554d561e2656ea4ac0795fd90bddc73abe26b48e1d1f729a",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def javascript(symbol, data):
    source = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                        allow_nan=False).replace("<", "\\u003c")
    return f"'use strict';\nglobalThis.{symbol} = {source};\n".encode("utf-8")


def split(obj):
    """Allowlist public fields. The grouped and independent slow cases use one menu."""
    require(obj["version"] == "appointment-cost/1" and obj["unit"] == UNIT and obj["notice"] == NOTICE,
            "Phiên bản nghiên cứu khác")
    public, actual = {}, {}
    groups = ("base", "absence", "slowdown")
    scenes = (*groups, "cluster")
    for case in obj["cases"]:
        tag = str(case["seed"])
        label = case["scenario"]
        require(tag in {str(i) for i in range(19701,19731)} and label in scenes,
                "Ngoài hạt phát triển")
        signal = "slowdown" if label == "cluster" else label
        entry = {k:case[k] for k in ("cohort","visible_hash","plans","rules")}
        require(label not in actual.setdefault(tag,{}), "Trùng tình huống")
        actual[tag][label] = case["realized"]
        require(public.setdefault(tag,{}).setdefault(signal,entry) == entry,
                "Thay đổi lịch khi cùng tín hiệu công khai")
    require(len(public) == 30 and all(set(v)==set(groups) for v in public.values()) and
            all(set(v)==set(scenes) for v in actual.values()), "Thiếu cặp dữ liệu")
    require(len({row["visible_hash"] for grp in public.values() for row in grp.values()}) == 90,
            "Sai số đầu vào")
    meta = {k:obj[k] for k in ("version","notice","unit","delays","fees","methods","laws","rules")}
    return (dict(meta, source_sha256=DIGESTS["cases.json"], menus=public),
            dict(version=meta["version"], notice=NOTICE, source_sha256=DIGESTS["cases.json"], results=actual))


def payload():
    data = {name:read(COST/name) for name in DIGESTS}
    for name, expected in DIGESTS.items():
        require(hashlib.sha256(data[name]).hexdigest()==expected, "Sai dấu nguồn " + name)
    report = verify()
    require((report["cases"],report["rows"]) == (120,420), "Sai số dòng đối chiếu")
    signals, results = split(json.loads(data["cases.json"]))
    files = {name:read(HERE/name) for name in PUBLIC}
    require(NOTICE.encode("utf-8") in files["index.html"], "Thiếu cảnh báo")
    files["signals.js"] = javascript("AppointmentSignals",signals)
    files["outcomes.js"] = javascript("AppointmentOutcomes",results)
    return files


def compare(files):
    require(TARGET.is_dir() and {p.name for p in TARGET.iterdir()} == set(files),
            "Sai danh mục bản tĩnh")
    for name, raw in files.items():
        path = TARGET / name
        require(path.is_file() and not path.is_symlink() and read(path)==raw, "Khác bản dựng " + name)


def main(argv=None):
    flag = argparse.ArgumentParser(description="Dựng phòng giả định giữ hẹn P07")
    flag.add_argument("--check", action="store_true", help="Chỉ kiểm bản hiện có")
    opt = flag.parse_args(argv)
    try:
        files = payload()
        require(TARGET.resolve() == TARGET, "Sai thư mục đích")
        if not opt.check:
            TARGET.mkdir(exist_ok=True)
            require({p.name for p in TARGET.iterdir()} <= set(files), "Có tệp lạ ở đích")
            for name, raw in files.items():
                dest = TARGET/name
                require(not dest.is_symlink(), "Không ghi qua liên kết")
                if not dest.exists() or read(dest)!=raw:
                    dest.write_bytes(raw)
        compare(files)
        print(NOTICE)
        print("Đã khớp 6 tệp ngoại tuyến · 90 tín hiệu · 120 ca · 420 dòng đối chiếu.")
        return 0
    except (ValueError, OSError, KeyError, TypeError, ArithmeticError) as exc:
        print("Dừng dựng ·", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
