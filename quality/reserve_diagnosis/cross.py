"""Check two archived CI probes, including binary64 rounding, with the standard library."""

from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from struct import pack
import gzip
import json

from . import CASES, NOTICE, require

HERE = Path(__file__).resolve().parent
LOGS = {
    "Windows": (
        "161040103578",
        "72556c65549ce4f0d13dda2d475dca3d717fbad15135fefa4fa383eb2c516fd1",
    ),
    "Linux": (
        "161040103831",
        "d630efe9c6180cc831aae884571b4e6a973bbf9fe9302c1f4633ae388b60e6de",
    ),
}
SAVED = {
    4206: "cb675e4fa4810a1c296a1a856de890208a3ad36e2e3c35fb081bd25465139634",
    4209: "8b35cd948ef130d2a7886c84b4ee9caa0215febbaa08a7b4b4b4a57971ec8162",
}
EXPERIMENT = "a2deec0454d60c32c40d241955e7a6497797fdfd"
RUN = 52081801232


def digest(data):
    return sha256(data).hexdigest()


def rows(system):
    job, code = LOGS[system]
    raw = (HERE / f"probe-{job}.jsonl").read_bytes().replace(b"\r\n", b"\n")
    require(digest(raw) == code, "CI extract changed")
    records = [json.loads(line) for line in raw.splitlines()]
    require(len(records) == 18, "CI incomplete")
    return records


def recorded():
    data = {}
    for seed, digest0 in SAVED.items():
        key = f"{seed - 4200:04}.json.gz"
        path = HERE.parents[1] / "research" / "reserve_trial" / "dry" / "records" / key
        raw = json.loads(gzip.decompress(path.read_bytes()))
        b = raw["body"]
        wire = json.dumps(
            b, ensure_ascii=False, separators=(",", ":"), sort_keys=True
        ).encode()
        require(
            digest(wire) == digest0 == raw["sha256"] and b["seed"] == seed,
            "dry record identity",
        )
        for item in b["plans"]:
            if item["key"] in CASES[seed]:
                data[seed, item["key"]] = item
    return data


def verify_modes(row, saved):
    prices = saved["prices"]
    require(digest(pack("<15d", *prices)) == row["prices_hash"], "resource prices")
    data = row["fraction"]
    modes = row["modes"]
    for index, j in enumerate(sorted(data, key=int)):
        item = data[j]
        a = item["A"]
        require(len(a) == 2, "two active terms expected")
        # Exact rational products of the actual binary64 inputs. Force conversion
        # to float separately for each rounded term, without invoking BLAS.
        p, q = [Fraction(prices[int(i)]) * Fraction(a[i]) for i in sorted(a, key=int)]
        terms = {
            "separate": float(p) + float(q),
            "exact": float(p + q),
            "fuse_first": float(p + float_as_ratio(q)),
            "fuse_second": float(float_as_ratio(p) + q),
        }
        for mode, value in terms.items():
            require(
                item["gain"] - value == modes[mode]["margins"][index],
                "rounding witness",
            )
        require(item["margin"] == row["native"]["margins"][index], "native margins")
    require(row["native"] == modes["native"], "native mode")
    for name, m in modes.items():
        require(
            set(m["dropped"]) <= set(saved["picks"])
            and not set(m["added"]).intersection(saved["picks"]),
            "schedule identity",
        )
    matches = {k for k, v in modes.items() if k != "native" and v == row["native"]}
    require(set(row["matching"]) == matches, "overstated match")


def float_as_ratio(value):
    return Fraction(float(value))


def environment(meta, system, requested, kernel):
    require(
        (meta["system"], meta["requested"]) == (system, requested)
        and meta["numpy"] == "2.2.6"
        and meta["scipy"] == "1.15.3",
        "runtime",
    )
    require(
        len(meta["blas"]) == 2
        and all(
            m["architecture"] == kernel and m["num_threads"] == 1 for m in meta["blas"]
        ),
        "runtime kernel",
    )


def without(mapping, *fields):
    return {k: v for k, v in mapping.items() if k not in fields}


def paired(system, logs, dry):
    auto, pinned = logs[:9], logs[9:]
    environment(
        auto[0], system, "auto", "SkylakeX" if system == "Windows" else "Haswell"
    )
    environment(pinned[0], system, "Haswell", "Haswell")
    require(
        without(auto[0], "blas", "requested")
        == without(pinned[0], "blas", "requested"),
        "uncontrolled runtime change",
    )
    require(
        [without(x, "architecture") for x in auto[0]["blas"]]
        == [without(x, "architecture") for x in pinned[0]["blas"]],
        "BLAS version mismatch",
    )
    for i, seed in ((1, 4206), (5, 4209)):
        require(
            auto[i] == pinned[i]
            and auto[i]["seed"] == seed
            and all(x == [0, 0.0] for x in auto[i]["history"].values()),
            "history",
        )
    selected = {}
    for pos in (2, 3, 4, 6, 7, 8):
        a, b = auto[pos], pinned[pos]
        key = a["seed"], a["key"]
        require(key not in selected, "duplicate case")
        selected[key] = b
        require(
            without(a, "native", "matching", "modes", "fraction")
            == without(b, "native", "matching", "modes", "fraction"),
            "LP or matrix changed",
        )
        for x in (a, b):
            verify_modes(x, dry[key])
        require(a["fraction"].keys() == b["fraction"].keys(), "fraction columns")
        for k, v in a["fraction"].items():
            require(
                without(v, "margin") == without(b["fraction"][k], "margin"),
                "partial column changed",
            )
        require(
            not b["native"]["added"]
            and not b["native"]["dropped"]
            and "separate" in b["matching"],
            "Haswell baseline",
        )
        require(
            without(a["modes"], "native", "support_tie")
            == without(b["modes"], "native", "support_tie"),
            "simulated arithmetic differs",
        )
        require(
            without(a["modes"]["support_tie"], "margins")
            == without(b["modes"]["support_tie"], "margins"),
            "tie fallback schedule",
        )
        if system == "Windows":
            target = "fuse_second" if key[0] == 4206 else "fuse_first"
            require(
                a["native"]["added"]
                and a["native"]["dropped"]
                and target in a["matching"]
                and "separate" not in a["matching"],
                "SkylakeX rounding witness",
            )
        else:
            require(a == b, "Haswell control")
    require(selected.keys() == dry.keys(), "case roster")
    return selected


def verify():
    dry = recorded()
    win = paired("Windows", rows("Windows"), dry)
    lin = paired("Linux", rows("Linux"), dry)
    local = json.loads((HERE / "witness.json").read_bytes())["identical_local_rows"]
    cells = [r for r in local if "key" in r]
    require(len(cells) == 6 and cells == list(win.values()), "development witness")
    different = []
    for key, x in win.items():
        y = lin[key]
        require(
            without(x, "A_hash") == without(y, "A_hash"),
            "Haswell cross-system mismatch",
        )
        if x["A_hash"] != y["A_hash"]:
            different.append(key)
    require(len(different) == 5, "cross-system A count")
    return dict(
        notice=NOTICE,
        commit=EXPERIMENT,
        run=RUN,
        windows_automatic_vs_pinned_changes=len(win),
        linux_automatic_vs_pinned_changes=0,
        cross_system_haswell_matching_cases=len(lin),
        different_A_hash=different,
    )


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False))
