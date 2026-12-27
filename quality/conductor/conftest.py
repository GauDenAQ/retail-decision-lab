"""Tiny deterministic records with the complete five-study publication shape.

No production plan is opened. All lock, plan, progress and archive paths belong
to a temporary directory. The old and new synthetic plans are mutually disjoint.
"""

from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
import gzip
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
import warnings

import pytest

from workbench import pilots as p, registry


def write_bytes(path, content):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_bytes(content)


def put(path, data):
    write_bytes(path, p.canonical(data) + b"\n")


def commitment(path, plan, anchor):
    put(path, plan)
    write_bytes(anchor, (p.digest(path.read_bytes()) + "  synthetic\n").encode())


def fake_plan(roster, start):
    return {
        name: list(range(start + 100 * i, start + 100 * i + 100)) for i, name in enumerate(roster)
    }


class Tiny:
    """The audit deliberately checks feasibility only. Exact replay must catch forgeries."""

    def __init__(self, name):
        self.name = name
        self.solved = 0
        self.audited = 0

    def run(self, seed, case):
        self.solved += 1
        code = p.SCENARIOS.index(case)
        mark = p.digest(f"{seed}:input".encode())
        out = dict(
            seed=seed,
            scenario=case,
            n=7,
            unit="synthetic",
            explanation="QA",
            input_hash=mark,
            methods={},
            decisions={},
            disclaimer=p.DISCLAIMER,
        )
        if self.name == "shifts":
            out.update(world_hash=mark, input_hash=p.digest(f"{seed}:{code}".encode()))
        for j, key in enumerate(p.ROSTER[self.name]):
            move = (seed + j) % 5 + (code if self.name in ("refill", "shifts") else 0)
            out["decisions"][key] = [move]
            score = float((seed * (j + 2) + code * 3) % 17)
            out["methods"][key] = dict(score=score, violations=0, status="FEASIBLE")
            if self.name == "refill":
                out["methods"][key]["initial_hash"] = p.digest(f"{seed}:{key}".encode())
        return out

    def audit(self, record):
        self.audited += 1
        return [k for k, choice in record["decisions"].items() if not 0 <= choice[0] <= 6]


@dataclass
class Lab:
    base: Path
    fake: dict
    seeds: dict
    frozen: dict

    @property
    def plan(self):
        return self.base / "public-plan.json"

    @property
    def source(self):
        return self.base / "runs"

    @property
    def public(self):
        return self.base / "public"

    @property
    def archive(self):
        return self.base / "fake.zip"

    def loc(self, name="pricing", seed=None, case="base"):
        seed = self.seeds[name][0] if seed is None else seed
        return self.source / name / "records" / str(seed) / case

    def publish(self, folder):
        p.publish(self.source, self.plan, folder / "output", folder / "decisions.zip", self.frozen)


def redirect(root, patch, fake):
    patch.setattr(p, "ROOT", root)
    patch.setattr(registry, "ROOT", root)
    patch.setattr(p, "PILOTS", root / "pilots")
    patch.setattr(p, "LOCK", root / "pilots" / "freeze.json")
    patch.setattr(p, "PUBLIC", root / "public")
    patch.setattr(p, "api", fake.__getitem__)


def init_lab(root, patch):
    fake = {name: Tiny(name) for name in p.ROSTER}
    redirect(root, patch, fake)
    for name in (
        "lab.py",
        "requirements.lock",
        "studies/CONTRACT.md",
        "pilots/CONTRACT.md",
        "src/retail_lab/world.py",
        "projects/P02/market.py",
        "studies/capital/model.py",
        "quality/adaptive/__init__.py",
        "quality/adaptive/reference.py",
        "quality/adaptive/verify.py",
        "configs/config.json",
    ):
        write_bytes(root / name, b"{}\n")
    for path in Path(p.__file__).parent.glob("*.py"):
        write_bytes(root / "workbench" / path.name, b"# mock\n")
    for name in p.ROSTER:
        for file in ("__init__.py", "api.py", "PROTOCOL.md"):
            write_bytes(root / "pilots" / name / file, b"# mock\n")
    initial = fake_plan(registry.STUDIES, 11_000_000)
    old = deepcopy(initial)
    old["coordination"] = list(range(12_000_000, 12_000_100))
    commitment(
        root / "evidence/round1/confirmation-plan.json", initial, root / "studies/plan.sha256"
    )
    commitment(root / "evidence/confirmation-plan.json", old, root / "studies/plan-v2.sha256")
    seeds = fake_plan(p.ROSTER, 13_000_000)
    commitment(root / "public-plan.json", seeds, root / "pilots/plan.sha256")
    frozen = p.identity()
    put(p.LOCK, frozen)
    return Lab(root, fake, seeds, frozen)


@pytest.fixture
def lab(tmp_path, monkeypatch):
    return init_lab(tmp_path, monkeypatch)


@pytest.fixture(scope="module")
def published(tmp_path_factory):
    root = tmp_path_factory.mktemp("conductor")
    with pytest.MonkeyPatch.context() as patch:
        lab = init_lab(root, patch)
        with pytest.MonkeyPatch.context() as fixture:
            # Building the bulk fixture needn't fsync thousands of progress markers.
            # All separate restart, lease and interruption tests use production I/O.
            fixture.setattr(p, "atomic", write_bytes)
            fixture.setattr(p, "put", put)
            fixture.setattr(p, "resources", lambda: {"process_peak_MiB": 1.25})
            for name in p.ROSTER:
                p.batch(lab.source, name, lab.seeds[name], lab.frozen)
        p.publish(lab.source, lab.plan, lab.public, lab.archive, lab.frozen)
        yield lab


@pytest.fixture
def archive(published, monkeypatch):
    redirect(published.base, monkeypatch, published.fake)
    return published


@contextmanager
def alter(path, transform):
    original = path.read_bytes()
    try:
        path.write_bytes(transform(original))
        yield
    finally:
        path.write_bytes(original)


@contextmanager
def edit_json(path, edit):
    item = p.read(path)
    edit(item)
    with alter(path, lambda _: p.canonical(item) + b"\n"):
        yield


def pack(record, meta):
    raw = p.canonical(record)
    blob = gzip.compress(raw, mtime=0)
    info = dict(meta, sha256=p.digest(raw), compressed_sha256=p.digest(blob))
    return blob, p.canonical(info) + b"\n"


def rewrite(path, target, edit, *, duplicate=False, deflate=False):
    with ZipFile(path) as original, ZipFile(target, "x") as dest:
        contents = {k: original.read(k) for k in original.namelist()}
        edit(contents)
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Duplicate name")
            first = next(iter(contents))
            for i, (name, raw) in enumerate(contents.items()):
                if deflate and i == 0:
                    dest.writestr(name, raw, compress_type=ZIP_DEFLATED)
                else:
                    p.archive_entry(dest, first if i == 1 and duplicate else name, raw)
