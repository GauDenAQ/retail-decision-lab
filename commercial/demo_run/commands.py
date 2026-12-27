"""A fixed, typed recipe. Read child identifiers from stdout, never directory order."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "runs"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
WORKERS = ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "NUMEXPR_NUM_THREADS")
STEM = r"[0-9]{8}T[0-9]{6}Z_"
SUFFIX = r"_[a-f0-9]{8}"
METHODS = {
    "P07": ("baseline", "greedy", "solve"),
    "P01": ("baseline", "greedy", "solve"),
    "P03": ("baseline", "large_balance", "marginal", "solve"),
}
UNITS = {
    "P07": "nghìn đồng / ca",
    "P01": "nghìn đồng / kỳ",
    "P03": "nghìn đồng / toàn kỳ hạn",
    "integrated": "nghìn đồng / chiến dịch 30 ngày",
}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def encoded(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"),
                      sort_keys=True).encode("utf-8")


def same(value, target, context):
    # Python normally treats False, 0 and 0.0 as equal. They are different evidence.
    need(encoded(value) == encoded(target), "Sai dữ liệu tại " + context)


def parse(data, name):
    def distinct(items):
        result = dict(items)
        need(len(items) == len(result), name + " có khóa lặp")
        return result

    def number(s):
        value = float(s)
        need(math.isfinite(value), name + " có số không hữu hạn")
        return value

    try:
        return json.loads(data, object_pairs_hook=distinct, parse_constant=number, parse_float=number)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as err:
        raise ValueError(name + " không phải JSON UTF-8 hợp lệ") from err


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def regular(path):
    need(path.is_file() and not path.is_symlink() and path.resolve() == path and
         path.stat().st_size <= 64 * 2**20, "Thiếu hoặc sai tệp " + path.name)
    return path.read_bytes()


def load(path):
    return parse(regular(path).decode("utf-8"), path.name)


def directory(path):
    need(path.is_dir() and not path.is_symlink() and path.resolve() == path,
         "Thiếu hoặc sai thư mục " + path.name)
    return path


def relative(path):
    return path.relative_to(ROOT).as_posix()


def validate(seed, budget):
    need(type(seed) is int and 0 <= seed < 2**64, "Hạt phải là số nguyên trong [0, 2^64).")
    need(budget is None or (type(budget) is float and 0 <= budget <= 20),
         "Quỹ P01 phải từ 0 đến 20 nghìn đồng/hồ sơ.")


@dataclass(frozen=True)
class Step:
    tag: str
    project: str
    profile: str
    seed: int
    params: dict

    @property
    def linked(self):
        return self.project == "integrated"

    @property
    def prefix(self):
        return "integrated" if self.linked else "run"

    @property
    def command(self):
        task = ["integrated"] if self.linked else ["run", self.project]
        opts = [v for k, x in self.params.items() for v in ("--set", f"{k}={x}")]
        return ["lab.py", *task, "--profile", self.profile, "--seed", str(self.seed), *opts]

    def location(self, run_id):
        need(type(run_id) is str and re.fullmatch(STEM + self.prefix + SUFFIX, run_id),
             self.tag + " sai mã lượt")
        return RUNS / run_id / self.project

    def verification(self, run_id):
        folder = relative(self.location(run_id))
        if self.linked:
            return ["-m", "quality.settlement_review", folder, "--expect-seed", str(self.seed)]
        return ["lab.py", "audit", folder]

    def files(self):
        base = {"run_manifest.json", "metrics.json", "validator.json", "input.json"}
        if self.linked:
            return base | {"decisions.json"}
        return base | {"config.json", "test_report.json", "integrity.sha256", "command.log"} | {
            name + ".json" for name in METHODS[self.project]
        }

    def capture(self, run_id):
        folder = self.location(run_id)
        for path in (RUNS, folder.parent, folder):
            directory(path)
        files = self.files()
        existing = {p.name for p in folder.iterdir()
                    if p.suffix.lower() in (".json", ".tmp", ".sha256", ".log")}
        need(files == existing, self.tag + " thiếu hoặc thừa tệp chứng cứ " +
             ", ".join(sorted(existing ^ files)))
        return {name: digest(regular(folder / name)) for name in sorted(files)}

    def identifier(self, stdout):
        # lab.py prints just the run folder. The integrated branch adds its summary.
        lines = [line for line in stdout.splitlines() if line.strip()]
        need(len(lines) >= 2 and lines[0] == NOTICE, self.tag + " thiếu nguồn mô phỏng")
        paths = [line for line in lines if re.match(r"^runs[/\\]", line)]
        need(len(paths) == 1, self.tag + " phải in đúng một đường dẫn")
        ending = r"[/\\]integrated(?:\s+\{.+\})?" if self.linked else ""
        pattern = r"runs[/\\](" + STEM + self.prefix + SUFFIX + ")" + ending
        found = re.fullmatch(pattern, paths[0])
        need(found, self.tag + " không nhận diện được đường dẫn vừa tạo")
        return found.group(1)


def recipe(seed, budget):
    validate(seed, budget)
    custom = {} if budget is None else {"cash_per_client": budget}
    return (
        Step("P07", "P07", "small", seed, {}),
        Step("P01", "P01", "small", seed, custom),
        Step("P03", "P03", "small", seed, {}),
        Step("campaign", "integrated", "small", seed, {}),
        Step("no_staff", "integrated", "smoke", seed, {"staff_pct": 0}),
    )


def invoke(args):
    env = {**os.environ, **dict.fromkeys(WORKERS, "1"), "PYTHONUTF8": "1",
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
    cmd = [sys.executable, "-B", "-X", "utf8", *args]
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, check=False, env=env,
                            stdin=subprocess.DEVNULL, encoding="utf-8", errors="strict")
    if result.returncode:
        message = result.stderr.strip() or result.stdout.strip()
        detail = message.splitlines()[-1][:420] if message else "tiến trình không có thông báo"
        raise ValueError(f"{' '.join(args[:2])} trả mã {result.returncode}. {detail}")
    return result.stdout
