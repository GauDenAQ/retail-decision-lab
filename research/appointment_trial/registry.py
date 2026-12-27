"""Byte-level plan commitment and line-ending-stable source registry."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
import sys

from . import COUNT, NOTICE, SCHEMA

BASE = Path(__file__).resolve().parents[2]
MAX_PLAN = 65536
LIMIT_BYTES = 90_000_000
DEVELOPMENT = (19701, 19706, 19723)


def need(ok, label):
    if not ok:
        raise ValueError(label)


def encode(x):
    return json.dumps(x, ensure_ascii=False, allow_nan=False,
                      sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha(raw):
    return sha256(raw).hexdigest()


def archive_hash(path, expected=None):
    """Optional byte check for distribution, independent from the decision seal."""
    path = Path(path)
    need(path.is_file() and path.stat().st_size < LIMIT_BYTES, "Kích thước ZIP")
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    answer = h.hexdigest()
    need(expected is None or (valid_hash(expected) and answer == expected), "Khác dấu ZIP")
    return answer


def digest(x):
    return sha(encode(x))


def valid_hash(x):
    return type(x) is str and re.fullmatch("[a-f0-9]{64}", x) is not None


def same(a, b, label):
    need(encode(a) == encode(b), label)


def decode(raw):
    obj = json.loads(raw.decode("utf-8"))
    need(encode(obj) == raw, "JSON không đúng dạng chuẩn")
    return obj


def sources():
    files = ["lab.py", "requirements.lock", "src/retail_lab/__init__.py",
             "src/retail_lab/world.py", "projects/P07/__init__.py", "projects/P07/model.py",
             "quality/__init__.py", "quality/shift_review/__init__.py", "quality/shift_review/ledger.py",
             "quality/appointment_cost/__init__.py", "quality/appointment_cost/choice.py",
             "quality/appointment_cost/PROTOCOL.md", "research/shift_assignment/PROTOCOL.md",
             "research/shift_assignment/CONTRACT.md", "research/appointment_trial/PROTOCOL.md",
             "research/appointment_trial/README.md", "research/appointment_trial/diagnostic.json"]
    for folder in ("research/shift_assignment", "research/appointment_trial"):
        files += [p.relative_to(BASE).as_posix() for p in (BASE / folder).glob("*.py")]
    for name in ("projects/__init__.py", "research/__init__.py"):
        if (BASE / name).exists():
            files.append(name)
    return {f: sha((BASE / f).read_bytes().replace(b"\r\n", b"\n")) for f in sorted(files)}


def source_check(code):
    current = sources()
    need(valid_hash(code) and digest(current) == code, "Mã hoặc giao thức khác dấu C đã chốt")
    return current


def parse_seeds(raw, expected):
    need(len(raw) <= MAX_PLAN and valid_hash(expected) and sha(raw) == expected,
         "Kế hoạch quá lớn hoặc khác dấu H")
    data = json.loads(raw.decode("utf-8-sig"))
    need(type(data) is list and len(data) == COUNT
         and all(type(v) is int and 1_000_000 <= v < 2**31 for v in data)
         and len(set(data)) == COUNT, "Cần đúng 1.024 hạt mới, nguyên, trong miền và không lặp")
    return tuple(data)


@dataclass(frozen=True)
class Registration:
    raw: bytes
    h: str
    c: str
    rehearsal: bool = False

    def seeds(self):
        # The CLI never accepts the rehearsal switch. Internal tests have just three old seeds.
        if self.rehearsal:
            need(self.raw == encode(DEVELOPMENT) and sha(self.raw) == self.h, "Hạt diễn tập")
            return DEVELOPMENT
        return parse_seeds(self.raw, self.h)

    def header(self):
        return dict(schema=SCHEMA if not self.rehearsal else "p07-rehearsal/2", notice=NOTICE,
                    count=len(self.seeds()), plan_sha256=self.h, code_sha256=self.c)

    def seal(self, commitments):
        need(len(commitments) == len(self.seeds()) and all(valid_hash(x) for x in commitments),
             "Chưa đủ dấu quyết định")
        return digest(dict(code_sha256=self.c, plan_sha256=self.h, commitments=commitments))


def registration(path, h, c):
    source_check(c)
    need(path.is_file() and path.stat().st_size <= MAX_PLAN, "Tệp kế hoạch không hợp lệ")
    trial = Registration(path.read_bytes(), h, c)
    trial.seeds()
    return trial


def peak_bytes():
    if sys.platform == "win32":
        import psutil
        return int(psutil.Process().memory_info().peak_wset)
    import resource
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(rss * (1 if sys.platform == "darwin" else 1024))


def environment():
    import numpy
    import scipy
    import psutil
    import threadpoolctl
    pools = sorted((r["internal_api"], int(r["num_threads"])) for r in threadpoolctl.threadpool_info())
    need(pools and all(n == 1 for _, n in pools), "Thư viện số cần một luồng")
    versions = dict(numpy=numpy.__version__, scipy=scipy.__version__, psutil=psutil.__version__,
                    threadpoolctl=threadpoolctl.__version__)
    requirements = (BASE / "requirements.lock").read_text(encoding="utf-8").splitlines()
    need(all(f"{k}=={v}" in requirements for k, v in versions.items()), "Thư viện khác bản khóa")
    return dict(python=platform.python_version(), system=platform.system(), versions=versions,
                pools=[list(v) for v in pools], solver_threads=1)


@contextmanager
def one_thread():
    from research.shift_assignment import api  # noqa: F401 - load numerical libraries first
    from threadpoolctl import threadpool_limits

    with threadpool_limits(limits=1):
        initial = environment()
        yield initial
        same(initial, environment(), "Môi trường thay đổi")
