"""Streaming validation for the exact export layout and event/resource accounting."""
from math import fsum

from quality.scale_trial_review import need, S, P01, DEV, STAGES, ZERO, NOTICE
from quality.scale_trial_review.common import same, registration, tag, hexid, decision
from quality.scale_trial_review.ledger import number, resource
from .storage import entries, MIB
from .books import arithmetic


def resources(done, pauses, checked, cfg):
    need(set(done) == set("head plan steps bytes metrics last_build_s check_s attempts v0_s v0_build_s "
                          "v0_check_s v0_temp_bytes elapsed_s cpu_s lp_s peak_mib".split()), "schema DONE")
    need(set(checked) == set("elapsed_s cpu_s lp_s peak_mib replay_s recheck_s".split()), "schema CHECKED")
    resource(done, cfg, "elapsed_s")
    resource(checked, cfg, "elapsed_s")
    prior = pauses[-1]["spent"] if pauses else 0.
    need(type(done["v0_temp_bytes"]) is int and done["v0_temp_bytes"] > 0
         and all(number(done[k]) for k in ("last_build_s","check_s","v0_build_s","v0_check_s","v0_s"))
         and done["v0_s"] + 1e-6 >= done["v0_build_s"] + done["v0_check_s"]
         and done["elapsed_s"] + 1e-6 >= prior + done["last_build_s"] + done["check_s"] + done["v0_s"],
         "thời lượng DONE")
    same(done["attempts"], len(pauses)+1, "số lượt")
    need(number(checked["recheck_s"]) and number(checked["replay_s"])
         and checked["replay_s"] <= checked["recheck_s"] + 1e-4
         and checked["recheck_s"] == checked["elapsed_s"] - done["elapsed_s"], "thời lượng CHECKED")
    total = checked["elapsed_s"]
    known = [s for s in pauses + [done, checked] if s["cpu_s"] is not None]
    peak = max(s["peak_mib"] for s in known)
    footprint = done["bytes"] + done["v0_temp_bytes"]
    lost = len(pauses)+2-len(known)
    need(footprint <= cfg["disk_mib"]*MIB, "quá đĩa")
    return dict(done={k: v for k,v in done.items() if k != "metrics"}, pauses=pauses, checked=checked,
                charged_s=total, seconds_remaining=cfg["seconds"]-total,
                charged_s_per_block=total/(cfg["n"]//cfg["block"]),
                recorded_peak_mib=peak, recorded_cpu_s=fsum(s["cpu_s"] for s in known),
                recorded_lp_s=fsum(s["lp_s"] for s in known), lost_attempts=lost,
                coverage="partial" if lost else "recorded", recorded_overruns=0,
                disk_bytes=footprint, disk_bytes_remaining=cfg["disk_mib"]*MIB-footprint)


def case(store, cfg, stage, i, dry, registration_pin, done, pauses, order):
    folder = f"{stage}_{i:02d}"
    blocks = cfg["n"]//cfg["block"]
    roles = ["plan"] + ["first"]*blocks + ["prices"] + ["second"]*blocks + ["summary"]
    expected = {f"{j:06d}.{ext}": False for j in range(len(roles)) for ext in ("json.gz", "anchor")}
    need(entries(store.folder/folder) == expected, "tập tệp ca")
    heads = [ZERO]
    size = 0

    def get(j):
        nonlocal size
        need(j == len(heads)-1, "thứ tự đọc")
        prefix = f"{folder}/{j:06d}"
        row = store.read(prefix + ".json.gz", roles[j])
        anchor = store.read(prefix + ".anchor", "anchor")
        size += sum(store.paths[prefix + ext][0] for ext in (".json.gz", ".anchor"))
        payload = dict(seq=j, stage=roles[j], plan_sha256=done["plan"],
                       prev=heads[-1], disclaimer=NOTICE, data=row["data"])
        head = tag(payload)
        same(row, dict(**payload, sha256=head), "chuỗi bản ghi")
        same(anchor, dict(seq=j, head=head, plan=done["plan"], disclaimer=NOTICE), "mốc bản ghi")
        heads.append(head)
        return row["data"]

    plan = get(0)
    key = plan["seed"]
    need(type(key) is int and (key == DEV[i] if dry else 2**62 <= key < 2**63), "miền định danh")
    if stage == STAGES[0]:
        order.append(key)
    else:
        need(key == order[i], "khác nhóm")
    same(plan, dict(**cfg, registration=registration_pin, stage=stage, index=i, seed=key, products=50,
                    threads=1, p01=P01, scale=S, disclaimer=NOTICE), "kế hoạch ca")
    same([done["plan"], done["steps"]], [tag(plan), len(roles)], "độ dài hoặc dấu ca")
    result = arithmetic(get, cfg, done["metrics"])
    same([done["head"], done["bytes"]], [heads[-1], size], "kết sổ hoặc kích thước")
    positions = [heads.index(t["head"]) for t in pauses]
    need(positions == sorted(positions), "lùi mốc")
    return result


def inspect(store, pin, head, commit, reviews, stage, dry):
    need(stage in STAGES and hexid(head) and hexid(commit,40), "dấu ngoài")
    stages = STAGES[:STAGES.index(stage)+1]
    need(len(reviews) == len(stages) and all(hexid(x) for x in reviews), "danh sách biên bản")
    root_entries = entries(store.folder)
    p = store.read("registration.json", "registration")
    registration(p, pin, dry)
    seq, ns, previous = 0, 0, ZERO

    def take(k, i, kinds):
        nonlocal seq, ns, previous
        row = store.read(f"{seq:05d}.event", "event")
        t, kind, data = row["time_ns"], row["kind"], row["data"]
        need(type(t) is int and t > 0 and t >= ns and kind in kinds, "mốc hoặc sự kiện")
        body = dict(seq=seq, prev=previous, registration=pin, stage=k, index=i,
                    time_ns=t, kind=kind, data=data, disclaimer=NOTICE)
        previous, ns = tag(body), t
        same(row, dict(**body, sha256=previous), "chuỗi sự kiện")
        seq += 1
        return kind, data

    cases, order, primary, totals = [], [], None, {}
    for k, review in zip(stages, reviews):
        cfg = p["stages"][k]
        count = cfg["count"]
        same(take(k, 0, ["GATE"])[1], dict(commit=commit, review=review), "phê duyệt")
        opening = seq-1
        batch = []
        for i in range(count):
            pauses = []
            spent = 0.
            while True:
                op = take(k, i, ["OPEN"])[1]
                same(op, dict(checkpoint=pauses[-1]["head"] if pauses else ZERO, attempt=len(pauses)+1),
                     "điểm tiếp tục")
                kind, data = take(k, i, ["PAUSE", "DONE"])
                if kind == "DONE":
                    batch.append((seq-1, data, pauses))
                    break
                need(set(data) == set("spent head reason peak_mib cpu_s lp_s".split())
                     and number(data["spent"]) and spent <= data["spent"] <= cfg["seconds"]
                     and (hexid(data["head"]) or data["head"] == ZERO), "tạm dừng")
                if data["reason"] == "process_lost":
                    need(all(data[f] is None for f in ("cpu_s","lp_s","peak_mib")), "mất tiến trình")
                else:
                    need(data["reason"] == "checkpoint", "nguyên nhân")
                    resource(data, cfg, "spent")
                spent = data["spent"]
                pauses.append(data)
        same(take(k, count, ["VERIFY_OPEN"])[1], {}, "mở đối chiếu")
        receipt = take(k, count, ["CHECKED"])[1]
        need(set(receipt) == {"timing","primary"} and type(receipt["timing"]) is list
             and len(receipt["timing"]) == count, "số bản đối chiếu")
        for i, (at, done, pauses) in enumerate(batch):
            stats = resources(done, pauses, receipt["timing"][i], cfg)
            item = case(store, cfg, k, i, dry, pin, done, pauses, order)
            cases.append(dict(stage=k, index=i, n=cfg["n"], done_event=at, checked_event=seq-1,
                              resources=stats, **item))
        current = cases[-count:]
        if k == STAGES[0]:
            need(len(set(order)) == count and tag(order) == p["seeds_sha256"], "dấu thứ tự")
            primary = decision([row["metrics"] for row in current], dry)
        same(receipt["primary"], primary, "thống kê")
        stats = [row["resources"] for row in current]
        totals[k] = dict(config=cfg, events=seq-opening,
                         charged_s=fsum(r["charged_s"] for r in stats),
                         recorded_lp_s=fsum(r["recorded_lp_s"] for r in stats),
                         recorded_cpu_s=fsum(r["recorded_cpu_s"] for r in stats),
                         recorded_peak_mib=max(r["recorded_peak_mib"] for r in stats),
                         lost_attempts=sum(r["lost_attempts"] for r in stats),
                         required_limit_violations=0,
                         free_over_prefix_blocks=sum(r["metrics"]["free_blocks"] for r in current),
                         blocks=sum(r["blocks"] for r in current),
                         records_bytes=sum(r["done"]["bytes"] for r in stats))
    need(previous == head and len(root_entries) == seq + len(cases) + 1, "kết sổ")
    store.check_tree()
    return dict(schema="P01-delivery-1", disclaimer=NOTICE, dry=dry,
                review="structure_and_recorded_arithmetic_only", published_review_run=False,
                registration=pin, head=head, commit=commit, reviews=reviews, stage=stage,
                primary=primary, unit="VND", resource_order=["channel_0","channel_1","channel_2","VND"],
                inventory=store.describe(), cases=cases, stages=totals)
