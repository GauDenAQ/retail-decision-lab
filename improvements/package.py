"""Build an offline reader from a fixed set of reviewed public files."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

from .receipts.site import build as settlement


ROOT = Path(__file__).resolve().parent
SITE = ROOT.parent/"docs"/"research"
BASE = "https://github.com/GauDenAQ/retail-decision-lab"
TAG = "research-v1.0.0"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
NAME = "Research_Review_v1.0.0.zip"


def read_json(study):
    doc = json.loads((ROOT/study/"summary.json").read_bytes())
    if doc["notice"] != NOTICE:
        raise ValueError(study)
    return doc


def evidence():
    study = read_json("uplift/followup")
    pilot = study["cases"]
    if study["cautious_pass"] or any(round(pilot[k]["cautious"]["trial_hurt"]*64000) != 13913
                                      for k in ("adverse", "rebound")):
        raise ValueError("pilot conclusion changed")
    for c in pilot.values():
        if any(x["owners"] != 320000 or abs(x["value"]) > 45000 for x in c.values()):
            raise ValueError("denominator or chart scale")
    if sum(v["cautious"]["gate"] for v in pilot.values()) != 2 or len(pilot) != 5:
        raise ValueError("revisit pilot decision")
    with gzip.open(ROOT/"allocation/confirmation/scores.csv.gz", "rt", encoding="utf8") as f:
        losses = [int(r["breaches"]) for r in csv.DictReader(f)
                  if r["method"] == "fill" and r["scene"] == "change"]
    if (len(losses), sum(losses), sum(b > 0 for b in losses)) != (512, 57, 55):
        raise ValueError("revisit historical sample and scenario counts")
    r = read_json("allocation/confirmation")
    risk = {k: {m: dict(kpi=g[m]["kpi"], wins=g[m]["minus_fixed"]["wins"],
                       breaches_total=g[m]["breaches_total"]) for m in ("fixed", "paired", "fill")}
            for k, g in r["groups"].items()}
    if (r["practical_pass"] or r["risk_pass"] or
            round(r["groups"]["change"]["paired"]["fill_minus_method"]["mean"], 3) != .073 or
            r["groups"]["long_shock"]["fill"]["zero_fee_difference"] >= 0):
        raise ValueError("read changes in risk conclusions")
    search = {}
    s = read_json("knowledge/evidence")
    for k, b in s["modes"].items():
        item = b["base"]["gate"]
        if item["paired_incident_shifts"] or b["base"]["methods"]["rerank"]["shifts"] != 600:
            raise ValueError("revisit safety gate")
        search[k] = dict(saving=item["saving"], lower=item["intervals"]["saving_lower"])
    direct = read_json("knowledge/dictionary")["modes"]
    rank = json.loads((ROOT/"knowledge"/"rank_evidence.json").read_bytes())
    if rank["totals"]["base"]["rerank"]["correct_citations"] != 137356:
        raise ValueError("revisit cited sources")
    challenge = {k: sum(row["arms"]["dict_stop"]["pairs"][k] for row in direct.values())
                 for k in ("lost", "gained")}
    challenge["instant"] = rank["totals"]["base"]["rerank"]["either_at_end"]
    strict = list(read_json("knowledge/window")["modes"].values())
    challenge.update(shifts=sum(s["shifts"] for s in strict),
                     retries=sum(s["methods"]["rerank"]["window"]["retry"] for s in strict),
                     minutes=sum(s["methods"]["rerank"]["window"]["retry_minutes"] for s in strict),
                     min=min(s["window_saving"] for s in strict), max=max(s["window_saving"] for s in strict))
    challenge["late"] = sum(s["methods"]["rerank"]["lost_timely"] -
                            s["methods"]["rerank"]["gained_timely"] for s in strict)
    if challenge["late"] < 0:
        raise ValueError("revisit the direction of the delay comparison")
    data = dict(notice=NOTICE, pilot=pilot, risk=risk, search=search, challenge=challenge)
    return "const EVIDENCE = "+json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2)+";\n"


def packed():
    def web(path):
        return (SITE/path).read_text("utf8")
    data = web("evidence.js")
    if data != evidence():
        raise ValueError("refresh evidence.js with --refresh")
    page = web("index.html")
    page = page.replace('<link rel="stylesheet" href="review.css">', "<style>\n"+web("review.css")+"</style>")
    page = page.replace('<script defer src="evidence.js"></script>\n<script defer src="review.js"></script>', "")
    page = page.replace("</body>", "<script>\n"+data+web("review.js")+"</script>\n</body>")
    page = page.replace("../settlement/index.html", "Settlement.html")
    files = {}
    for ext, kind in (("docx", "word"), ("pptx", "slides")):
        local = "Decision_Review."+ext
        source = "brief/"+kind+"/"+local
        files[local] = (ROOT/source).read_bytes()
        page = page.replace(BASE+"/raw/main/improvements/"+source, local)
    page = page.replace("/tree/main/improvements", "/tree/"+TAG+"/improvements")
    a = settlement().decode("utf8").replace("https://gaudenaq.github.io/retail-decision-lab/research/", "index.html")
    a = a.replace("/tree/main/improvements", "/tree/"+TAG+"/improvements")
    a = a.replace("/blob/main/improvements", "/blob/"+TAG+"/improvements")
    for name, html in (("index.html", page), ("Settlement.html", a)):
        if NOTICE not in html or re.search(r'<(?:script|link|img)\b[^>]*(?:src|href)=', html):
            raise ValueError("unresolved assets")
        files[name] = html.encode()
    for name in ("index.html", "Settlement.html"):
        for ref in re.findall(r'href="([^"]+)"', files[name].decode()):
            if ref.startswith(("https://", "#")):
                continue
            if ref not in files:
                raise ValueError(ref)
    intro = ("Retail Decision Lab   /   Research Review 1.0\n\n"+NOTICE+
             "\n\nGiải nén toàn bộ rồi mở index.html trong trình duyệt. Đổi hướng tác động ở phần 01. "
             "So giá trị tăng thêm và tỷ lệ chủ giảm số dư trước khi xem tổng kết. "
             "Phần 02 thay cú sốc kỳ hạn. Phần 03 thay giờ trả lời và nhóm truy cập.\n\n"
             "Mở Settlement.html để thực hành ghép đơn. Báo cáo Word 5 trang và PowerPoint 9 trang "
             "trình bày bốn nghiên cứu vận hành trước. Bản HTML giới thiệu thêm ba nghiên cứu mới. "
             "Chỉ các liên kết tới kho nguồn và cổng trực tuyến cần mạng. Các liên kết trong Word trỏ đến nhánh main. Để đối chiếu phiên bản đã khóa, dùng đường dẫn cuối hướng dẫn này.\n\n"
             "Dữ liệu giả lập. Không xử lý tài khoản, không gửi quyết định và không đo kết quả kinh doanh thực.\n"+
             BASE+"/tree/"+TAG+"/improvements\n")
    files["HUONG_DAN.txt"] = intro.encode("utf8")
    files["SHA256SUMS.txt"] = "".join(hashlib.sha256(b).hexdigest()+"  "+p+"\n"
                                      for p,b in sorted(files.items())).encode()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, b in sorted(files.items()):
            info = zipfile.ZipInfo(name, (2026, 12, 29, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, b)
    with zipfile.ZipFile(buf) as z:
        if z.testzip() is not None or {n:z.read(n) for n in z.namelist()} != files:
            raise ValueError("round trip")
    return buf.getvalue()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--refresh", action="store_true")
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    print(NOTICE)
    if a.refresh:
        (SITE/"evidence.js").write_bytes(evidence().encode("utf8"))
    content = packed()
    if a.out:
        a.out.mkdir(exist_ok=True, parents=True)
        with (a.out/NAME).open("xb") as f:
            f.write(content)
    print(NAME, len(content), hashlib.sha256(content).hexdigest())
