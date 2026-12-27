"""Canonical files, immutable publication and transitive source attestation."""
from contextlib import contextmanager
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import sys
import tempfile

from . import NOTICE, SIZE, VERSION, require

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FREEZE = HERE / "FREEZE.json"
DEPENDENCIES = (
    "requirements.lock", "src/retail_lab/__init__.py", "src/retail_lab/world.py",
    "projects/P04/__init__.py", "projects/P04/model.py", "studies/__init__.py",
    *(f"studies/capital/{k}.py" for k in ("__init__", "api", "policy", "verify", "contract")),
    *(f"pilots/reserves/{k}.py" for k in ("__init__", "api", "contract", "verify", "robust")),
    "research/p04_audit/audit.py", "research/reserve_design/__init__.py",
    "research/reserve_design/design.py", "research/reserve_design/NEXT.md",
)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode("utf8")


def digest(raw):
    return sha256(raw).hexdigest()


def stamp(obj):
    return digest(canonical(obj))


def valid_hash(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def line(obj):
    return canonical(obj) + b"\n"


def parse(raw):
    obj = json.loads(raw.decode("utf8"))
    require(raw == line(obj), "noncanonical JSON bytes")
    return obj


def publish(path, raw):
    """Durable temp in same directory + create-if-absent. Never overwrite a checkpoint."""
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".rdl106-", suffix=".part")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(tmp, path)
        if os.name != "nt":
            folder = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(folder)
            finally:
                os.close(folder)
    finally:
        os.unlink(tmp)


@contextmanager
def lease(folder):
    """A process crash releases the OS lease. Leftover files do not grant write access."""
    path = folder / ".lease"
    require(not path.is_symlink(), "unsafe lease")
    with path.open("a+b") as f:
        if not f.tell():
            f.write(b"1")
            f.flush()
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def runtime():
    require(sys.flags.optimize == 0 and (3, 10) <= sys.version_info[:2] <= (3, 13),
            "requires Python 3.10-3.13 without optimization")
    return dict(python=platform.python_version(), implementation=platform.python_implementation(),
                platform=sys.platform, machine=platform.machine(),
                libraries={lib: version(lib) for lib in ("numpy", "scipy", "threadpoolctl", "psutil")})


def sources():
    paths = [ROOT/k for k in DEPENDENCIES] + [HERE/"PROTOCOL.md", HERE/"SCHEMA.md"]
    paths.extend(p for p in HERE.glob("*.py") if not p.name.startswith("test_"))
    # Record package initializers if a namespace package becomes a regular package.
    paths.extend(p for p in (ROOT/k/"__init__.py" for k in ("projects","research","pilots",
                                                           "research/p04_audit")) if p.exists())
    return {p.relative_to(ROOT).as_posix(): digest(p.read_bytes().replace(b"\r\n", b"\n"))
            for p in paths}


def lock_record(plan_hash):
    require(valid_hash(plan_hash), "expected lowercase plan SHA-256")
    env = runtime()
    pins = (ROOT/"requirements.lock").read_text(encoding="utf8").splitlines()
    require(all(f"{k}=={v}" in pins for k, v in env["libraries"].items()), "dependency mismatch")
    return dict(version=VERSION, disclaimer=NOTICE, size=SIZE, plan_sha256=plan_hash,
                sources_sha256_lf=sources(), runtime=env)


def freeze(plan_hash, path=FREEZE):
    publish(path, line(lock_record(plan_hash)))
    return verify_freeze(path=path)


def verify_freeze(expected=None, path=FREEZE):
    raw = path.read_bytes()
    record = parse(raw)
    require(expected is None or digest(raw) == expected, "freeze hash mismatch")
    require(line(lock_record(record["plan_sha256"])) == raw, "source or runtime drift")
    return dict(lock_sha256=digest(raw), plan_sha256=record["plan_sha256"])


def open_plan(path, commitment):
    raw = path.read_bytes()
    require(digest(raw) == commitment, "wrong plan bytes")
    data = parse(raw)
    require(type(data) is list and len(data) == SIZE
            and all(type(x) is int and 100000000 <= x < 2100000000 for x in data)
            and len(set(data)) == SIZE, "invalid plan membership")
    return data
