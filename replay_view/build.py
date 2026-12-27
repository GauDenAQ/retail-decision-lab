"""Build a self-contained cost sensitivity viewer from decision replay and published scores."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
TARGET = ROOT/"docs/replay/index.html"
RESULT = ROOT/"quality/decision_replay/results.json"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
PARAMS = {"P07": (5, "greedy"), "P01": (10, "greedy"), "P13": (5, "buffered")}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def components(p, m):
    """Constant score contributions, charged units and operational signals."""
    if p == "P07":
        need(m["switch_cost_k"] == m["switches"]*18 and m["served"]+m["queued"] == 1800
             and m["late_count"] == m["served_after_due"]+m["queued"], p+" jobs")
        return [m["gross_k"]], m["switches"], [m["served"], m["served_after_due"], m["queued"]]
    if p == "P01":
        need(0 <= m["harmful"] <= m["contacts"] <= 10000
             and 0 <= m["negative_net_contacts"] <= m["contacts"]
             and len(m["loads"]) == 3 and sum(m["loads"]) == m["contacts"], p+" contacts")
        return [m["gross_k"], -m["fees_k"], -m["expected_gifts_k"], -m["shift_k"],
                -m["loss_k"]], m["contacts"], [m["harmful"], m["negative_net_contacts"]]
    need(p == "P13" and 0 <= m["machines_below_90pct"] <= 180
         and m["terminal_cost_k"] == 12*m["terminal_shortfall_bundles"]
         and m["shortage_cost_k"] == 12*m["shortage_bundles"]
         and m["shortage_bundles"]+m["fulfilled_bundles"] == m["demand_bundles"], "P13 service")
    return [-m["holding_k"], -m["transport_k"], -m["terminal_cost_k"]], m["shortage_bundles"], [
        m["fulfilled_bundles"], m["machines_below_90pct"], m["terminal_shortfall_bundles"]]

def extract(data):
    base = json.loads((ROOT/"reports/evaluation.json").read_bytes())["projects"]
    base["P13"] = json.loads((ROOT/"reports/extended/P13.json").read_bytes())
    need(data["notice"] == NOTICE and data["pairs"] == 20 and data["schedules"] == 60, "scope")
    dataset = {}
    for p, (n, ref) in PARAMS.items():
        items = data["projects"][p]["cases"]
        need(len(items) == n and len(set(x["seed"] for x in items)) == n, "seeds")
        series = []
        for row, original in zip(items, base[p]["runs"], strict=True):
            seed = row["seed"]
            if p == "P13":
                meta = original["meta"]
                codes = {k: v["kpi"] for k,v in original["methods"].items()}
                sid, raw, docs = meta["seed"], meta["data_hash"], meta["decisions"]
            else:
                codes = original["scores"]
                sid, raw, docs = original["seed"], original["input_hash"], original["decision_hashes"]
            need(seed == sid and raw == row["input_sha256"] and docs == row["decision_sha256"]
                 and set(codes) == set(row["methods"]) == {"baseline", ref, "solve"}, "evidence")
            record = {"seed": seed}
            for role, key in (("choice", "solve"), ("base", "baseline"), ("reference", ref)):
                m = row["methods"][key]
                if p == "P01":
                    need(all(m[k] == original["details"][key][k] for k in
                             ("contacts", "loads", "harmful")), "P01 contact evidence")
                parts, units, signals = components(p,m)
                score = math.fsum(parts)-units*{"P07":18,"P13":12,"P01":0}[p]
                need(all(type(k) is int and k >= 0 for k in [units, *signals])
                     and m["published_k"] == codes[key] == m["native_order_k"]
                     and abs(score-codes[key]) < 1e-7, p+" score")
                record[role] = dict(parts=parts, units=units, signals=signals, original=codes[key])
            series.append(record)
        dataset[p] = series
    return dataset


def render(result=RESULT):
    raw = result.read_bytes().replace(b"\r\n",b"\n")
    # Verified, LF-normalized decision replay. The original price does not identify
    # every input to a counterfactual, including contact counts at zero extra cost.
    need(hashlib.sha256(raw).hexdigest() ==
         "10182112c915f72c324cef19df84c7e7ccb295319f221113e6e55c38127e0d22",
         "decision replay digest")
    data = extract(json.loads(raw))
    html = (SRC/"template.html").read_text(encoding="utf-8")
    pieces = {"STYLE": "replay.css", "CALC": "model.js", "APP": "app.js"}
    replacements = {k: (SRC/name).read_text(encoding="utf8") for k,name in pieces.items()}
    replacements.update(NOTICE=NOTICE, SOURCE=hashlib.sha256(raw).hexdigest(),
                        SERIES=json.dumps(data, allow_nan=False, separators=(",",":")))
    for key,value in replacements.items():
        token = "{{"+key+"}}"
        need(html.count(token)==1, token)
        html = html.replace(token,value)
    return html.encode("utf8")


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--check", action="store_true")
    args = a.parse_args()
    actual = render()
    if args.check:
        need(actual == TARGET.read_bytes().replace(b"\r\n", b"\n"), "rebuild replay")
    else:
        TARGET.parent.mkdir(parents=True,exist_ok=True)
        TARGET.write_bytes(actual)
    print(NOTICE)
    print("20 pairs, 60 schedules", hashlib.sha256(actual).hexdigest())


if __name__ == "__main__":
    main()
