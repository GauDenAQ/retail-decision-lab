"""Reconcile the fixed P13 demonstration. No model or solver is called."""
import argparse
from decimal import Context, DivisionByZero, InvalidOperation, Overflow, ROUND_HALF_EVEN, localcontext
from hashlib import sha256
import json
from pathlib import Path
import sys
from zlib import error as CompressionError

from quality.refill_claims.data import (
    COST, Facts, H, JOINT, L, NOTICE, ROOT, SCENES, W, X, fmt, need,
)

README = Path(__file__).with_name("README.md")
N = 32
MIN_PERIODS = 29
# The shared checker pins the archive of decisions and the full first demand path.
# Pin the tabular exports and the assumptions used by this demonstration as well.
PINS = {
    "research/contingent_refill/PILOT.md": "356aed4a5cd352e0344b150dc908199e07f9b91fb9aca4c2d992bec624e0c28f",
    "research/contingent_refill/GRID.md": "d7a7053a85f26362e135d1e1a96124080ddeaabbaca526de40d242c5e31f376a",
    "research/contingent_refill/observations.csv": "ee5d05c1a4b3250e034c2b7f1e1ee3b188949c7ec38c5437ab4e7280bfeea343",
    "research/contingent_refill/diagnostics.json": "7afa2416e092a4bea96078a9f6d8b781fed2b4d619a3e3b24c4162554364cc01",
    "research/early_service/observations.csv": "23e5893890b504e3be70cf9da9c55addd016f6147f847f0fd36aa9c4806af1dc",
    "quality/contingent_review/days.csv": "30137fcd0f52998420b11e5ba648b0d81210b05067f3752e806477757a0f3550",
    "quality/contingent_review/findings.json": "fb9c24b6ec0a19d3a64021a0b3b3f4f9aeacb00d2833f1bfaea8e90b2bd35199",
    "atm_view/sample.json": "231bcf3a4229aaf250b7cbc6b2341bc105ce7d8baa1932567be6ea41450cf116",
    "reports/extended/P13.json": "2e101a38f4c8b96341b0a8aa42e243256b3f4df90cfece0afd61389e4b176b68",
}


def inputs():
    data = {}
    for name, digest in PINS.items():
        path = ROOT / name
        need(path.is_file() and not path.is_symlink(), name)
        raw = path.read_bytes().replace(b"\r\n", b"\n")
        need(sha256(raw).hexdigest() == digest, "Dấu tệp sai · " + name)
        if name in ("atm_view/sample.json", "reports/extended/P13.json"):
            data[name] = json.loads(raw)
    return data["atm_view/sample.json"], data["reports/extended/P13.json"]


def served_enough(given, requested):
    need(type(given) is type(requested) is int and requested > 0 and 0 <= given <= requested,
         "Lượng giao hoặc nhu cầu sai")
    return 100 * given >= 98 * requested


def eligible(counts, violations):
    need(set(counts) == set(SCENES) and all(type(n) is int and 0 <= n <= N for n in counts.values())
         and type(violations) is int and violations >= 0, "Đầu vào ngưỡng sai")
    return violations == 0 and min(counts.values()) >= MIN_PERIODS


def previous(archive):
    need(archive["state"] == "VERIFIED" and archive["project"] == "P13"
         and len(archive["runs"]) == 5 and archive["disclaimer"] == NOTICE, "Năm lượt P13")
    costs = []
    for r in archive["runs"]:
        need(r["violations"] == 0, "Vi phạm P13 gốc")
        vals = []
        for m in ("baseline", "solve", "buffered"):
            q = r["methods"][m]
            total = sum(q[field] for field in ("transport_k","holding_k","shortage_cost_k","terminal_cost_k"))
            need(total == -q["kpi"], "Chi phí ban đầu")
            vals.append(total)
        costs.append(vals)
    need(all(a > b > c for a,b,c in costs), "Dấu khi đổi đối chứng P13")
    return [sum(b-a for a,b,c in costs)/5, sum(b-c for a,b,c in costs)/5]


def example(facts, sample):
    need(sample["hash"] == facts.review["archive_sha256"] and sample["position"] == 1
         and sample["machine"] == 65 and sample["scene"] == H, "Mẫu minh họa")
    a,b = (facts.cards[H,m][0] for m in (W,X))
    ledger = sample["cases"][W]
    need(len(ledger["days"]) == 14 and ledger["days"] == sample["cases"][X]["days"], "Máy 65")
    for day,line in zip(ledger["days"], facts.machine, strict=True):
        target,opening,loaded,avail,asked,given,lost,end = day
        need((opening,loaded,asked,given,lost,end) == line and
             max(target,opening) == avail == opening + loaded <= ledger["capacity"], "Sổ máy 65")
    served = sum(line[3] for line in facts.machine)
    requested = sum(line[2] for line in facts.machine)
    network = [a["served_bundles"],a["demand_bundles"]]
    need(network == [ledger["network_served"],ledger["network_demand"]] and served_enough(*network)
         and [served,requested] == [ledger["served"],ledger["demand"]] and 10*served < 9*requested,
         "Chênh lệch máy và mạng")
    return dict(network=network, machine65=[served,requested], lost=[line[4] for line in facts.machine[-2:]],
                delta_served=network[0]-b["served_bundles"], delta_cost_k=a[COST]-b[COST],
                trips7_10={s:[facts.trips(s,7,10),facts.trips(s,10,14)] for s in (H,L)})


def analyse(facts):
    periods = {}
    for method in facts.methods:
        counts, weak, common = {}, {}, set(range(N))
        for scene in SCENES:
            records = facts.cards[scene,method]
            need(len(records) == N, "Thiếu kỳ")
            ok = set()
            for i,q in enumerate(records):
                passed = served_enough(q["served_bundles"],q["demand_bundles"])
                need(q["met"] is passed and type(q["below90"]) is int and 0 <= q["below90"] <= 180,
                     "Nhãn đạt hoặc số máy dưới 90%")
                if passed:
                    ok.add(i)
            counts[scene] = len(ok)
            weak[scene] = sum(records[i]["below90"] > 0 for i in ok)
            common &= ok
        # Facts rejects inventory/ledger/trip discrepancies before this point.
        # This gate is necessary only. An open gate would not certify a policy.
        periods[method] = dict(passed=counts, weak_on_pass=weak, common=len(common),
                               passes_count_gate=eligible(counts, 0))
    return periods


def check_script(text, case, original, periods, best_floor):
    def ratio(counts):
        x,y = counts
        return f"**{fmt(x,0)}/{fmt(y,0)} bó** ({fmt(100*x/y,3)}%)"

    one,two = case["lost"]
    visits = case["trips7_10"]
    need(visits[H][0] == visits[L][0], "Chốt ngày 7 khác nhau")
    checks = [
        f"**cao nhất cũng chỉ là {best_floor}/{N}**, thiếu {MIN_PERIODS-best_floor} kỳ",
        ratio(case["network"]), ratio(case["machine65"]),
        f"**{one} + {two} = {one+two} bó**",
        f"ít hơn B **{-case['delta_served']} bó** và tốn thêm **{fmt(case['delta_cost_k'],0)} nghìn đồng**",
        f"cùng chốt **{visits[H][0]} chuyến**", f"**{visits[H][1]} chuyến** khi bật tăng",
        f"**{visits[L][1]} chuyến** khi giảm kéo dài",
        f"**{fmt(-original[0],1)} nghìn đồng**", f"**{fmt(original[1],1)} nghìn đồng**",
        f"{periods[W]['common']}/{N} với A và {periods[X]['common']}/{N} với B",
    ]
    need(all(phrase in text for phrase in checks), "Số trong kịch bản")


def check():
    # All comparisons, including the shared formatting routines, use the same context.
    with localcontext(Context(prec=64, rounding=ROUND_HALF_EVEN, Emin=-999999, Emax=999999,
                              traps=[InvalidOperation, DivisionByZero, Overflow])):
        return _check()


def _check():
    sample, archive = inputs()
    facts = Facts()
    by_method = analyse(facts)
    n_pass = sum(q["passes_count_gate"] for q in by_method.values())
    best_floor = max(min(q["passed"].values()) for q in by_method.values())
    need(n_pass == 0 and best_floor == 23 and len(by_method) == 23, "Ngưỡng trong hồ sơ công bố")
    a = by_method[W]
    text = README.read_text(encoding="utf-8")
    need(NOTICE in text, "Thông báo mô phỏng")
    delta = {}
    for label,scene in zip(("Gốc","Giảm rồi bật tăng","Giảm kéo dài"),SCENES,strict=True):
        delta[scene] = [facts.delta(scene), facts.delta(scene,old=JOINT)]
        counts = [str(by_method[m]["passed"][scene]) for m in (W,X,JOINT)]
        rate = f'{a["weak_on_pass"][scene]}/{a["passed"][scene]}'
        row = [label,*counts,rate,*[fmt(x,2,True) for x in delta[scene]]]
        need(text.count("| " + " | ".join(row) + " |") == 1, "Bảng đối chứng · " + label)
    case, original = example(facts,sample), previous(archive)
    check_script(text,case,original,by_method,best_floor)
    return dict(notice=NOTICE, checked=True, decision="DỪNG Ở DIỄN TẬP",
                periods=N, required_each=MIN_PERIODS, methods=len(by_method), cleared=n_pass,
                best_minimum=best_floor, primary=a, example=case,
                operating_delta_k_A_minus_B_J=delta, original_delta_k=original)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Kiểm bằng chứng diễn tập P13, chỉ đọc")
    parser.add_argument("--check",action="store_true",help="Trả 0 nếu chứng cứ khớp, kể cả kết luận dừng")
    args = parser.parse_args(argv)
    try:
        result = check()
    except (OSError, ValueError, KeyError, TypeError, IndexError, EOFError, ArithmeticError, CompressionError) as exc:
        print(NOTICE, file=sys.stderr)
        print("P13 · Không đủ bằng chứng ·", exc, file=sys.stderr)
        return 2
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    return 0 if args.check else 3
