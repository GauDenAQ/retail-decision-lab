"""CLI for public hand cases, live simulation and the development panel."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from zipfile import BadZipFile

from . import api, market


def show(r):
    print(r["notice"])
    label = "Đề tay" if r["profile"] == "gold" else f'Ca {r["profile"]} · hạt {r["seed"]}'
    print(label, "·", r["scenario"], "·", r["unit"])
    print("Quy tắc      Điểm cả ca  Đúng hạn   Muộn   Tồn   Đổi hẹn*    Phút vượt")
    for k in market.METHODS:
        t = r["methods"][k]
        print(f'{k:<11}{t["score"]:>12,}{t["on_time"]:>10}{t["late"]:>7}{t["queued"]:>6}'
              f'{t["moves"] + t["cancelled"]:>12}{t["overtime"]:>13}'.replace(",", "."))
    print("* Đổi người đã hẹn hoặc hủy vì không phục vụ.")
    print("Phần chưa bắt đầu · cận chỉ áp dụng cho lịch danh nghĩa.")
    print("Quy tắc      Danh nghĩa     Kỳ vọng      Cận trên   Cách cận")
    for k in market.METHODS:
        d = r["decisions"][k]
        print(f'{k:<11}{d["nominal"]:>12,}{d["expected"]:>12,}{d["ceiling"]:>14,}'
              f'{d["gap"]:>12,}'.replace(",", "."))
    info = r["diagnostics"]
    print(f'Bộ giải P07 (mục tiêu cũ) {info["p07"]} · LP {info["nominal"]["lp"]} · MILP {info["nominal"]["mip"]}'
          f' · số bước đổi lịch {info["search"]["accepted"]}')
    print("Hồ sơ dữ liệu", r["input_hash"])


def _unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Trùng khóa JSON")
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(description="Phân công lại trong ca P07")
    sub = parser.add_subparsers(dest="mode", required=True)
    for label in ("run", "example", "verify", "stored", "panel", "check"):
        cmd = sub.add_parser(label)
        if label in ("run", "stored"):
            cmd.add_argument("--seed", type=int, default=19701)
            cmd.add_argument("--scenario", choices=market.SCENARIOS, default="absence")
            cmd.add_argument("--profile", choices=market.SIZES, default="small")
        if label == "verify":
            cmd.add_argument("file", type=Path)
        if label == "example":
            cmd.add_argument("name", choices=("locked", "deadline", "spill"))
        if label in ("stored", "check"):
            cmd.add_argument("--folder", type=Path, default=Path(__file__).parent / "development")
        if label in ("run", "example", "stored", "panel"):
            cmd.add_argument("--out", type=Path, required=label == "panel")
    a = parser.parse_args(argv)
    try:
        if a.mode == "run":
            r = api.run(a.seed, a.scenario, a.profile)
        elif a.mode == "example":
            r = api.example(a.name)
        elif a.mode == "verify":
            if a.file.stat().st_size > 2**21:
                raise ValueError("Tệp vượt 2 MiB")
            r = json.loads(a.file.read_bytes(), object_pairs_hook=_unique)
        else:
            from . import trial
            if a.mode == "stored":
                r = trial.stored(a.folder, a.seed, a.scenario, a.profile)
            elif a.mode == "panel":
                trial.panel(a.out)
                return 0
            else:
                trial.verify(a.folder)
                return 0
        errors = api.audit(r)
        if errors:
            raise ValueError("Bản ghi sai · " + errors[0])
        if getattr(a, "out", None):
            a.out.mkdir(parents=True, exist_ok=False)
            (a.out / "record.json").write_bytes(market.encode(r) + b"\n")
            (a.out / "record.csv").write_bytes(api.export_csv(r).encode("utf-8"))
        show(r)
        return 0
    except (ArithmeticError, TypeError, ValueError, KeyError, OSError, RuntimeError, BadZipFile) as e:
        print(f"Không hoàn thành · {type(e).__name__} · {e}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
