"""Cross-check public P10 artifacts and two budgets on the 8801 teaching fixture only."""
import csv
from hashlib import sha256
from io import StringIO
import json
from math import fsum, isclose, sqrt
from pathlib import Path
from statistics import mean, stdev
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from quality.impact import replay
from quality.uplift_confirmation.lesson import six_states

NOTICE = replay.NOTICE
UBUNTU_JOB = "https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52076492195/job/161022989954"
PINS = {
    "quality/uplift_confirmation/lesson.py": "c8971e8360d866f7f7bda113101037f672172a60b742deb0502518f46af07d86",
    "reports/dispatch/word/Dispatch_Review.docx": "daa2f7b5c2a7cfabe4d66f09d619e40d37c56a1c49f5ba50b9e43f0cf7d5f4c0",
    "reports/dispatch/word/layout.py": "b7b3e0ca1c9dc363ea3a3c6b4cdaa5c51647056b5ae37cb4021297e2bc90c316",
    "quality/uplift_confirmation/results.json": "1e98613df0d289cc65afdb43fa0149ff5c83ccc0df2a5a4b87655298c1b17807",
    "impact/golden.json": "da8b21b90e9985deda2ddb4c82f6f7b918c975d968af2063c2bbe70c0a242ca5",
    "docs/impact/examples/8801.json": "891b0e079e0d4a8660627a6c1d1f0db8934697fb2be150009713e9baf7d6fd19",
    "docs/impact/examples/8801-outcomes.json": "b1fd17f2b53629c1247ac200a6c1ea63514b3c4c7aa8082b6872aa8b5ff854c7",
}
METHODS = {"none":"Không hỗ trợ", "risk":"Nguy cơ", "ratio":"Lợi ích trên phí", "T":"T", "R":"R"}
SCENES = {"future":"Cơ sở", "shock":"Hiệu quả giảm", "null":"Không tác động"}


def require(test, label):
    if not test:
        raise ValueError(label)


def near(x, y):
    require(isclose(x, y, rel_tol=0, abs_tol=1e-6), f"Mismatch {x} vs {y}")


def checked(name):
    raw = (ROOT / name).read_bytes()
    if not name.endswith(".docx"):
        raw = raw.replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == PINS[name], name)
    return raw


def read(name):
    return json.loads(checked(name))


def budget_step(x, base):
    """Use integer gains only to select both T plans. Open outcomes after backtracking."""
    require(x["seed"] == 8801 and x["budget"] == 3_072_000, "teaching budget")
    width = x["budget"] // 4000 + 2
    best, trace = [0] * width, []
    for row in x["rows"]:
        previous = best
        best = previous.copy()
        choice = bytearray(width)
        for arm, cost, gain in ((1, 1, row["t"][0]), (2, 3, row["t"][1])):
            if gain <= 0:
                continue
            for b in range(cost, width):
                candidate = previous[b-cost] + gain
                if candidate > best[b]:
                    best[b], choice[b] = candidate, arm
        trace.append(choice)

    def backtrack(b):
        plan = []
        for choice in reversed(trace):
            a = choice[b]
            plan.append(str(a))
            b -= (0,1,3)[a]
        require(b == 0, "8801 remaining budget")
        return "".join(reversed(plan))

    old, new = backtrack(width-2), backtrack(width-1)
    require(old == base["actions"] and best[-2] == base["projection"], "base T")
    require(sha256(new.encode()).hexdigest() ==
            "8cc9ca69332d9fa7e99226279011e705f5859c3f15d1b5a707886add178a0357", "T vs JS")
    require([(a,b) for a,b in zip(old,new,strict=True) if a != b] == [("0","1")], "budget switch")
    y = read("docs/impact/examples/8801-outcomes.json")
    delta = fsum(v["margin"] * (w["future"][int(b)] - w["future"][int(a)]) -
                 ((0,4000,12000)[int(b)] - (0,4000,12000)[int(a)])
                 for v,w,a,b in zip(x["rows"],y["rows"],old,new,strict=True))
    require(best[-1] - best[-2] == 1621, "projection delta")
    near(delta,-11417.180092863739)
    return x["budget"]+4000, best[-1]-best[-2], delta


def demo():
    x, y = (read("docs/impact/examples/8801" + end + ".json") for end in ("", "-outcomes"))
    require(x["notice"] == y["notice"] == NOTICE and x["seed"] == y["seed"] == 8801, "demo")
    base = json.loads((ROOT/"research/uplift/development.jsonl").read_bytes().splitlines()[0])
    require(base["seed"] == 8801 and base["inputs"]["n"] == len(x["rows"]), "demo n")
    out = {}
    for row in read("impact/golden.json"):
        if row["seed"] != 8801:
            continue
        method, budget = row["method"], row["budget"]
        acts = list(map(int, row["actions"]))
        require(set(acts) <= {0, 1, 2} and (method,budget) not in out, "policy")
        fees = (0, 4000, 12000)
        charge = sum(fees[a] for a in acts)
        require(charge == row["spend"] <= budget, "demo fees")
        key = "r" if method == "R" else "t"
        require(sum([0,*v[key]][a] for v,a in zip(x["rows"],acts,strict=True)) == row["projection"], "forecast")
        for scene in SCENES:
            gains = []
            for v,w,a in zip(x["rows"],y["rows"],acts,strict=True):
                require(v["id"] == w["id"], "identity")
                gains.append(v["margin"] * (w[scene][a]-w[scene][0]) - fees[a])
            near(fsum(gains),row["scores"][scene])
            if budget == x["budget"]:
                require(row["actions"] == base["actions"][method], "P10 demo")
                near(fsum(gains),1000*base["environments"][scene]["methods"][method]["score_k"])
        out[method,budget] = row
    require(len(out) == 45, "golden count")
    return x, out


def verify():
    for path in PINS:
        checked(path)
    seeds, files = replay.references()
    report = json.loads(files[".json"])
    audit = read("quality/uplift_confirmation/results.json")
    require(audit["outputs_sha256_lf"] == replay.OUTPUTS and audit["notice"] == NOTICE, "cross-check")
    require(report["phase"] == "confirmation" and report["outcome"] == "negative" and
            report["contrast"] == "future R minus T, score_k", "primary")
    records = [json.loads(line) for line in files[".jsonl"].splitlines()]
    rows = list(csv.DictReader(StringIO(files[".csv"].decode())))
    require(len(rows) == 1500 and len(seeds) == len(records) == 100, "n")
    indexed = {(int(v["seed"]), v["environment"], v["method"]): v for v in rows}
    moves = [[0]*3 for _ in range(3)]
    for s, rec in zip(seeds,records,strict=True):
        n = rec["inputs"]["n"]
        require(s == rec["seed"] and rec["inputs"]["budget_k"] == 3072, "seed/budget")
        for a,b in zip(rec["actions"]["T"],rec["actions"]["R"],strict=True):
            moves[int(a)][int(b)] += 1
        for k in METHODS:
            plan = rec["actions"][k]
            require(len(plan) == n and set(plan) <= set("012"), "plan")
            cost = 4*plan.count("1") + 12*plan.count("2")
            require(cost == (0 if k == "none" else 3072), "spent")
            for c in SCENES:
                row = indexed[s,c,k]
                require(row["notice"] == NOTICE and row["frozen_sha256"] == rec["frozen_sha256"], "trace")
                entry = rec["environments"][c]["methods"][k]
                for f in ("cost_k","score_k","realized_k","ipw_k","aipw_k","online","assisted",
                          "expected_durable","contacts","harmed","forecast_k","uncovered"):
                    near(float(row[f]),entry[f])
                near(float(row["cost_k"]),cost)
                if c == "null":
                    near(float(row["score_k"]),-cost)
                if c == "shock" and k in ("R","T"):
                    require(float(row["score_k"]) < 0, "adverse outcome")
    require(moves == audit["policy_counts_T_rows_R_columns"], "matrix")
    require(sum(map(sum,moves)) == audit["unique_test_profiles"], "unique")
    panel = report["environments"]
    for c in SCENES:
        def col(k, field):
            return [float(indexed[s,c,k][field]) for s in seeds]
        for k in METHODS:
            for f in ("cost_k","score_k","online","assisted","expected_durable","harmed","contacts","uncovered"):
                near(mean(col(k,f)),panel[c]["methods"][k]["mean"][f])
        for pair, a, b in (("R_minus_T","R","T"),("T_minus_ratio","T","ratio")):
            for field in ("score_k","ipw_k","aipw_k","realized_k"):
                stats = panel[c]["contrasts"][pair][field]
                d = [v-w for v,w in zip(col(a,field), col(b,field),strict=True)]
                radius = audit["critical_99"]*stdev(d)/sqrt(len(d))
                for key,v in (("mean",mean(d)), ("sd",stdev(d)), ("low",mean(d)-radius),
                              ("high",mean(d)+radius), ("wins",sum(x>1e-8 for x in d)),
                              ("losses",sum(x< -1e-8 for x in d))):
                    near(stats[key],v)
    require(report["primary"] == panel["future"]["contrasts"]["R_minus_T"]["score_k"], "primary key")
    for k,v in report["primary"].items():
        near(v,audit["primary"][k])
    for i,g in enumerate(audit["regimes"]["future"]["strata"]):
        a,b = (panel["future"]["methods"][k]["strata"][i] for k in ("R","T"))
        near(a["score_k"]-b["score_k"],g["delta_score_k"])
        near(a["harmed"]-b["harmed"],g["delta_harmed"])
    env = (ROOT/"quality/impact/REPLAY.md").read_text("utf8")
    independent = (ROOT/"quality/uplift_confirmation/README.md").read_text("utf8")
    for phrase in ("600 lượt chọn phạt", "200 lịch tối ưu", "300 cận", "143.940 trên 1.590.684", "3,33 × 10⁻¹⁶"):
        require(phrase in independent, "independent review")
    witness = independent.split(UBUNTU_JOB,1)[-1].split("\n\n",1)[0]
    for phrase in ("81.687 trong 1.590.684", "2,22 × 10⁻¹⁶", "hai sai khác ở cột `level`",
                   "1,11 × 10⁻¹⁶", "100 danh mục, 300 kịch bản và 1.500 điểm",
                   "mọi quyết định rời rạc đều khớp"):
        require(UBUNTU_JOB in independent and phrase in witness, "Ubuntu witness")
    for label in ("3.10.7","3.13.17","2.842170943040401e-14","1.1102230246251565e-16"):
        require(label in env, "Windows witness")
    x, cases = demo()
    return report, audit, x, cases


if __name__ == "__main__":
    report, audit, x, cases = verify()
    print(NOTICE, report["primary"], len(cases))
    print("T 8801",budget_step(x, cases["T",x["budget"]]))
