"""Diagnose transport of locked P01 records, never re-create the archive."""
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import platform

from research.stream_bound import HERE, KEYS, NOTICE, VERSION, audit, config, require, trial
from research.stream_bound.__main__ import check_files
from threadpoolctl import threadpool_info, threadpool_limits

from .diff import compare, encode
from .guard import guarded

MANIFEST = "ad3baa87ed2a884cafdcc0e1b10a1ed7002ec3034c1a9378229e0c4bf21353d6"
ARCHIVE = "5901aeafa251e31f6db93e0ad430b40f8f58a86be299ac9d59a681543dd1cc2a"


def locked_lines():
    raw = (HERE/"SHA256SUMS").read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == MANIFEST, "unexpected SHA256SUMS")
    check_files()
    require(trial.stream._version() == VERSION, "different P01 source")
    data = (HERE/"development.jsonl").read_bytes().replace(b"\r\n", b"\n")
    require(sha256(data).hexdigest() == ARCHIVE, "unexpected archive")
    lines = data.splitlines()
    require(len(lines) == len(KEYS) == 9, "locked case count")
    return lines


def libraries():
    public = ("user_api", "internal_api", "prefix", "version", "threading_layer",
              "architecture", "num_threads")
    return [{k: lib.get(k) for k in public} for lib in threadpool_info()]


def haswell(libs):
    blas = [lib for lib in libs if lib.get("user_api") == "blas"]
    return bool(blas) and all(
        lib.get("internal_api") == "openblas" and lib.get("architecture") == "Haswell"
        and lib.get("num_threads") == 1 for lib in blas)


def replay(key, line):
    config(*key)
    saved = audit.read(line.decode("utf8"))
    require(tuple(saved[k] for k in ("seed", "n", "block")) == key, "archive order")
    require(encode(saved) == line, "archive record serialization")
    valid, signature = guarded(key, 1, lambda: audit.validate(saved))
    require(valid is True and encode(saved) == line, "invalid or mutated saved certificate")
    runs = []
    for _ in range(2):
        fresh, digest = guarded(key, 2, lambda: trial.run(*key))
        require(tuple(fresh[k] for k in ("seed", "n", "block")) == key, "wrong live case")
        encoded = encode(fresh)
        valid, checked = guarded(key, 1, lambda: audit.validate(fresh))
        require(valid is True and encoded == encode(fresh), "invalid or mutated live certificate")
        require(signature == digest == checked, "different observed inputs")
        runs.append(encoded)
    require(runs[0] == runs[1], "non-deterministic same-process replay")
    result = compare(saved, audit.read(runs[0].decode("utf8")))
    result.update(observed_sha256=signature, replay2_sha256=sha256(runs[1]).hexdigest(),
                  deterministic=True, validated=3, observed_blocks=7*len(saved["blocks"]))
    return result


def classify(rows, libs, reference):
    require(len(rows) == 9 and all(r["deterministic"] and r["validated"] == 3 for r in rows),
            "incomplete verification")
    require(all(lib["num_threads"] == 1 for lib in libs), "multiple math threads")
    exact = sum(row["exact"] for row in rows)
    native_reference = haswell(libs)
    counts = Counter(group for r in rows for group in r["differences"])
    messages = []
    if exact != len(rows):
        messages.append(f"{len(rows)-exact}/9 hồ sơ khác bản lưu. Không đồng nhất từng byte.")
    if not native_reference:
        messages.append("Chưa xác nhận mọi thư viện BLAS đang dùng OpenBLAS Haswell.")
    if reference and messages:
        status = "REFERENCE_MISMATCH"
    elif reference:
        status = "REFERENCE_EXACT"
    else:
        status = "NATIVE_EXACT" if exact == len(rows) else "NATIVE_DRIFT"
    return dict(ok=status != "REFERENCE_MISMATCH", status=status,
                warning=" ".join(messages), exact_cases=exact, haswell=native_reference,
                cases_changed_by_group=dict(counts),
                changed_picks=sum("picks" in r["differences"] for r in rows),
                changed_winners=sum(any(r[t]["saved"]["winner"] != r[t]["live"]["winner"]
                                        for t in ("prefix", "final")) for r in rows),
                changed_gaps=sum(any(r[t]["delta"]["gap_vnd"] != 0
                                     for t in ("prefix", "final")) for r in rows))


def diagnose(reference=False):
    result = dict(disclaimer=NOTICE, mode="reference" if reference else "native",
                  ok=False, status="ERROR", warning="", math_libraries=[], rows=[])
    try:
        result.update(platform=platform.system(), python=platform.python_version(),
                      packages={name: version(name) for name in
                                ("numpy", "scipy", "orjson", "threadpoolctl")},
                      archive_sha256_lf=ARCHIVE, manifest_sha256_lf=MANIFEST, p01_sha256=VERSION,
                      units="VND, tick = 10^-6 VND, v0_float_k theo nghìn đồng, giá tiền v0 là tỷ lệ",
                      delta="live minus saved")
        with threadpool_limits(limits=1):
            libs = libraries()
            result["math_libraries"] = libs
            lines = locked_lines()
            for key, line in zip(KEYS, lines, strict=True):
                try:
                    result["rows"].append(replay(key, line))
                except Exception as exc:
                    raise ValueError(f"case {key}: {exc}") from exc
            require(lines == locked_lines(), "archive changed during run")
            require(libs == libraries(), "math libraries changed during run")
            result.update(classify(result["rows"], libs, reference))
    except Exception as exc:
        result["warning"] = f"Không đạt kiểm tra bắt buộc. {type(exc).__name__}: {exc}"
    return result
