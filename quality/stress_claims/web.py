"""Cross-check numbers and signs returned by actual website render functions."""

from __future__ import annotations

from fractions import Fraction as F
from pathlib import Path
import re
import subprocess

from .measure import CASES, DEMAND, FEES, METHODS, NOTICE, ROOT, close, load, parse, require
from .office import need, row_check, vn


def source_checks():
    folder = ROOT / "docs/stress"
    page = (folder / "index.html").read_text(encoding="utf-8")
    need("Web", page, NOTICE, 'src="data.js"', 'src="app.js"', "P02", "P03", "P13",
         "mẫu đánh giá riêng", "chưa có xác nhận thực địa".capitalize())
    payload = (folder / "data.js").read_text(encoding="utf-8").strip()
    match = re.fullmatch(r"const RESEARCH = (\{.*\});", payload, flags=re.S)
    require(match and parse(match[1]) == load(ROOT, "quality/stress_release/summary.json"),
            "Web · data.js khác summary.json")
    return (folder / "app.js").read_text(encoding="utf-8")


def rendered():
    result = subprocess.run(["node", str(Path(__file__).with_name("website.cjs"))],
                            capture_output=True, encoding="utf8", timeout=20, check=True)
    return parse(result.stdout)


def web_number(v, signed=False):
    return vn(v, signed=signed).replace("−", "-").rstrip("0").rstrip(",")


def ci(stats):
    return "Khoảng t 95% từ " + " đến ".join(map(web_number, stats["ci95_k"])) + "."


def table(html):
    body, = re.findall(r"<tbody>(.*?)</tbody>", html)
    return [re.findall(r"<t[dh][^>]*>([^<]*)</t[dh]>", line)
            for line in re.findall(r"<tr[^>]*>(.*?)</tr>", body)]


def bars(html, series, domain=None, cutoff=None):
    # Text alone does not catch a bar whose direction, origin or comparison scale moved.
    lower, upper = min(0, *[v for _, v in series]), max(0, *[v for _, v in series])
    if domain:
        lower, upper = domain
    scale = 240 / (upper - lower)
    origin = -lower * scale
    body, = re.findall(r"<figure>(.*?)</figure>", html)
    chart = re.findall(r'<span>([^<]*)</span><svg[^>]*>(.*?)</svg><span>([^<]+)</span>', body)
    for (label, picture, shown), (name, v) in zip(chart, series, strict=True):
        require(label == name and shown == web_number(v), "Web · cột " + name)
        x, width = re.search(r'<rect x="([^"]+)" y="3" width="([^"]+)"', picture).groups()
        close(float(x), origin + scale * min(0, v), label + " · vị trí", 1e-6)
        close(float(width), abs(scale * v), label + " · độ rộng", 1e-6)
        markers = re.findall(r'<line x1="([^"]+)"', picture)
        require(len(markers) == 1 + int(cutoff is not None), "Web · vạch")
        close(float(markers[0]), origin, label + " · gốc", 1e-6)
        if cutoff is not None:
            close(float(markers[1]), origin + cutoff * scale, "Web · ngưỡng")


def check_rendered(payload, s):
    pages = payload["pages"]
    p, f, h = (s[k] for k in ("P02", "P03", "P13"))
    names = ("regular70_k", "thin70_k", "strict70_k")
    examples = p["posthoc_4620"]
    require(set(pages["P02"]) == set(names) and set(pages["P03"]) == set(CASES) and
            set(pages["P13"]) == set(DEMAND), "Web · thiếu tình huống")
    for study in pages:
        for entry in pages[study].values():
            need(study, entry["html"], NOTICE, s[study]["unit"])
    for key, item in pages["P02"].items():
        html = item["html"]
        bars(html, list(zip(("Thiếu đều", "Tỷ lệ chung", "Từng nhóm"), [examples[k] for k in names])))
        need("P02", html, "<b>" + web_number(examples[key], True) + "</b>", "4620", "70%", "144")
        for row, rule, comparison in zip(
            table(html), ("option", "mid", "pure", "robust"), ("primary", "mid", "pure", None), strict=True
        ):
            delta = web_number(p[comparison]["mean_k"], True) if comparison else "Mốc"
            row_check("P02 · giảm bỏ lỡ", row[1:], [web_number(p["grid_worst_regret_k"][rule]), delta])
            if comparison:
                need("P02 · khoảng", item["extra"], ci(p[comparison]))
    fixed = f["fixed_20bp"]
    bounds = [v["scores_k"][k] for v in fixed.values() for k in ("dated", "bucket")]
    for key, item in pages["P03"].items():
        html = item["html"]
        record = fixed[key]
        bars(html, [(label, record["scores_k"][kind]) for label, kind in [
            ("Theo ngày", "dated"), ("Gộp kỳ", "bucket"), ("Giữ nguyên", "keep")]],
             (min(bounds), max(bounds)))
        need("P03", html, "20 điểm cơ bản", str(record["worst_seed"]), ci(record["effect"]),
             "<b>" + web_number(record["effect"]["mean_k"], True) + "</b>",
             web_number(record["min_effect_k"], True) + " nghìn đồng")
        for row, name in zip(table(html), CASES, strict=True):
            scenario = fixed[name]
            row_check("Web P03 · " + name, row,
                      [pages["P03"][name]["label"], web_number(scenario["scores_k"]["dated"]),
                       web_number(scenario["scores_k"]["bucket"]), web_number(scenario["effect"]["mean_k"], True)])
    for policy, calc in f["posthoc_base"].items():
        for bp in map(str, FEES):
            html = payload["prices"][policy][bp]
            effect = calc["effect_by_bp"][bp]
            need("Web · phí " + bp, html, NOTICE, f"phí là {bp} điểm",
                 "<b>" + web_number(effect["mean_k"], True) + "</b>", ci(effect),
                 f'thắng {effect["positive"]}, hòa {effect["zero"]} và thua {effect["negative"]}')
            require(("Chưa phân biệt được dấu" in html) == (effect["ci95_k"][0] <= 0 <= effect["ci95_k"][1]),
                    "Web · ý nghĩa khoảng t " + bp)
    for key, item in pages["P13"].items():
        html = item["html"]
        scenario = h["scenes"][key]
        policies = scenario["methods"]
        bars(html, [(m, policies[m]["met"]) for m in ("simple", "candidate", "premium", "shield", "reserve")],
             (0, 150), 150-h["max_misses"])
        need("P13 · " + key, html, "98%", "90%", "27", "150",
             "<b>" + (scenario["cheapest_at_98"] or "Chưa chọn") + "</b>")
        if key == "shift":
            need("P13 · chi thêm", html, web_number(h["primary"]["mean_k"]), ci(h["primary"]))
        else:
            need("P13 · bất khả thi", html, str(scenario["impossible"]["min_lost_fixed4"]) + " kỳ")
        report = table(html)
        require(len(report) == 9 and {row[0] for row in report} == set(METHODS), "Web P13 · thiếu lịch")
        for m, amount, met, count in report:
            v = policies[m]
            row_check("P13 · " + m, [amount, met, count], [web_number(v["operating_k"]),
                      str(v["met"]), str(v["any_below90"])])
        for target, actual in zip(range(850, 1001), payload["threshold"][key], strict=True):
            # Do not read the website's frontier. Test all nine methods for every slider tick.
            pool = [(v["operating_k"], m) for m, v in policies.items()
                    if F(v["through"]) >= F(target, 1000)]
            winner = min(pool)[1] if pool else None
            require(winner == actual["method"], f"Web · {key} · {target}/1000")
            need("P13 · thanh trượt", actual["html"], web_number(target/10) + "% · " + (winner or "Chưa chọn"))
            if winner is not None:
                need("P13 · chi phí", actual["html"], web_number(policies[winner]["operating_k"]), h["unit"])
