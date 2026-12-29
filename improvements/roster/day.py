"""Inspect a synthetic day, including cases helped or harmed by a dispatch change."""

import argparse
from pathlib import Path

from .__main__ import dump, lock, HERE
from .audit import check
from .experiment import CONTROLS, NOTICE, SCENES, evaluate, stream


def inspect(seed, scene, comparator="guard110", stress=False):
    if comparator not in CONTROLS:
        raise ValueError("Unknown comparison")
    data, hidden, signature = stream(seed, scene, stress)
    methods, endings, visits = {}, {}, {}
    for name in (comparator, "proposed"):
        log, metrics = evaluate(name, data, hidden)
        endings[name] = check(data, hidden, name, log, metrics)
        per_case = [[] for _ in data["jobs"]]
        for t, staff, i in log["actions"]:
            job = data["jobs"][i]
            minutes = job["minutes"]
            attempt = len(per_case[i])
            duration = (minutes+1)//2 if attempt else minutes
            per_case[i].append(dict(start=t, end=t+duration, employee=staff,
                                    skill=(job["skill"]+attempt) % 3))
        visits[name] = per_case
        methods[name] = dict(metrics=metrics, schedule=log)
    changes = []
    for i, q in enumerate(data["jobs"]):
        if endings[comparator][i] != endings["proposed"][i]:
            changes.append(dict(job=q, change="gain" if endings["proposed"][i] else "loss",
                                visits={k: visits[k][i] for k in methods}))
    return dict(notice=NOTICE, seed=seed, scene=scene, stress=stress, input_hash=signature,
                comparison=comparator, methods=methods, changed_sla=changes)


def main():
    import json

    parser = argparse.ArgumentParser(description=NOTICE)
    parser.add_argument("seed", type=int)
    parser.add_argument("scene", choices=SCENES)
    parser.add_argument("--against", choices=CONTROLS, default="guard110")
    parser.add_argument("--stress", action="store_true")
    parser.add_argument("--out", type=Path, help="Optional synthetic dispatch log, JSON")
    args = parser.parse_args()
    if lock() != json.loads((HERE / "lock.json").read_text(encoding="utf8")):
        raise ValueError("Source differs from protocol lock")
    record = inspect(args.seed, args.scene, args.against, args.stress)
    print(NOTICE)
    print("Phương án | Điểm | Đúng hạn | Chờ trên 120 phút | Tồn | Sửa còn tồn")
    for name, row in record["methods"].items():
        m = row["metrics"]
        print(name, m["score"], m["on_time"], m["long_wait_count"], m["backlog"],
              m["repeat_pending"], sep=" | ")
    for flag, text in (("gain", "Chuyển sang đúng hạn"), ("loss", "Mất đúng hạn")):
        cases = [x["job"]["id"] for x in record["changed_sla"] if x["change"] == flag]
        print(f"{text} · {len(cases)} hồ sơ · mã của tối đa 5 hồ sơ đầu {cases[:5]}")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        dump(args.out, record)


if __name__ == "__main__":
    main()
