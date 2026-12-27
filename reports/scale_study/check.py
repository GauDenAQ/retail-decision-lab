"""Cross-check the bundled P01 reports. This pass does not re-solve or regenerate offers."""
from __future__ import annotations

import csv
from hashlib import sha256
import io
import json
from math import comb
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STAGES = ("100k", "1m", "10m")
PINS = ("6550cb38d5cc9834dfb4cb7fb7bfcce5ce3191145d666f03a96dbfede608b3f1",
        "676d9d3551a3ba2b66c8cf45077b47c4f3aad19e07d6126f6204089de40cad9b",
        "838fee25b028da2401bdb67d2d3e9080fae37543")
REVIEWS = ("484a85346459359e462c78da56fcba3f9776ede98b61b23adb28f72934297d37",
           "57ddb848f1e3127650a0b509e5e199d2603f571fede1e7a8739d90f88b360ee0",
           "62e26b865fb14008a243feb23284336df8c28f0d3266afe06084cea2f89031b6")
REPORT = "abadc411bbc13c654f6dfeed64e2ef51fc13e47fb17cf98e60aa65e2df0a24a0"
ARCHIVE = "e563d8471ba9454c662ef2681b544021d218913e47f7249ff4388b77919c57fb"


def need(ok, context):
    if not ok:
        raise ValueError(context)


def raw(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def document(root, folder, name, source_key, hash_key):
    prefix = root/"reports/scale_study"/folder
    m = json.loads((prefix/"manifest.json").read_bytes())
    need(m.get("basis", m.get("study_head")) == PINS[1], "Report version")
    for source, digest in m[source_key].items():
        p = (root/source).resolve()
        need(p.is_relative_to(root.resolve()) and sha256(raw(p)).hexdigest() == digest, source)
    path = prefix/name
    need(sha256(path.read_bytes()).hexdigest() == m[hash_key], name)
    with ZipFile(path) as z:
        need(z.testzip() is None, name)
        charts = [k for k in z.namelist() if "/charts/chart" in k and k.endswith(".xml")]
        need(len(charts) == 2, "Expected two editable charts")
    return len(m[source_key])


def check(root=ROOT):
    home = root/"reports/scale_study"
    claims = root/"quality/scale_claims"
    registration = raw(root/"research/scale_trial/registration.json")
    need(sha256(registration).hexdigest() == PINS[0], "Registration")
    order = raw(home/"ordered-seeds.json")
    seeds = json.loads(order)
    need(sha256(order).hexdigest() == json.loads(registration)["seeds_sha256"], "Order")
    need(len(seeds) == len(set(seeds)) == 30 and all(
        type(x) is int and 2**62 <= x < 2**63 for x in seeds), "Seed domain")
    for stage, digest in zip(STAGES, REVIEWS, strict=True):
        need(sha256(raw(home/f"approval-{stage}.md")).hexdigest() == digest, stage)
    receipts = raw(home/"scale-10m.json")
    need(sha256(receipts).hexdigest() == REPORT, "Delivery")
    campaign = json.loads(receipts)
    audit = json.loads(raw(home/"10m-independent.json"))
    status = json.loads(raw(home/"10m-status.json"))
    stats = json.loads(raw(claims/"extended_claims.json"))
    table = list(csv.DictReader(io.StringIO(raw(claims/"extended_cases.csv").decode())))
    need((campaign["registration"], campaign["head"], campaign["commit"]) == PINS, "Pin")
    need(tuple(campaign["reviews"]) == REVIEWS, "Approvals")
    need(campaign["zip"]["sha256"] == stats["zip_sha256"] == ARCHIVE, "External ZIP")
    need(status["head"] == stats["head"] == PINS[1] and status["events"] == 77, "Head")
    need(status["ok"] is True and audit["verified"] is True, "Review")
    need(len(table) == len(audit["cases"]) == len(campaign["cases"]) == 34, "Cases")
    hits = 0
    edges = blocks = 0
    for case, other, r in zip(campaign["cases"], audit["cases"], table, strict=True):
        for key in ("stage", "index", "n"):
            need(case[key] == other[key], key)
        m = case["metrics"]
        for key in ("edges", "g0", "g1", "hit", "free_blocks", "prefix", "final"):
            need(m[key] == other[key], key)
        need(r["stage"] == case["stage"] and int(r["position"]) == case["index"]+1, "Order")
        need(case["required_limit_violations"] == int(r["required_violations"]) == 0, "Caps")
        need(int(r["edges"]) == m["edges"] and int(r["blocks"]) == case["blocks"], "Scale")
        edges += m["edges"]
        blocks += case["blocks"]
        g0 = int(r["U0_vnd"])-int(r["L0_vnd"])
        g1 = int(r["Unested_vnd"])-int(r["Lpooled_vnd"])
        gain = int(r["Lpooled_vnd"])-int(r["L0_vnd"])
        need((g0, g1, gain) == (m["g0"], m["g1"], case["gain_pooled_vnd"]), "Comparison")
        need(sum(case["gap_saved_vnd_steps"]) == g0-g1 == int(r["gap_reduction_vnd"]), "Steps")
        hit = g0 > 0 and 0 <= 5*g1 <= 4*g0 and gain >= 0
        need(m["hit"] == hit == int(r["hit"]), "Primary event")
        hits += int(case["stage"] == "100k" and hit)
    need(edges == audit["edges"] == 285915334 and blocks == 1600, "Totals")
    primary = campaign["primary"]
    need(primary == status["primary"] == audit["primary"] == stats["primary"], "Cross-check")
    need(hits == primary["hits"] == 30 and primary["confirmed"] is True, "Hits")
    need(int(primary["numerator"]) * comb(2**62, 30) ==
         int(primary["denominator"]) * comb(2**61, 30), "Exact one-sided tail")
    docs = document(root, "word", "Scale_Review.docx", "sources_sha256_lf", "sha256")
    deck = document(root, "slides", "Scale_Brief.pptx", "normalized_sha256_lf", "deck_sha256")
    return dict(notice=campaign["disclaimer"], hits=hits, ledger_cases=len(table),
                blocks=blocks, edge_visits=edges, word_sources=docs, slide_sources=deck)


if __name__ == "__main__":
    print(json.dumps(check(), ensure_ascii=False))
