"""Public aggregates, no draw values. Positions in tables are one-based."""
from collections import Counter
import csv
from io import StringIO
import json
from math import fsum
from statistics import median

from . import METHODS, NOTICE, SCALE, WIDTH
from .proof import require


def improvement_bounds(v0, pooled, n0, np):
    """Each item's model score is in [stored_tick, stored_tick + 1) ticks.
    Percentages round outward to a billionth of one percentage point.
    """
    require(v0 > 0 and pooled >= 0 and n0 >= 0 and np >= 0, "ratio domain")
    lo, hi = pooled-v0-n0, pooled-v0+np
    step = 10**9
    return dict(model_delta_low_ticks=lo, model_delta_high_ticks=hi,
                model_delta_low_pct=(lo*100*step//(v0+n0))/step,
                model_delta_high_pct=-((-hi*100*step)//v0)/step)


def row_data(record, extra):
    m, r = record["metrics"], record["resources"]
    P, F = m["prefix"], m["final"]
    cfg = r["done"]
    v0, pooled = m["lower"]["v0"], m["lower"]["pooled"]
    nt, nc = extra["ticks"], extra["contacts"]
    fields = dict(stage=record["stage"], position=1+record["index"], n=record["n"],
                  blocks=record["blocks"], repeated_blocks=extra["repeated_blocks"], edges=m["edges"],
                  repeated_edges=extra["repeated_edges"], hit=int(m["hit"]),
                  L0_vnd=v0, U0_vnd=m["upper"]["v0"], Lpooled_vnd=pooled, Unested_vnd=m["upper"]["nested"],
                  Lfree_vnd=m["lower"]["free"], Ushared_vnd=m["upper"]["shared"],
                  G0_vnd=m["g0"], G1_vnd=m["g1"], gap_reduction_vnd=m["g0"]-m["g1"],
                  gap_reduction_pct=100*record["gap_saved_fraction"] if m["g0"] else None,
                  upper_drop_vnd=m["tighten"][0], lower_gain_vnd=pooled-v0,
                  lower_gain_pct=100*(pooled-v0)/v0,
                  **improvement_bounds(nt["v0"], nt["pooled"], nc["v0"], nc["pooled"]),
                  prefix_choice=P["winner"], prefix_L_vnd=P["lower_vnd"], prefix_U_vnd=P["upper_vnd"],
                  prefix_gap_vnd=P["gap_vnd"], prefix_gap_pct=100*m["relative"]["prefix"],
                  final_choice=F["winner"], final_L_vnd=F["lower_vnd"], final_U_vnd=F["upper_vnd"],
                  final_gap_vnd=F["gap_vnd"], final_gap_pct=100*m["relative"]["final"],
                  cost_of_prefix_low_vnd=m["loss"][0], cost_of_prefix_high_vnd=m["loss"][1],
                  required_violations=record["required_limit_violations"],
                  free_over_blocks=m["free_blocks"], free_over_cash_blocks=extra["overshoots"][3],
                  free_over_channel_events=sum(extra["overshoots"][:3]), free_max_cash_vnd=m["free_max"][3],
                  weak_blocks=sum(x["gap_change_vnd"] < 0 for x in extra["details"]),
                  seconds_charged=r["charged_s"], seconds_per_block=r["charged_s_per_block"],
                  seconds_remaining=r["seconds_remaining"], seconds_done=cfg["elapsed_s"],
                  seconds_v0=cfg["v0_s"], seconds_last_build=cfg["last_build_s"],
                  seconds_check=cfg["check_s"], seconds_recheck=r["checked"]["recheck_s"],
                  seconds_replay=r["checked"]["replay_s"], cpu_s=r["recorded_cpu_s"],
                  lp_s=r["recorded_lp_s"], peak_mib=r["recorded_peak_mib"], book_bytes=cfg["bytes"],
                  v0_temp_bytes=cfg["v0_temp_bytes"], disk_bytes=r["disk_bytes"],
                  margin_disk_bytes=r["disk_bytes_remaining"])
    for name in METHODS:
        fields.update({f"{name}_ticks": nt[name], f"{name}_contacts": nc[name],
                       f"{name}_cash_vnd": record["n"]*2500-m["slack"][name][3],
                       f"{name}_min_cash_margin_vnd": record["min_signed_prefix_margin"][name][3],
                       f"{name}_code1": m["search_codes"][name][1],
                       f"{name}_code2": m["search_codes"][name][2]})
    return fields


def describe(rows, name):
    pairs = [(r[name],r["position"]) for r in rows if r[name] is not None]
    if not pairs:
        return None
    data = [x[0] for x in pairs]
    low, high = min(data), max(data)
    return dict(n=len(data), mean=fsum(data)/len(data), median=median(data),
                low=low, low_positions=[i for x, i in pairs if x == low],
                high=high, high_positions=[i for x, i in pairs if x == high])


def stage_stats(rows, release):
    def total(key):
        data = [r[key] for r in rows]
        return sum(data) if all(type(x) is int for x in data) else fsum(data)

    scalar_names = ("blocks repeated_blocks edges repeated_edges hit G0_vnd G1_vnd gap_reduction_vnd "
                    "upper_drop_vnd lower_gain_vnd L0_vnd Lpooled_vnd U0_vnd Unested_vnd required_violations "
                    "free_over_blocks free_over_cash_blocks free_over_channel_events weak_blocks "
                    "seconds_charged seconds_v0 seconds_last_build seconds_check seconds_done seconds_recheck "
                    "seconds_replay lp_s cpu_s book_bytes").split()
    scalar_names += [f"{name}_code{code}" for name in METHODS for code in (1,2)]
    ranges = ("G0_vnd G1_vnd gap_reduction_vnd gap_reduction_pct lower_gain_vnd lower_gain_pct "
              "model_delta_low_pct model_delta_high_pct upper_drop_vnd prefix_gap_vnd prefix_gap_pct "
              "final_gap_vnd final_gap_pct free_max_cash_vnd free_over_blocks cost_of_prefix_low_vnd "
              "cost_of_prefix_high_vnd seconds_charged seconds_remaining seconds_per_block "
              "seconds_v0 seconds_last_build seconds_recheck cpu_s lp_s peak_mib disk_bytes "
              "margin_disk_bytes v0_min_cash_margin_vnd pooled_min_cash_margin_vnd").split()
    pooled = improvement_bounds(total("v0_ticks"), total("pooled_ticks"),
                                total("v0_contacts"), total("pooled_contacts"))
    return dict(config=release["config"], total={key: total(key) for key in scalar_names},
                distribution={key: describe(rows,key) for key in ranges},
                weighted=dict(gap_reduction_pct=100*total("gap_reduction_vnd")/total("G0_vnd")
                              if total("G0_vnd") else None, lower_gain_pct=100*total("lower_gain_vnd")/total("L0_vnd"),
                              **pooled),
                positive_lower_gain=sum(r["lower_gain_vnd"] > 0 for r in rows),
                positive_even_before_rounding=sum(r["model_delta_low_ticks"] > 0 for r in rows),
                prefix_winners=dict(Counter(r["prefix_choice"] for r in rows)),
                final_winners=dict(Counter(r["final_choice"] for r in rows)),
                free_over_any=sum(r["free_over_blocks"] > 0 for r in rows),
                free_over_pct=100*total("free_over_blocks")/total("blocks"),
                positive_cost_of_prefix_proved=sum(r["cost_of_prefix_low_vnd"] > 0 for r in rows))


def outputs(source, aux):
    rows = [row_data(r, a) for r, a in zip(source["cases"], aux, strict=True)]
    csv_file = StringIO()
    writer = csv.DictWriter(csv_file, [*rows[0], "disclaimer"], lineterminator="\n")
    writer.writeheader()
    for r in rows:
        writer.writerow({**r, "disclaimer": NOTICE})
    group = {}
    for stage, reference in source["stages"].items():
        group[stage] = stage_stats([r for r in rows if r["stage"] == stage], reference)
    unique = sum(r["blocks"]-r["repeated_blocks"] for r in rows)
    campaign = dict(cases=len(rows), sample_size=30, reused_positions=len(rows)-30,
                    blocks=sum(r["blocks"] for r in rows), distinct_blocks=unique,
                    positions=sum(r["n"] for r in rows), distinct_positions=unique*WIDTH,
                    edges=sum(r["edges"] for r in rows),
                    distinct_edges=sum(r["edges"]-r["repeated_edges"] for r in rows),
                    charged_s=fsum(r["seconds_charged"] for r in rows),
                    recorded_cpu_s=fsum(r["cpu_s"] for r in rows),
                    recorded_peak_mib=max(r["peak_mib"] for r in rows),
                    records=source["inventory"]["records"], members=source["inventory"]["files"],
                    bytes=source["zip"]["bytes"])
    out = dict(disclaimer=NOTICE, schema="scale-claims-1", unit="VND", ticks_per_vnd=SCALE,
               positions_from=1, aggregate_warning="nested draws, not additional independent tests",
               scope="recorded arithmetic, no regeneration of offers or solutions",
               registration=source["registration"], head=source["head"], zip_sha256=source["zip"]["sha256"],
               last_stage=source["stage"], campaign=campaign, primary=source["primary"], stages=group)
    return {"cases.csv": csv_file.getvalue(), "claims.json": json.dumps(
        out, ensure_ascii=False, indent=2, allow_nan=False)+"\n"}
