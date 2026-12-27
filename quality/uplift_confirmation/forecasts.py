"""Raw binary64 witnesses for the archived confirmation forecasts.

Windows must match each original digest exactly. Other platforms must match the
same hash-checked witness row by row and preserve every discrete result.
"""

from functools import lru_cache
import gzip
import platform
import struct
import sys
import zlib

import numpy as np

from .inputs import HERE, NOTICE, need, read, sha
from .panel import build, signature

FILE = HERE / "forecasts-win310.f64.gz"
JSONL = "e328162284bfee082376c631a3daa356889f4599923eafa91877bd7686191eca"
NAMES = ("constant", "T", "R", "nuisance")
MAGIC = ("RDL112-v1\n" + NOTICE + "\n" + JSONL + "\n").encode("utf8")
HEADER = struct.Struct("<II32s32s")
COUNT = 100
ROWS = 132557
RAW_BYTES = len(MAGIC) + HEADER.size * COUNT + ROWS * len(NAMES) * 3 * 8
GZIP_BYTES = 8291145
GZIP_SHA = "cbb4bef82b3952abd420aa885ea08aea1ca110bbed12a81cdff06772d71569b5"


def fields(x, fit):
    from .decision import predictions

    by = {m: predictions(x, fit["weights"], m, fit["selected"][m]) for m in ("T", "R")}
    by["nuisance"] = predictions(x, fit["weights"], "T", 8)
    by["constant"] = np.broadcast_to(fit["constant"], (x.n, 3))
    return by


def write():
    """Export only when every original-bit signature matches, never overwrite."""
    import scipy

    need(
        sys.platform == "win32"
        and platform.python_version() == "3.10.7"
        and np.__version__ == "2.2.6"
        and scipy.__version__ == "1.15.3",
        "Expected Windows origin",
    )
    rows, _, hashes = read()
    need(hashes[".jsonl"] == JSONL, "Wrong confirmation source")
    raw = bytearray(MAGIC)
    for r in rows:
        x, _ = build(r["seed"], 2)
        need(x.digest == r["inputs"]["target"] and x.n == r["inputs"]["n"], "Input mismatch")
        values = fields(x, r["fit"])
        need(
            signature(values) == r["forecasts_sha256"], "Forecasts differ from original Windows run"
        )
        raw.extend(
            HEADER.pack(
                r["seed"], x.n, bytes.fromhex(x.digest), bytes.fromhex(r["forecasts_sha256"])
            )
        )
        for name in NAMES:
            raw.extend(np.asarray(values[name], dtype="<f8").tobytes(order="C"))
    need(len(raw) == RAW_BYTES and read()[2] == hashes, "Changed source or witness length")
    compressed = gzip.compress(bytes(raw), compresslevel=9, mtime=0)
    need(len(compressed) < 10_000_000, "Unexpected file size")
    need(len(compressed) == GZIP_BYTES and sha(compressed) == GZIP_SHA, "Export drift")
    with FILE.open("xb") as f:
        f.write(compressed)
    print(len(raw), len(compressed), sha(compressed))


@lru_cache(maxsize=1)
def unpack(packed):
    """Read just one gzip member. Bytes-backed arrays are immutable."""
    need(len(packed) == GZIP_BYTES and sha(packed) == GZIP_SHA, "Forecasts file digest or size")
    reader = zlib.decompressobj(16 + zlib.MAX_WBITS)
    raw = reader.decompress(packed, RAW_BYTES + 1)
    need(
        reader.eof
        and not reader.unused_data
        and not reader.unconsumed_tail
        and len(raw) == RAW_BYTES
        and raw.startswith(MAGIC),
        "Forecasts archive",
    )
    result = {}
    pos = len(MAGIC)
    for _ in range(COUNT):
        need(pos + HEADER.size <= RAW_BYTES, "Forecasts header")
        seed, n, target, expected = HEADER.unpack_from(raw, pos)
        pos += HEADER.size
        end = pos + len(NAMES) * n * 3 * 8
        need(seed not in result and 0 < n <= 4096 and end <= len(raw), "Forecasts shape")
        arr = np.frombuffer(raw, dtype="<f8", count=len(NAMES) * n * 3, offset=pos).reshape(
            len(NAMES), n, 3
        )
        data = dict(zip(NAMES, arr, strict=True))
        need(
            np.isfinite(arr).all()
            and arr.min() >= 0
            and arr.max() <= 1
            and signature(data) == expected.hex(),
            "Forecasts raw signature",
        )
        result[seed] = (n, target.hex(), expected.hex(), data)
        pos = end
    need(pos == RAW_BYTES, "Forecasts extra bytes")
    return result


def original(x, record):
    need(FILE.stat().st_size == GZIP_BYTES, "Forecasts archive size")
    book = unpack(FILE.read_bytes())
    need(record["seed"] in book, "Forecasts seed")
    n, target, expected, data = book[record["seed"]]
    need(
        n == x.n
        and target == x.digest == record["inputs"]["target"]
        and record["forecasts_sha256"] == expected == signature(data),
        "Forecasts identity",
    )
    return data


def bounds(x, fit):
    """Conservative absolute allowances for two binary64 evaluations of the same weights."""
    u = 2.0**-53
    gamma = 16 * u / (1 - 16 * u)
    weights = fit["weights"]
    selected = fit["selected"]

    def mass(kind, lam):
        return np.abs(x.z) @ np.abs(np.asarray(weights[kind][str(lam)])).T

    def sigmoid(lam):
        # A 1/4-Lipschitz transformation of an 8-term scalar product.
        # Each platform gets 8u for its elementary function and scalar rounding.
        return gamma * mass("T", lam) / 2 + 16 * u

    q = sigmoid(8)
    r = mass("R", selected["R"])
    # Clipping is nonexpansive. Reserve 4u*(1+r) for the two final additions.
    tau = q[:, [0]] + 2 * gamma * r + 4 * u * (1 + r)
    return dict(
        T=sigmoid(selected["T"]),
        R=np.column_stack((q[:, 0], tau)),
        nuisance=q,
        constant=np.zeros_like(q),
    )


def compare(x, record, forecasts, *, strict):
    """Do not substitute any Windows values in local decisions or scoring."""
    reference = original(x, record)
    need(type(strict) is bool and set(forecasts) == set(NAMES), "Forecasts fields")
    error = bounds(x, record["fit"])
    largest = 0.0
    changed = 0
    bins = [0.2, 0.4, 0.6, 0.8]
    for name in NAMES:
        here, there = forecasts[name], reference[name]
        need(
            isinstance(here, np.ndarray)
            and here.shape == (x.n, 3)
            and here.dtype == np.float64
            and np.isfinite(here).all()
            and here.min() >= 0
            and here.max() <= 1,
            "Forecasts values",
        )
        distance = np.abs(here - there)
        changed += int(np.count_nonzero(distance))
        largest = max(largest, float(distance.max()))
        ok = distance <= error[name]
        if not ok.all():
            i, j = np.argwhere(~ok)[0]
            raise ValueError(
                f"Forecasts {name} seed {record['seed']} row {i} arm {j}, "
                f"error {distance[i, j]} exceeds {error[name][i, j]}"
            )
        need(
            np.array_equal(
                np.searchsorted(bins, here, side="right"),
                np.searchsorted(bins, there, side="right"),
            ),
            "Forecasts calibration bin",
        )
        if name in ("T", "R"):

            def vnd(a):
                return np.rint(1000 * (x.margin[:, None] * (a[:, 1:] - a[:, [0]]) - [4.0, 12.0]))

            need(np.array_equal(vnd(here), vnd(there)), "Forecasts rounded gains")
        if name == "T":
            need(
                np.array_equal(
                    np.argsort(here[:, 0], kind="stable"), np.argsort(there[:, 0], kind="stable")
                ),
                "Forecasts risk ordering",
            )
    match = signature(forecasts) == record["forecasts_sha256"]
    need(not strict or match, "Forecasts exact Windows replay")
    return match, changed, largest


def check(x, record, forecasts):
    return compare(x, record, forecasts, strict=sys.platform == "win32")


def main():
    import argparse
    from threadpoolctl import threadpool_limits

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--write",
        action="store_true",
        help="Reconstruct the archived file once on the original platform.",
    )
    args = cli.parse_args()
    print(NOTICE)
    with threadpool_limits(limits=1):
        if args.write:
            write()
        rows, _, hashes = read()
        need(hashes[".jsonl"] == JSONL, "Forecasts source digest")
        same = changed = 0
        maximum = 0.0
        for row in rows:
            x, _ = build(row["seed"], 2)
            exact, distinct, error = check(x, row, fields(x, row["fit"]))
            same += int(exact)
            changed += distinct
            maximum = max(maximum, error)
        need(read()[2] == hashes, "Input drift")
        print(
            dict(
                exact_required=sys.platform == "win32",
                checked=len(rows),
                exact=same,
                differing_values=changed,
                max_abs_error=maximum,
            )
        )


if __name__ == "__main__":
    main()
