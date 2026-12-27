"""Build an editable, local evidence brief. Run as a module from the repository root."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from statistics import mean
import json

from lxml import etree
from openpyxl import load_workbook

from quality.stress_release import release
from quality.stress_release.common import NOTICE, ROOT, require
from reports.dispatch.word.layout import (template, paragraph as p, page, sub, table, chart,
                                          caption, clean, num)

OUT = Path(__file__).with_name("Stress_Review.docx")
release.check()
A, B, C = [release.chart(k) for k in ("P02", "P03", "P13")]
M, F, S = [panel["summary"] for panel in (A, B, C)]
E = F["fixed_20bp"]
FEES = F["posthoc_base"]["full"]
SC = S["scenes"]
SHIFT = SC["shift"]["methods"]
GRID = ("0.25", "0.5", "0.625", "0.75", "1.0")
PRICES = (0, 25, 100, 250, 500)
LABELS = {1:"Tỷ lệ cân nhắc", 2:"Phụ phí năm (điểm cơ bản)", 3:"Ngày trong kỳ"}
REVERSE = sorted((r for r in C["daily"] if r["scene"]=="reversal" and r["method"]=="premium"),
                 key=lambda r:r["day"])


def plus(x):
    return num(x,2,True)


def interval(v):
    a,b = v["ci95_k"]
    return f"{num(a)} đến {num(b)}"


def profit(case, method):
    return mean(r["profit_k"] for r in A["rows"] if r["case"]==case and r["method"]==method)


def figures():
    return {
        1: ("Lãi của robust, nghìn đồng trên 1.000 hồ sơ trong 12 tháng",
            "P02, research/menu_stress/scores.csv, robust, 12 hạt và 3 tình huống.",
            ["25%","50%","62,5%","75%","100%"], ["Lãi tăng thêm (nghìn đồng)"],
            [[round(profit(c,"robust"),6) for c in GRID]], -20000,40000,10000,"0.000000"),
        2: ("Lãi theo ngày trừ lãi gộp, nghìn đồng mỗi danh mục, ba mức thưởng",
            "P03, research/funding_stress/bridge/development.json, paired.full.effect_k.",
            [str(b) for b in PRICES], ["Chênh lệch (nghìn đồng)"],
            [[round(FEES["effect_by_bp"][str(b)]["mean_k"],6) for b in PRICES]],
            -4000,4000,2000,"0.000000"),
        3: ("Cầu chưa phục vụ, số bó bình quân mỗi ngày trên 180 máy khi đảo pha",
            "P13, research/service_level/evaluation_days.csv, reversal, premium, 150 kỳ.",
            [str(x["day"]) for x in REVERSE], ["Cầu chưa phục vụ (bó)"],
            [[round(x["mean_lost"],6) for x in REVERSE]],0,800,200,"0.000000")
    }


def overview(d):
    d.add_paragraph("Khi nào nên đổi quyết định bán lẻ?", style="Title")
    p(d,"Trong ba bài toán dưới đây, phương án có điểm cao hơn vẫn có thể lỗ, còn lịch rẻ nhất "
      "có thể không đạt yêu cầu phục vụ. Trước khi chọn phương án, cần xác định ai vắng mặt "
      "trong mẫu, chi phí nào còn thiếu và điều kiện nào buộc phải dừng.")
    sub(d,"Ba câu hỏi cần đặt trước khi xem kết quả")
    table(d,["Quyết định","Kết quả chính","Điều cần kiểm tra"],[
        ["P02\nMở gói dịch vụ",f"Mức bỏ lỡ lớn nhất giảm {num(M['primary']['mean_k'])} trên 1.000 hồ sơ trong 12 tháng.",
         "Nhóm không tham gia thử có thể tạo ra bao nhiêu lãi?"],
        ["P03\nMời tái tục",f"Lãi tăng {num(F['primary']['mean_k'])} mỗi danh mục ở mức thưởng 20 điểm cơ bản.",
         "Vốn có sẵn đúng ngày cần dùng và đủ bù chi phí không?"],
        ["P13\nTiếp quỹ",f"Chi thêm {num(S['primary']['mean_k'])} cho 180 máy trong 14 ngày khi cầu còn 40%.",
         "Lịch rẻ hơn có đủ bằng chứng đạt mức phục vụ 98% không?"]
    ],[1.42,2.48,2.60],set(),"Kết quả và giới hạn theo từng quyết định",size=11.5)
    caption(d,"Đơn vị tiền là nghìn đồng. Mỗi dòng có phạm vi riêng. Nguồn quality/stress_release/summary.json, "
            "trường primary của từng bài. Không cộng ba giá trị này.")
    p(d,"Trong P02, quy tắc mới được so với cách thử rồi quyết định mở gói. P03 so lịch "
      "khớp vốn theo ngày với lịch gộp cả kỳ. P13 tính chi phí lịch tăng dự phòng (premium) "
      "trừ chi phí lịch cộng hai bó (simple), chưa tính phạt hụt tồn cuối kỳ.")
    sub(d,"Mức độ bằng chứng")
    p(d,"P02 và P03 dùng lại các danh mục phát triển. P13 chọn lịch trên 32 kỳ rồi đánh giá trên "
      "150 kỳ khác sau khi khóa lựa chọn. Đây là phép kiểm trên mẫu mới của cùng mô hình mô phỏng. "
      "Cả ba bài đều chưa có kiểm chứng thực địa.")
    p(d,"Một hạt là mã tái tạo một thị trường hoặc một mạng máy giả lập. Các phương án cùng hạt "
      "chịu cùng điều kiện, nên ta so hiệu từng cặp trước khi lấy trung bình. Các tình huống "
      "khác nhau của cùng hạt không làm tăng số quan sát độc lập.")
    sub(d,"Cách dùng báo cáo")
    p(d,"Trang 2–3 xét sai lệch chọn mẫu. Trang 4–5 tính lại lãi khi phát sinh phí bù vốn. Trang 6–7 "
      "xác định khi nào không thể chọn lịch. Trang 8 hướng dẫn kiểm lại số liệu. Các ví dụ chỉ phục vụ "
      "nghiên cứu và đào tạo, không dùng để định giá, giao dịch hay điều phối tiền thật.")


def offer(d):
    page(d,"P02. Giảm mức bỏ lỡ có bảo đảm sinh lãi?")
    p(d,"Một biểu phí dùng chung cho cả thị trường. Người chọn có thể mở gói ngay, giữ dịch vụ cũ "
      "hoặc thử rồi quyết định. Tỷ lệ cân nhắc gói, gọi là q, thay đổi từ 25% đến 100%. Phép thử "
      "chỉ hỏi người đã cân nhắc, nên tỷ lệ trả phí trong mẫu không cho biết q.")
    sub(d,"Đo phần lãi có thể bỏ lỡ")
    p(d,"Lấy lãi tốt nhất nếu biết trước thị trường, kể cả quyền không mở, trừ lãi kỳ vọng của quy tắc. "
      "Ở mỗi q, tính trung bình ba tình huống rồi chọn mức bỏ lỡ lớn nhất riêng từng hạt. "
      "Quy tắc robust chọn tỷ trọng của hai bảng để giảm mức bỏ lỡ lớn nhất theo dự báo. "
      "Bảng dưới đây dùng 12 hạt đánh giá sau khi học trên 18 hạt khác.")
    risks = M["grid_worst_regret_k"]
    table(d,["Quy tắc","Bỏ lỡ","Giảm so với option"],[
        [label,num(risks[k]),num(risks["option"]-risks[k])] for label,k in
        (("Quyền chờ cũ (option)","option"),("Giả định q = 62,5% (mid)","mid"),
         ("Một bảng cố định (pure)","pure"),("Phối hợp hai bảng (robust)","robust"))],
        [2.98,1.36,2.16],{1,2},"Mức bỏ lỡ lớn nhất bình quân của bốn quy tắc",size=11,padding=72)
    caption(d,"Nghìn đồng trên 1.000 hồ sơ trong 12 tháng. Nguồn research/menu_stress/summary.json, "
            "grid_risk_by_seed. Robust chọn ngẫu nhiên một trong hai bảng quyết định cho cả thị trường trước khi thử.")
    caption(d,"Lãi của robust theo tỷ lệ cân nhắc, nghìn đồng",lead=True,size=12)
    chart(d,figures,1,height=2.30)
    caption(d,"Nguồn research/menu_stress/scores.csv, cột score. Mỗi cột là trung bình trên ba tình huống "
            "và 12 hạt. Nhãn làm tròn đến nghìn đồng.")
    p(d,f"Ở q = 25%, robust lỗ {num(-M['robust_profit_at_25_k'])} nghìn đồng so với không mở. "
      "Chi phí thử vẫn phát sinh nếu hủy. Cần xem cả lãi tuyệt đối trước khi quyết định.")


def missing(d):
    page(d,"P02. Ai đã vắng mặt trong mẫu thử?")
    case = M["posthoc_4620"]
    p(d,"Hạt 4620 cho một phản ví dụ. Giữ cùng tỷ lệ cân nhắc 70% trong mỗi phân khúc, cùng "
      "144 phản hồi, một tháng chờ và cùng quy tắc option. Phí thử bằng 400 cộng 5 cho mỗi phản hồi, "
      "tổng cộng 1.120 nghìn đồng.")
    sub(d,"Cùng tín hiệu quan sát, lãi đổi dấu")
    table(d,["Thành phần ngoài mẫu","Tỷ lệ trả phí giữ nguyên","Lãi ròng"],[
        ["Thiếu đều 30% ở mỗi kiểu hồ sơ","Trong từng phân khúc",plus(case["regular70_k"])],
        ["Thiếu nhiều hồ sơ đóng góp lớn","Chung toàn thị trường",plus(case["thin70_k"])],
        ["Thiếu có chọn lọc, thêm điều kiện cân bằng","Trong từng phân khúc",plus(case["strict70_k"])],
    ],[3.01,2.24,1.25],{2},"Ba cấu trúc mẫu ở độ phủ 70%",size=11)
    caption(d,"Lãi kỳ vọng bình quân ba tình huống, nghìn đồng trên 1.000 hồ sơ trong 12 tháng. "
            "Nguồn quality/menu_review/evidence.json, hạt 4620, các trường regular70, thin70 và strict70.")
    p(d,"Dòng đầu và dòng cuối cho cùng phân phối số người trả phí trong từng phân khúc. "
      "Hỏi thêm người theo cách cũ giúp đo tỷ lệ chính xác hơn, nhưng vẫn không biết giá trị "
      "kinh tế của những hồ sơ chưa được hỏi.")
    other = next(r["posthoc"] for r in A["pairs"] if r["seed"]==4629)
    p(d,f"Ngay cả thứ hạng cũng có thể đảo. Ở hạt 4629, cùng tỷ lệ cân nhắc 75% và cùng tín hiệu "
      f"trong từng phân khúc, lãi robust trừ option có thể từ {plus(other['delta75_low_k'])} đến "
      f"{plus(other['delta75_high_k'])} nghìn đồng tùy thành phần ngoài mẫu.")
    caption(d,"Nguồn quality/menu_review/evidence.json, hạt 4629, delta_low và delta_high. "
            "Đây là hai cực trị khả thi, không phải khoảng tin cậy.")
    sub(d,"Có cần dùng phép rút ngẫu nhiên?")
    table(d,["Đối chứng","Giảm bỏ lỡ","Khoảng t 95%","Thắng trên 12"],[
        [label,plus(M[key]["mean_k"]),interval(M[key]),str(M[key]["positive"])]
        for label,key in (("Chờ cũ","primary"),("Điểm giữa","mid"),("Bảng cố định","pure"))],
        [1.54,1.29,2.36,1.31],{1,2,3},"Hiệu ghép cặp so với từng đối chứng",size=11,padding=80)
    caption(d,"Đơn vị như bảng trên. Hiệu dương có lợi cho robust. Nguồn quality/menu_review/evidence.json, "
            "comparisons. Các khoảng có ý nghĩa mô tả trên mẫu phát triển.")
    p(d,"Khoảng so với một bảng cố định chứa 0. Chưa có cơ sở bắt buộc rút ngẫu nhiên. "
      "Nên giữ quyền không mở và dành lần đo tiếp theo cho nhóm ngoài mẫu, mức sử dụng "
      "và chi phí phục vụ. Phản ví dụ được dựng sau khi xem kết quả, chưa cho biết tần suất xảy ra.")


def calendar(d):
    page(d,"P03. Lợi ích của vốn đến đúng ngày")
    p(d,"Hai lịch đều mời tái tục theo nhóm với cùng mức thưởng 20 điểm cơ bản năm. Lịch gộp "
      "so tổng vốn-ngày với tổng nhu cầu từng kỳ hạn. Lịch theo ngày chỉ ghi lợi ích khi vốn đã "
      "sẵn có đúng ngày và đúng kỳ hạn. Cả hai đều được chấm theo ngày.")
    sub(d,"Đối chiếu lãi sau chi phí")
    labels = (("Cơ sở","base"),("Vốn trễ 7 ngày","lag"),("Cần vốn từ ngày 31","late"),
              ("Biên thấp, vốn trễ","stress"),("Đảo biên","reversal"))
    table(d,["Tình huống","Gộp","Theo ngày","Hiệu"],[
        [label,num(E[k]["scores_k"]["bucket"]),num(E[k]["scores_k"]["dated"]),
         plus(E[k]["effect"]["mean_k"])] for label,k in labels],
        [2.15,1.45,1.51,1.39],{1,2,3},"Lãi hai lịch theo năm tình huống",size=11.5,padding=85)
    caption(d,"Nghìn đồng trên một danh mục trong toàn kỳ. Hiệu bằng lãi theo ngày trừ lãi gộp. "
            "Nguồn research/funding_stress/summary.json, scenarios. Ở hai dòng cuối, mô hình còn tăng mức tương quan "
            "giữa các quyết định tái tục.")
    eff = F["primary"]
    p(d,f"Ở cơ sở, lịch theo ngày thắng {eff['positive']}, hòa {eff['zero']} và thua {eff['negative']} lần. "
      f"Khoảng t 95% của hiệu trên 30 danh mục là {interval(eff)} nghìn đồng. Khi đảo biên, "
      f"lịch theo ngày lỗ ở {E['reversal']['negative_dated']}/30 danh mục. Cả hai lịch đều lỗ "
      "bình quân so với phương án không mời.")
    sub(d,"Vì sao dự báo tốt hơn vẫn có thể thua?")
    raw = (ROOT/"research/funding_stress/development.jsonl").read_bytes().replace(b"\r\n",b"\n")
    require(sha256(raw).hexdigest()=="9de80511203a66959fabb98d1462040dbf26b126d961d7ae505129f3c789fdea","P03")
    plans = next(row["decisions"] for row in map(json.loads,raw.splitlines()) if row["seed"]==4512)
    advantage = plans["dated"]["forecast_k"]["dated"]-plans["bucket"]["forecast_k"]["dated"]
    p(d,f"Tại hạt 4512, khi chấm cả hai lịch bằng cùng dự báo theo ngày, lịch theo ngày hơn "
      f"{num(advantage)} nghìn đồng. Khi đối chiếu kết quả thực hiện, khoản thưởng làm hiệu đổi dấu.")
    x = {r["method"]:r for r in B["rows"] if r["seed"]==4512 and r["scene"]=="base"}
    components = [("Lợi ích khớp vốn","gross_k",1),("Phí vốn dư","idle_k",-1),
                  ("Phí chuyển nội bộ","internal_cost_k",-1),("Thưởng","bonus_k",-1)]
    diff = [sign*(x["dated"][k]-x["bucket"][k]) for _,k,sign in components]
    total = x["dated"]["score_k"]-x["bucket"]["score_k"]
    require(abs(sum(diff)-total)<1e-6 and x["dated"]["contacts"]==x["bucket"]["contacts"],"4512")
    table(d,[a for a,_,_ in components]+["Hiệu ròng"],[[plus(z) for z in diff+[total]]],
          [1.53,1.13,1.70,1.05,1.09],set(range(5)),"Đóng góp vào hiệu ròng ở hạt 4512",size=10.5)
    caption(d,"Hạt 4512, cơ sở, nghìn đồng. Dấu dương gồm cả khoản tiết kiệm. Nguồn "
            "research/funding_stress/development.csv và development.jsonl, trường forecast_k.dated.")
    p(d,f"Cả hai lịch mời {x['dated']['contacts']} lượt nên phí liên hệ triệt tiêu. Phải trả thưởng "
      "trên toàn bộ tiền gửi tái tục, kể cả cho người vốn sẽ tái tục. Phần tăng thưởng vượt tiền tiết kiệm "
      "ở hai khoản phí, trong khi lợi ích khớp vốn cũng giảm.")
    p(d,"Trước khi duyệt lịch, so lãi với giữ nguyên và kiểm riêng số tiền phải bù. "
      "Một lịch lãi cao vẫn có thể cần vốn bắc cầu lâu hơn.")


def fee(d):
    page(d,"P03. Phụ phí nào làm đổi thứ hạng?")
    p(d,"Phép thử bổ sung cho phép cả hai lịch chọn mức thưởng 10, 20 hoặc 30 điểm cơ bản. "
      "Sau khi chốt lịch, xét thêm phí bù thiếu vốn trong kịch bản cơ sở. Chỉ cộng khoản này "
      "nếu biên lợi ích chưa tính phí bù. Một điểm cơ bản bằng 0,01 điểm phần trăm.")
    sub(d,"Tính trên số dư thiếu từng ngày")
    p(d,"Sau khi bù trừ giữa các kỳ hạn và trừ đệm 2% tổng gốc đủ điều kiện, cộng phần còn thiếu "
      "qua các ngày. Gọi ΔS là tổng của lịch theo ngày trừ tổng của lịch gộp, tính bằng nghìn đồng "
      "nhân ngày. Với phụ phí b điểm cơ bản năm, hiệu lãi thay đổi như sau.")
    caption(d,"Hiệu lãi sau phí = Hiệu lãi ban đầu − b × ΔS / 3.650.000",lead=True,size=12)
    full = [r for r in B["posthoc_base"] if r["grid"]=="full" and r["scene"]=="base"]
    def average(bp):
        return mean(r["dated_k"] - r["bucket_k"] -
                    bp*(r["dated_k_days"]-r["bucket_k_days"])/3650000 for r in full)
    crossing = FEES["break_even_bp"]
    require(len(full)==30 and abs(average(crossing))<1e-6 and average(237.14)>0>average(237.15),
            "P03 phí quanh điểm hòa vốn")
    p(d,f"Mẫu số bằng 365 × 10.000. Mỗi điểm phí làm lợi thế bình quân giảm "
      f"{num(-FEES['slope_k_per_bp'])} nghìn đồng. Điểm hòa vốn của mẫu xấp xỉ "
      f"{num(crossing)} điểm cơ bản. Ở 237,14 điểm, hiệu vẫn là {num(average(237.14),3,True)} nghìn "
      f"đồng. Ở 237,15 điểm, hiệu đổi dấu thành {num(average(237.15),3,True)} nghìn đồng.")
    caption(d,"Hiệu lãi bình quân theo phụ phí năm, nghìn đồng mỗi danh mục",lead=True,size=12)
    chart(d,figures,2,height=2.25)
    caption(d,"Trục ngang là điểm cơ bản năm. Nguồn research/funding_stress/bridge/development.json, "
            "paired.full.effect_k và dòng 4501. Giữ nguyên lịch và giả định bù đủ vốn từng ngày.")
    single = next(x for x in B["posthoc_base"] if x["grid"]=="full" and x["seed"]==4501)
    p(d,f"Thử riêng hạt 4501. Chênh lệch ban đầu là {plus(single['effect_k'])} nghìn đồng. "
      f"Lịch theo ngày cần bù thêm {num(-single['slope_k_per_bp']*3650000/1e6)} tỷ đồng × ngày. "
      f"Với phí 250 điểm, chênh lệch còn {plus(single['effect_k']+250*single['slope_k_per_bp'])} nghìn đồng.")
    sub(d,"Không dùng một điểm hòa vốn làm quy tắc duyệt")
    low,high = FEES["posthoc_fieller_bp"]
    value = FEES["effect_by_bp"]["250"]
    p(d,f"Tại 250 điểm, hiệu bình quân là {plus(value['mean_k'])} nghìn đồng. "
      f"Khoảng t 95% từ {interval(value)} nghìn đồng vẫn chứa 0. "
      f"Dải phí có khoảng t chứa 0 là xấp xỉ {num(low)}–{num(high)} điểm.")
    caption(d,"Nguồn quality/funding_review/evidence.json, bridge.full. Khoảng phí được suy ra bằng cách "
            "đảo điều kiện khoảng t chứa 0 trên 30 hiệu ghép cặp. Đây là hậu kiểm, không phải báo giá.")


def service(d):
    page(d,"P13. Vì sao chọn lịch đắt hơn?")
    p(d,"Khi nhu cầu còn 40% suốt hai tuần, mỗi lịch có tối đa 604 chuyến cho 180 máy. "
      "Mỗi kỳ đạt nếu số bó đã phục vụ bằng ít nhất 98% tổng cầu. Mục tiêu nghiên cứu là "
      "ít nhất 90% số kỳ đạt. Chỉ so chi phí giữa những lịch đủ bằng chứng.")
    sub(d,"Một tỷ lệ trung bình cao vẫn có thể che nhiều kỳ hụt")
    labels = (("Cộng hai bó","simple"),("Thích nghi cũ","candidate"),
              ("Tăng dự phòng","premium"),("Dự phòng cao","shield"))
    table(d,["Lịch","Chi phí","Phục vụ","Kỳ đạt","Đủ chứng cứ"],[
        [label,num(SHIFT[m]["operating_k"]),num(100*SHIFT[m]["mean_fill"],3)+"%",
         f"{SHIFT[m]['met']}/150","Có" if SHIFT[m]["eligible"] else "Chưa"] for label,m in labels],
        [1.64,1.20,1.13,1.03,1.50],{1,2,3},"Bốn lịch có chi phí bình quân thấp nhất",size=11)
    caption(d,"Bốn lịch rẻ nhất trong chín lịch. Chi phí bình quân mọi kỳ, nghìn đồng trên cả mạng trong "
            "14 ngày. Nguồn research/service_level/evaluation.json, shift, methods. Tỷ lệ phục vụ là "
            "trung bình của 150 tỷ lệ từng kỳ.")
    p(d,"Với 150 kỳ và hiệu chỉnh đồng thời cho 9 lịch × 3 tình huống, được hụt tối đa 4 kỳ. "
      "Lịch thích nghi cũ đạt 140/150 kỳ, tức hơn 90% quan sát, nhưng bằng chứng vẫn chưa đủ "
      "ở độ tin cậy chung 95% theo giả định lấy mẫu.")
    p(d,"Khi lập lịch, premium giả định mỗi bó thiếu tốn 30 nghìn đồng. Khi chấm, mọi lịch "
      "đều dùng mức 12 nghìn đồng mỗi bó thiếu, 25 nghìn đồng mỗi chuyến và 100 nghìn đồng "
      "mỗi lần sửa lịch toàn mạng.")
    sub(d,"Premium chi thêm bao nhiêu so với simple?")
    part = ("transport_k","holding_k","shortage_cost_k","revision_k")
    amounts = []
    for field in part:
        amounts.append(mean(x[field] for x in C["rows"] if x["scene"]=="shift" and x["method"]=="premium")
                       -mean(x[field] for x in C["rows"] if x["scene"]=="shift" and x["method"]=="simple"))
    effect = S["primary"]
    require(abs(sum(amounts)-effect["mean_k"])<1e-6,"P13 chi phí")
    table(d,["Chuyến đi","Giữ tồn","Bó thiếu","Sửa lịch","Tổng tăng"],
          [[plus(x) for x in amounts+[sum(amounts)]]],[1.32,1.35,1.30,1.13,1.40],
          set(range(5)),"Chênh lệch chi phí giữa premium và simple",size=11)
    costs = {(x["seed"],x["method"]): x for x in C["rows"] if x["scene"]=="shift"}
    seeds = {i for i,m in costs}
    def gap(field):
        return mean(costs[i,"premium"][field]-costs[i,"simple"][field] for i in seeds)
    eligible = {m:v["operating_k"] for m,v in SHIFT.items() if v["eligible"]}
    require(len(seeds)==150 and len(eligible)==7 and min(eligible,key=eligible.get)=="premium"
            and all(costs[i,"premium"]["operating_k"]>costs[i,"simple"]["operating_k"] for i in seeds)
            and abs(gap("full_k")-gap("terminal_cost_k")-effect["mean_k"])<1e-6,"P13 hai sổ phí")
    caption(d,"Nguồn research/service_level/evaluation.csv, shift. Chi phí premium trừ simple, "
            "nghìn đồng, bình quân cả 150 cặp. Chi phí chính chưa tính phạt hụt tồn cuối kỳ.")
    p(d,f"Premium chi nhiều hơn simple ở cả 150 kỳ. Khoảng t 95% cho phần tăng bình quân là "
      f"{interval(effect)} nghìn đồng. Riêng tiền phạt hụt tồn cuối kỳ của premium thấp hơn "
      f"{num(-gap('terminal_cost_k'))} nghìn đồng. Nếu cộng khoản phạt này, mức chi thêm còn "
      f"{num(gap('full_k'))} nghìn đồng.")
    p(d,f"Simple rẻ hơn nhưng chưa đủ bằng chứng đạt ngưỡng. Trong {len(eligible)} lịch đủ bằng chứng, "
      "premium có chi phí chính bình quân thấp nhất trên mẫu.")
    p(d,f"Toàn mạng đạt không có nghĩa mọi máy đều đạt. Trong {SHIFT['premium']['any_below90']}/150 kỳ, "
      f"ít nhất một máy phục vụ dưới 90% cầu của mình. Có {SHIFT['premium']['any_short3']} kỳ với "
      "máy thiếu từ ba ngày trở lên.")
    caption(d,"Nguồn research/service_level/evaluation.csv, shift, premium, cột below90 và machines_short3.")


def shock(d):
    page(d,"P13. Khi không lịch nào đạt yêu cầu")
    p(d,"Các lịch thích nghi chốt chung bốn ngày đầu rồi sửa trước ngày 4, 7 và 10. "
      "Khi máy cạn, lượng rút chỉ cho biết mức cầu tối thiểu. Người lập lịch chỉ thấy lượng "
      "sẵn có và lượng đã phục vụ đến hết hôm trước.")
    sub(d,"Giữ nguyên mục tiêu 98% khi đổi tình huống")
    table(d,["Nhu cầu","Phục vụ","Kỳ đạt","Lịch đủ chứng cứ","Bất khả thi"],[
        [label,num(100*SC[k]["methods"]["premium"]["mean_fill"],3)+"%",
         f"{SC[k]['methods']['premium']['met']}/150",f"{SC[k]['eligible_count']}/9",
         f"{SC[k]['impossible']['min_lost_fixed4']}/150"]
        for label,k in (("Còn 40%","shift"),("Mức gốc","base"),("40% lên 160%","reversal"))],
        [1.38,1.12,1.00,1.80,1.20],{1,2,3,4},"Mức phục vụ và cận sau bốn ngày khóa",size=11,padding=78)
    caption(d,"Hai cột số đầu là của premium. Cột cuối đếm các kỳ không thể đạt sau bốn ngày khóa, "
            "dù biết trước cầu còn lại. Nguồn research/service_level/evaluation.json, methods và limits.")
    caption(d,"Số bó thiếu bình quân theo ngày khi cầu bật tăng",lead=True,size=12)
    chart(d,figures,3,height=2.02)
    caption(d,"Lịch premium. Ngày đầu mang số 0. Nguồn research/service_level/evaluation_days.csv, "
            "reversal, tổng số bó thiếu từng ngày chia 150. Nhãn làm tròn đến một bó. Ký hiệu <1 chỉ mức bình quân dưới một bó.")
    missing = S["mean_lost_days_7_to_9_reversal_premium"]
    total = sum(x["mean_lost"] for x in REVERSE)
    p(d,f"Cầu tăng từ ngày 7 nhưng đến ngày 10 mới sửa được lịch. Riêng ngày 7–9 mất "
      f"{num(missing)} trong tổng số {num(total)} bó thiếu bình quân cả kỳ, tương đương "
      f"{num(missing/total*100,1)}%. Lịch không thể phản ứng với tín hiệu chưa quan sát được.")
    sub(d,"Điều kiện dừng")
    p(d,"Ở cầu gốc hoặc đảo pha, không chọn lịch nào trong chín lịch cho mục tiêu này. "
      "Có thể thử thay lịch bốn ngày đầu hoặc cho phép sửa sớm hơn. Nếu đổi quy tắc sau khi "
      "đã xem kết quả, cần đánh giá lại trên mẫu khác.")


def verify_page(d):
    page(d,"Người đọc có thể kiểm lại những gì?")
    p(d,"Mỗi hiệu trong báo cáo được tính từ hai phương án cùng hạt. Muốn lập khoảng t 95%, "
      "lấy trung bình các hiệu cộng và trừ phân vị t 97,5% nhân độ lệch chuẩn mẫu của hiệu "
      "chia căn bậc hai số hạt. Bậc tự do bằng số hạt trừ một.")
    table(d,["Bài","Tệp dữ liệu chính trong research/","Số dòng","Số cặp chính"],[
        [k,f,num(len(t["rows"]),0),str(t["summary"]["primary"]["n"])] for k,f,t in
        (("P02","menu_stress/scores.csv",A),("P03","funding_stress/development.csv",B),
         ("P13","service_level/evaluation.csv",C))],
        [.68,3.39,1.05,1.38],{2,3},"Bảng gốc và số cặp dùng trong khoảng t",size=11)
    caption(d,"Nguồn quality/stress_release/README.md và summary.json. Các khoảng t mô tả chênh lệch "
            "giữa hạt, không bao phủ đồng thời mọi so sánh phụ.")
    sub(d,"Kiểm tay điều kiện phục vụ của P13")
    p(d,"Nếu xác suất hụt đúng 10%, xác suất quan sát không quá 4 kỳ hụt trong 150 kỳ là 0,000548 "
      "theo phân phối nhị thức. Cho phép 5 kỳ hụt thì xác suất thành 0,001919, vượt mức "
      "0,05 / 27 ≈ 0,001852. Do đó dùng tỷ lệ phục vụ nhỏ thứ năm để xác định ngưỡng đạt.")
    cutoff = SHIFT["premium"]["through"]
    p(d,f"Khi cầu giảm, ngưỡng của premium là {cutoff}. Yêu cầu 99,04601% còn chọn được premium. "
      "Tăng lên 99,04602% thì phải chuyển sang lịch dự phòng cao. Đây là phép dò ngưỡng sau khi đo.")
    caption(d,"Nguồn quality/service_review/README.md, mục Tính độc lập từ bảng. Giữ phân số chính xác "
            "khi so ngưỡng. Không dùng phần trăm đã làm tròn để chọn lịch.")
    sub(d,"Tái lập bảng từ thư mục gốc dự án")
    p(d,"python -B -X utf8 -m quality.stress_release check\n"
      "python -B -X utf8 -m quality.stress_release chart P03")
    p(d,"Lệnh đầu đối chiếu 30 dấu tệp và tính lại bảng tổng hợp. Lệnh sau xuất dữ liệu từng hạt. "
      "Thay P03 bằng P02 hoặc P13 để đổi bài. Dừng nếu tệp sai dấu, thiếu cặp hoặc sai chi phí. "
      "Các lệnh đọc bằng chứng đã lưu, không chạy lại bộ giải.")
    caption(d,"Xem quality/menu_review, quality/funding_review và quality/service_review để kiểm sâu hơn. "
            "Các giả định thị trường, phí và nhu cầu cần bằng chứng riêng trước bất kỳ thử nghiệm thực địa nào.")


def compose():
    doc = template()
    doc.core_properties.title = "Khi nào nên đổi quyết định bán lẻ?"
    doc.core_properties.subject = "Kiểm độ nhạy của ba quyết định trên dữ liệu giả lập"
    doc.sections[0].footer.paragraphs[0].runs[0].text = (
        "Retail Decision Lab      /      Kiểm độ nhạy      /      Trang ")
    sections = (overview,offer,missing,calendar,fee,service,shock,verify_page)
    for fn in sections:
        fn(doc)
    for part in doc.part.package.parts:
        name = str(part.partname)
        if name=="/docProps/app.xml":
            root = etree.fromstring(part.blob)
            root.clear()
            etree.SubElement(root,etree.QName(etree.QName(root).namespace,"Pages")).text=str(len(sections))
            part._blob=etree.tostring(root,encoding="utf-8",xml_declaration=True)
        if name.startswith("/word/charts/chart"):
            idx = int(name.split("chart")[-1].split(".")[0])
            root = etree.fromstring(part.blob)
            for line in root.findall(".//{*}majorGridlines"):
                line.getparent().remove(line)
            if idx==3:
                root.find(".//{*}dLbls/{*}numFmt").set("formatCode",'[>=1]0;[<1]"<1"')
            for c in root.findall(".//{*}ser/{*}spPr/{*}solidFill/{*}srgbClr"):
                c.set("val",("17466A","007C75","AF4C20")[idx-1])
            part._blob=etree.tostring(root,encoding="utf-8",xml_declaration=True)
        if name.startswith("/word/embeddings/chart"):
            idx = int(name.split("chart")[-1].split(".")[0])
            wb = load_workbook(BytesIO(part.blob))
            wb.active["A1"].value=LABELS[idx]
            stream = BytesIO()
            wb.save(stream)
            part._blob=clean(stream)
    stream = BytesIO()
    doc.save(stream)
    return clean(stream)


if __name__=="__main__":
    require(not OUT.is_symlink(),"output path")
    raw=compose()
    OUT.write_bytes(raw)
    print(NOTICE,OUT.name,sha256(raw).hexdigest())
