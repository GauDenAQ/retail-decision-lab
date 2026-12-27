"""Cross-check the approved P01 campaign against four public, LF-pinned artifacts."""
import csv
from io import StringIO
from math import fsum

from . import build as b


CLAIMS = b.HERE.parent / "quality/scale_claims"
PINS = {
    "10m-independent.json": "35ef77d721f72ee8596269e5fc30b59ca73ce48a4041b8be73edc0ffdb45a342",
    "scale-10m.json": "abadc411bbc13c654f6dfeed64e2ef51fc13e47fb17cf98e60aa65e2df0a24a0",
    "extended_cases.csv": "666d81404b61c05deb9d3b124efe9a64076053224695870a399b426cd9bc0f8f",
    "extended_claims.json": "9f9926e0589e29c2e463d86e6e6adae2732f3ed8e33dcb2085efaa5b0aef7e85",
}


def receipts():
    path = CLAIMS / "extended_cases.csv"
    b.check(path.is_file() and not path.is_symlink() and path.stat().st_size < 2**20, "cases CSV")
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    b.check(b.digest(raw) == PINS[path.name], "cases CSV SHA-256 (LF) differs")
    rows = csv.DictReader(StringIO(raw.decode("utf8")))
    b.check(len(set(rows.fieldnames)) == len(rows.fieldnames), "duplicate field")
    return (b.read_pinned(b.REPORT.with_name("10m-independent.json"), PINS["10m-independent.json"]),
            b.read_pinned(b.REPORT.with_name("scale-10m.json"), PINS["scale-10m.json"]),
            b.read_pinned(CLAIMS / "extended_claims.json", PINS["extended_claims.json"]), list(rows))


def project(row, stage, index, n, count, independent, delivery, table):
    """Return signed contributions and exact integer tick sums as decimal strings."""
    ids = dict(stage=stage, index=index, n=n)
    b.same(independent, dict(ids, **{k: row[k] for k in (
        "edges", "g0", "g1", "hit", "stopped", "prefix", "final", "free_blocks")}), "replay")
    b.same({k: delivery[k] for k in ids}, ids, "case order")
    b.same(b.metrics(delivery["metrics"], n, n // count),
           {k: row[k] for k in ("lower", "upper", "g0", "g1", "hit", "prefix", "final", "loss",
                                "free_blocks", "free_max", "search_codes", "slack", "stopped", "edges")},
           "delivery bounds")
    b.same(delivery["required_limit_violations"], 0, "contract")
    resources = delivery["resources"]
    b.same([resources[k] for k in ("charged_s", "recorded_cpu_s", "recorded_peak_mib", "disk_bytes")],
           [row["elapsed"], row["cpu"], row["peak"], row["temp"] + row["bytes"]], "resources")
    g0, g1, l, u = row["g0"], row["g1"], row["lower"], row["upper"]
    gain, reduction, drop = l["pooled"] - l["v0"], g0 - g1, u["v0"] - u["nested"]
    b.check(gain + drop == reduction and g0 > 0 and l["v0"] > 0, "campaign ratios")
    steps = delivery["gap_saved_vnd_steps"]
    b.same([delivery["blocks"], len(steps), sum(steps), delivery["gap_saved_vnd"],
            delivery["gain_pooled_vnd"], delivery["gap_saved_fraction"]],
           [count, count, reduction, reduction, gain, reduction / g0], "block accounting")
    b.check(sum(abs(b.integer(s, low=-(2**53-1))) for s in steps) < 2**53, "unsafe block total")
    b.same([table["stage"], table["disclaimer"]], [stage, b.NOTICE], "CSV source")
    fields = dict(position=index+1, n=n, blocks=count, edges=row["edges"], hit=int(row["hit"]),
                  L0_vnd=l["v0"], Lpooled_vnd=l["pooled"], Lfree_vnd=l["free"],
                  U0_vnd=u["v0"], Unested_vnd=u["nested"], Ushared_vnd=u["shared"],
                  G0_vnd=g0, G1_vnd=g1, upper_drop_vnd=drop, gap_reduction_vnd=reduction,
                  lower_gain_vnd=gain, weak_blocks=sum(s < 0 for s in steps),
                  required_violations=0, free_over_blocks=row["free_blocks"],
                  free_max_cash_vnd=row["free_max"][3], book_bytes=row["bytes"],
                  v0_temp_bytes=row["temp"], disk_bytes=row["bytes"]+row["temp"],
                  cost_of_prefix_low_vnd=row["loss"][0], cost_of_prefix_high_vnd=row["loss"][1])
    for label in ("prefix", "final"):
        b.same(table[label+"_choice"], row[label]["winner"], "fallback schedule")
        for x, k in (("L", "lower"), ("U", "upper"), ("gap", "gap")):
            fields[f"{label}_{x}_vnd"] = row[label][k+"_vnd"]
    caps = b.capacity(n)
    for k in b.SCHEDULES:
        left = row["slack"][k]
        fields[k+"_contacts"] = sum(caps[:3]) - sum(left[:3])
        fields[k+"_cash_vnd"] = caps[3] - left[3]
        for code in (1, 2):
            fields[f"{k}_code{code}"] = row["search_codes"][k][code]
        raw = table[k+"_ticks"]
        b.check(raw == str(int(raw)) and int(raw) // 10**6 == l[k], "tick floor")
    ticks = [table[k+"_ticks"] for k in ("v0", "pooled")]
    original, pooled = map(int, ticks)
    low = pooled - original - fields["v0_contacts"]
    high = pooled - original + fields["pooled_contacts"]
    fields.update(model_delta_low_ticks=low, model_delta_high_ticks=high)
    b.same({k: int(table[k]) for k in fields}, fields, "CSV amounts")
    rates = dict(lower_gain_pct=100*gain / l["v0"], gap_reduction_pct=100*(reduction / g0),
                 model_delta_low_pct=(low*100*10**9 // (original+fields["v0_contacts"])) / 10**9,
                 model_delta_high_pct=-((-high*100*10**9) // original) / 10**9)
    b.same({k: float(table[k]) for k in rates}, rates, "CSV percentages")
    b.same([float(table[k]) for k in ("seconds_charged", "cpu_s", "peak_mib", "seconds_last_build",
                                      "seconds_check", "seconds_v0", "seconds_recheck")],
           [row["elapsed"], row["cpu"], row["peak"], *row["parts"][:4]], "CSV resources")
    return dict(ticks=ticks, steps=steps)


def enrich(evidence):
    independent, delivery, summary, table = receipts()
    for source in (independent, delivery, summary):
        b.same([source["unit"], source["disclaimer"], source["primary"]],
               ["VND", b.NOTICE, b.primary(evidence["groups"][0]["rows"], False)], "source identity")
    for source in (delivery, summary):
        b.same([source["registration"], source["head"]],
               [evidence["registration"], evidence["head"]], "ledger mismatch")
    b.same([evidence["digest"], independent["verified"], independent["dry"], delivery["dry"],
            delivery["schema"], summary["schema"], summary["last_stage"], summary["positions_from"],
            summary["ticks_per_vnd"], delivery["zip"]["sha256"]],
           [b.REPORT_SHA, True, False, False, "P01-delivery-1", "scale-claims-1",
            "10m", 1, 10**6, summary["zip_sha256"]], "verification scope")
    b.same([len(evidence["groups"]), len(independent["cases"]), len(delivery["cases"]), len(table)],
           [3, 34, 34, 34], "incomplete campaign")
    offset = 0
    for slot, group in zip(b.SLOTS, evidence["groups"]):
        n = group["n"]
        cases = table[offset:offset+len(group["rows"])]
        for i, row in enumerate(group["rows"]):
            row.update(project(row, slot, i, n, n//group["block"], independent["cases"][offset+i],
                               delivery["cases"][offset+i], cases[i]))
        stage = summary["stages"][slot]
        for key in ("hit", "blocks", "edges", "weak_blocks", "lower_gain_vnd", "upper_drop_vnd",
                    "gap_reduction_vnd", "G0_vnd", "G1_vnd", "L0_vnd", "Lpooled_vnd"):
            b.same(sum(int(r[key]) for r in cases), stage["total"][key], "stage total")
        for key in ("lower_gain_pct", "gap_reduction_pct"):
            b.same(fsum(float(r[key]) for r in cases) / len(cases),
                   stage["distribution"][key]["mean"], "stage average")
        offset += len(cases)
    campaign = summary["campaign"]
    b.same([campaign[k] for k in ("cases", "sample_size", "reused_positions", "blocks", "edges")],
           [offset, 30, 4, sum(int(r["blocks"]) for r in table), independent["edges"]], "campaign units")
    b.same(sum(int(r["edges"]) for r in table), independent["edges"], "edge count")
    evidence["receipts"] = PINS.copy()
