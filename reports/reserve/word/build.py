"""Generate the P04 report with native Word tables and embedded Excel charts."""
from io import BytesIO
from hashlib import sha256
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

from openpyxl import load_workbook

from reports.dispatch.word.layout import template, paragraph as p, page, sub, table, chart, caption, clean, num
from .evidence import (A, B, D, L, M, N, P, SCENES, S, U, NOTICE, HERE, bad, case, cfg, checks,
                       cut, events, execution, finite, jobs, joint, manifest, observed, origin,
                       strict, proof, risk, rows, worst)

OUT = HERE/"Reserve_Review.docx"
NAMES = ("Gốc","Cầu tăng","Đảo chiều")
STRESS = [("aux_union","Luật bao"), ("aux_correlated","Cùng vùng"),
          ("aux_double_hot","Hai vùng nóng"), ("aux_more_use","Dùng thêm"), ("aux_lower_caps","Hạ trần")]
TITLE = "Dành bao nhiêu vốn cho phần bất định?"


def n(x):
    return num(x,0)


def pos(x, places=2):
    return num(x,places,True)


def pct(x, places=2):
    return num(100*x,places)+"%"


def delta(k):
    return D[k]["mean"]


def tab(d, head, body, widths, label, right=None):
    table(d,head,body,widths,set(range(1,len(widths))) if right is None else right,label,size=11.5,padding=80)


def figures():
    return {
        1: ("Điểm theo vùng trừ điểm đệm đều, nghìn đồng mỗi danh mục trong 12 tháng",
            "P04, reports/reserve/evidence/scores.csv, base, shift, reversal. Trung bình hiệu theo cặp.",
            list(NAMES),["Chênh lệch (nghìn đồng)"],[[round(delta(k),6) for k in SCENES]],0,180,30,"0.000000"),
        2: ("Tỷ lệ vượt vốn khi đổi giả định, phần trăm số lượt phụ",
            "P04, scores.csv, aux_union, aux_correlated, aux_double_hot, aux_more_use, aux_lower_caps.",
            [v for _,v in STRESS],["Đệm đều (%)","Theo vùng (%)"],
            [[round(100*M[a][k],6) for k,_ in STRESS] for a in (A,B)],0,36,6,"0.000000")
    }


def opening(d):
    d.add_paragraph(TITLE,style="Title")
    p(d,"P04 so sánh hai cách giữ vốn khi xem xét tăng hạn mức. Trên cùng ",n(N),
      " danh mục giả lập, phân bổ theo vùng tăng điểm bình quân nhưng cũng làm tăng số vốn thiếu ở những lượt bất lợi nhất.")
    sub(d,"Cả hai phép kiểm đã định trước đều đạt")
    tab(d,["Kết quả bình quân hoặc số lần","Đệm đều","Theo vùng","Hiệu"],[
        ["Điểm kinh tế",num(M[A]["score"]),num(M[B]["score"]),pos(P["mean"])],
        ["Vốn để lại khi lập kế hoạch",num(M[A]["reserve_pct"])+"%",num(M[B]["reserve_pct"])+"%",
         pos(delta("reserve_pct"))],
        ["Số danh mục vượt vốn",str(risk[A]["events"]),str(risk[B]["events"]),pos(risk[B]["events"]-risk[A]["events"],0)],
        ["Thiếu ở đuôi 5% trong phép thử phụ",num(M[A]["aux_es95_k"]),num(M[B]["aux_es95_k"]),pos(delta("aux_es95_k"))]
    ],[2.72,1.29,1.29,1.2],"Kết quả P04")
    caption(d,"Đơn vị tiền trong toàn báo cáo là nghìn đồng trên một danh mục 3.000 hồ sơ trong 12 tháng. "
            "Hiệu lấy theo vùng trừ đệm đều. Hiệu tỷ lệ tính theo điểm phần trăm. Nguồn P04, summary.json, methods, gates và paired.")
    sub(d,"Quyết định nào có thể bảo vệ?")
    p(d,f"Cả hai phương án có số lần vượt vốn không quá {cut}. Với điều kiện này, cận dưới một phía 95% "
      f"của lợi thế điểm theo vùng là {num(L)} nghìn đồng. Phương án theo vùng thắng {P['wins']} lần "
      f"và thua {P['losses']} lần, không có lần hòa.")
    p(d,"Có thể giữ phương án theo vùng để nghiên cứu tiếp. Trước khi cân nhắc ứng dụng, cần xác định "
      "số vốn thiếu tối đa có thể bù trong một lần. Hai phương án cùng qua ngưỡng tần suất vẫn có thể "
      "đòi hỏi lượng vốn bù rất khác nhau.")
    sub(d,"Tìm bằng chứng ở đâu?")
    p(d,"Trang 2–4 giải thích cách chọn và chấm. Trang 5–7 xét các ca thua, rủi ro đuôi và thay đổi giả định. "
      "Trang 8–9 truy dấu kết quả trên máy tính. Trang 10 dành cho buổi bảo vệ.")
    caption(d,"Nghiên cứu độc lập trên dữ liệu tổng hợp. Kết quả không xác nhận thành tích của tổ chức "
            "hoặc cá nhân, không dùng để ra quyết định tín dụng với người thật.")


def plan(d):
    page(d,"Quyết định được chốt trước khi biết nhu cầu")
    p(d,f"Đầu kỳ, P04 chỉ xét hồ sơ có hạn mức dương, thu nhập trừ chi tiêu từ {n(cfg['min_surplus'])} nghìn đồng "
      f"và xác suất vỡ nợ dự báo không quá {pct(cfg['max_pd'],1)}. Mỗi hồ sơ có thể giữ nguyên, "
      "chuyển rà soát hoặc nhận một mức tăng.")
    p(d,f"Hai mức tăng thử là {pct(cfg['low'],0)} và {pct(cfg['high'],0)} hạn mức cũ, làm tròn xuống theo bội "
      f"100 nghìn đồng. Mức tăng phải dương, không quá 1,5 lần phần thu nhập còn dư và không đẩy "
      f"hạn mức mới quá {num(cfg['max_ratio'],1)} lần thu nhập.")
    tab(d,["Giới hạn khi lập kế hoạch","Trần","Cách áp dụng"],[
        ["Vốn toàn danh mục","165.000","Tổng vốn dự báo của các khoản được chọn."],
        ["Vốn mỗi vùng","51.150","Kiểm riêng cả bốn vùng."],
        ["Tổn thất kỳ vọng (EL)","15.000","Kiểm trước khi chấm biến động."],
        ["Năng lực rà soát","60 lượt","Rà soát không dùng vốn tăng hạn mức."],
    ],[2.05,1.05,3.40],"Ràng buộc danh nghĩa",{1})
    sub(d,"Hai cách chuẩn bị cho cùng một cú sốc")
    p(d,"Đệm đều (scalar) giảm cùng tỷ lệ trên trần tổng và trần vùng. Dãy thử có 21 mức, từ 18% xuống 8%, "
      "cách nhau 0,5 điểm phần trăm. Mức càng thấp, danh mục càng có thể dùng nhiều vốn.")
    p(d,"Theo vùng (conditional) tính mức sử dụng kỳ vọng có chặn tại 100%, lần lượt giả sử từng vùng nóng. "
      "Hệ số nhu cầu là 1,45 ở vùng nóng và 1,20 ở ba vùng còn lại. Tham số dịch chuyển trên thang log "
      "đi từ 0,30 xuống 0,10. Dãy này có 21 mức. Mỗi mức kiểm trần tổng ở cả bốn vị trí và trần từng vùng khi chính nó nóng.")
    sub(d,"Ba thời điểm cần phân biệt")
    p(d,"Trước khi chạy, điều phối cam kết thứ tự mã và khóa nguồn. Trước hiệu chỉnh, bộ lập kế hoạch "
      "chốt 42 phương án cùng một phương án dự phòng giả sử mọi khoản đều dùng tối đa. "
      "Sau hiệu chỉnh, chốt danh sách hành động cuối rồi mới chấm.")
    p(d,"Bộ chọn không nhận mã ngẫu nhiên, vùng nóng khi chấm hay dữ liệu chấm. Khi đổi tình huống, bộ chọn không được "
      "đổi quyết định. Phần vượt sau cú sốc được ghi riêng. Vi phạm trần ngay lúc lập sẽ khiến lô bị dừng.")
    caption(d,"Nguồn projects/P04/model.py và research/reserve_trial/PROTOCOL.md. "
            "SCHEMA.md mô tả hai dấu plans_hash và selected_hash.")


def gate(d):
    page(d,"Hai ngưỡng đếm dùng ở hai thời điểm")
    p(d,"Trong một lượt, ta thử cả bốn vị trí của vùng nóng. Với từng vị trí, lấy số lớn hơn giữa "
      "vốn vượt trần toàn danh mục và tổng phần vượt dương của từng vùng. Gọi kết quả là E. "
      "Cách lấy số lớn hơn tránh tính hai lần cùng một khoản thiếu.")
    p(d,"Lấy E lớn nhất qua bốn vị trí. Nếu vượt 0,0000001 nghìn đồng thì ghi đúng một biến cố cho lượt đó. "
      "Luật bao dùng cùng một biến ngẫu nhiên chuẩn Z và chọn giá trị lớn hơn giữa 0,095Z và 0,15Z. Cách này lấy mức bất lợi nhất "
      "trong cả khoảng hệ số từ 0,095 đến 0,15 nếu các thành phần khác giữ nguyên.")
    tab(d, ["Thời điểm","Mẫu","Quy tắc đã chốt"],[
        ["Hiệu chỉnh một danh mục","1.024 lượt","Duyệt từ mức chặt nhất. Dừng dãy khi lần đầu đếm trên 37 lượt vượt."],
        ["Chấm rủi ro toàn lô",f"{n(N)} danh mục",f"Mỗi danh mục có một lượt mới. Cả hai cách đều phải có tối đa {cut} biến cố."],
    ],[1.93,1.36,3.21],"Hai ngưỡng đếm",set())
    p(d,"Trong các mức đạt trước lần dừng và phương án dự phòng, chọn điểm dự báo cao nhất, nếu hòa thì lấy "
      "phương án đứng trước. Dãy theo vùng chọn dự phòng ở ",str(S["fallback_counts"][B]),
      " danh mục, dãy đệm đều ở ",str(S["fallback_counts"][A])," danh mục. Tất cả đều được chấm.")
    sub(d,"Cổng rủi ro kiểm từng cách so với mốc 5%")
    tab(d,["Phương án","Số biến cố","Tỷ lệ mẫu","p một phía","Cận trên 95%"],
        [[name,risk[a]["events"],pct(risk[a]["events"]/N),num(risk[a]["p"],6),pct(risk[a]["upper95"],3)]
         for a,name in [(A,"Đệm đều"),(B,"Theo vùng")]],
        [1.38,1.15,1.15,1.29,1.53],"Xác suất vượt vốn")
    p(d,"Mỗi cận trên nhị thức áp dụng riêng cho một phương án. Cả hai đều dưới 5% nên được kiểm tiếp "
      "về kinh tế. Phép kiểm này không đòi hai cách độc lập và cũng không chứng minh rủi ro bằng nhau.")
    caption(d,"Nguồn PROTOCOL.md, Quy tắc kết luận. summary.json, gates.risk và fallback_counts. "
            "Khi hiệu chỉnh, mức kiểm 2,5% mỗi dãy kiểm soát sai số chung ở mức 5% cho một danh mục. "
            "Bảo đảm đó không áp dụng đồng thời cho cả lô. Khi xác nhận, mỗi cách được kiểm ở mức 5%.")


def economics(d):
    page(d,"Điểm tăng đến từ thu ròng và phí giữ vốn")
    p(d,"Điểm S = G − 0,02H − E. Thu ròng G đã trừ tổn thất kỳ vọng một lần. H là phần vốn dự báo "
      "chưa dùng so với trần gốc. Phí giữ vốn bằng 2% của H. E đo phần thiếu trong tình huống đang chấm.")
    tab(d,["Khoản mục","Đệm đều","Theo vùng","Hiệu"],[
        [label,num(M[A][key],digits),num(M[B][key],digits),pos(delta(key),digits)]
        for key,label,digits in (("avg_net_k","Thu ròng G",2),("fee_k","Phí giữ vốn",2),
                                 ("avg_shortfall_k","Thiếu vốn E",3),("score","Điểm S",2))],
        [2.0,1.55,1.55,1.4],"Phân rã điểm")
    p(d,f"Thu tăng {num(delta('avg_net_k'))}, phí giảm {num(-delta('fee_k'))} và số vốn thiếu tăng "
      f"{num(delta('avg_shortfall_k'),3)} nghìn đồng. Dùng số chưa làm tròn, ta được hiệu {pos(P['mean'])}.")
    caption(d,"Lợi thế theo vùng ở ba tình huống, nghìn đồng mỗi danh mục",lead=True,size=12)
    chart(d,figures,1,height=1.92)
    caption(d,"Nguồn scores.csv, base, shift và reversal. Cột làm tròn đến nghìn đồng. Cầu tăng dùng hệ số "
            "1,45 ở vùng nóng và 1,20 ở nơi khác. Đảo chiều dùng 0,55 và 0,80. Cả ba giữ cùng vùng nóng và dùng luật gốc với hệ số chung 0,095, không dùng luật bao.")
    p(d,f"Với mỗi danh mục, lấy trung bình ba hiệu điểm. Độ lệch chuẩn của {n(N)} hiệu này là {num(P['sd'])}, "
      f"sai số chuẩn là {num(P['se'])}. Khi phương sai mẫu dương, cổng kinh tế yêu cầu "
      f"cận dưới t ghép cặp một phía 95% lớn hơn 0. Cận tính được là {num(L)} nghìn đồng. "
      f"Đây là phép kiểm xấp xỉ trên {n(N)} cặp. Ba tình huống trong một cặp dùng chung nhiễu.")


def examples(d):
    page(d,"Khi nào phương án tăng điểm vẫn vượt trần?")
    p(d,"Hai phương án cùng chịu một cú sốc kiểm rủi ro trên từng danh mục. Ghép theo vị trí giúp "
      "thấy những lần chỉ một phương án vượt trần. Mỗi dòng dưới đây là một nhóm danh mục.")
    tab(d,["Đệm đều","Theo vùng","Số danh mục"],[
        ["Vượt" if a else "Trong trần","Vượt" if b else "Trong trần",n(events[a,b])]
        for a,b in ((0,0),(1,1),(0,1),(1,0))],[2.2,2.1,2.2],"Đối chiếu biến cố",{2})
    sub(d,f"Vị trí {bad+1} tăng điểm kèm rủi ro vượt trần")
    p(d,f"Có {events[0,1]} danh mục mà chỉ phương án theo vùng vượt trần. Trong nhóm này, ta chọn sau khi chấm một ca tăng điểm "
      "có mức tăng thiếu ở đuôi lớn nhất. Điểm kinh tế và biến cố rủi ro đến từ hai phép chấm khác nhau.")
    tab(d,["Chỉ tiêu","Đệm đều","Theo vùng","Hiệu"],
        [[label,num(rows[A][bad][k]),num(rows[B][bad][k]),pos(rows[B][bad][k]-rows[A][bad][k])]
         for k,label in (("score","Điểm kinh tế"),("aux_es95_k","Thiếu ở đuôi 5%"),("reserve_pct","Vốn để lại (%)"))],
        [2.12,1.47,1.47,1.44],"Phản ví dụ vừa tăng điểm vừa tăng thiếu")
    caption(d,"Nguồn scores.csv, index, event, score, aux_es95_k và reserve_pct. Hiệu tỷ lệ tính theo điểm phần trăm. "
            "Vị trí bắt đầu từ 1. Hai ca trên trang này được chọn để giải thích, không đại diện cho toàn lô.")
    sub(d,f"Vị trí {worst+1} mất điểm nhiều nhất")
    p(d,f"Quy tắc theo vùng chọn phương án dự phòng. Điểm chỉ còn {num(rows[B][worst]['score'])}, "
      f"so với {num(rows[A][worst]['score'])} của đệm đều, thấp hơn {num(-U[worst])} nghìn đồng. "
      "Cả hai đều trong trần ở lượt kiểm chính.")
    p(d,f"Trên toàn lô, trung vị hiệu là {pos(P['median'])}, phân vị 10% là {pos(P['p10'])}. "
      f"Nếu bỏ 1% hiệu lớn nhất theo trị tuyệt đối thì trung bình là {pos(P['trimmed_mean'])}. "
      "Phép kiểm chính giữ nguyên cả những ca thua này.")


def tail(d):
    page(d,"Các lần thiếu nặng đòi hỏi bao nhiêu vốn bù?")
    p(d,"Mỗi danh mục có thêm 2.048 lượt chẩn đoán riêng theo luật bao. Giữ nguyên quyết định đã chốt. "
      "Ở từng danh mục, xếp số vốn thiếu từ lớn xuống nhỏ, cộng 102 số đầu và 40% số thứ 103, rồi chia "
      "cho 102,4. Đó là mức thiếu bình quân của 5% lượt xấu nhất, kể cả số 0 nếu có.")
    sub(d,"Giảm áp lực từng vùng nhưng tăng áp lực tổng")
    tab(d,["Đại lượng phụ","Đệm đều","Theo vùng","Hiệu"],[
        [label,pct(M[A][k],3),pct(M[B][k],3),pos(100*delta(k),3)]
        for k,label in [("aux_union","Vượt tổng hoặc vùng"),("aux_total","Vượt tổng")]
        + [(f"aux_region{i}",f"Vượt tại vùng {i} khi nóng") for i in range(4)]
    ],[2.65,1.26,1.32,1.27],"Tỷ lệ vượt trong chẩn đoán")
    caption(d,"Nguồn summary.json, methods.aux_total, aux_region0–3, aux_union. Hiệu tính theo điểm phần trăm. "
            "Một lần có thể vượt nhiều trần nên không cộng tỷ lệ các hàng.")
    tab(d,["Thiếu vốn, nghìn đồng","Đệm đều","Theo vùng","Hiệu","SE hiệu"],[
        [label,num(M[A][k]),num(M[B][k]),pos(delta(k)),num(D[k]["se"])]
        for k,label in (("aux_shortfall_k","Mọi lượt phụ"),("aux_es95_k","Đuôi 5% từng danh mục"))],
        [2.19,1.12,1.21,1.01,.97],"Mức thiếu vốn")
    p(d,f"Thiếu ở đuôi tăng bình quân {num(delta('aux_es95_k'))} nghìn đồng. Trong {joint}/{n(N)} "
      "danh mục, điểm và mức thiếu ở đuôi cùng tăng. Cách theo vùng chừa ít vốn hơn, dù riêng "
      "từng vùng vượt trần ít hơn trong phép thử này.")
    p(d,"Nếu vốn bù có giới hạn, người chịu trách nhiệm phải chốt trước tiêu chí về mức thiếu nặng. "
      "Cổng xác nhận hiện chỉ đếm số lần vượt.")
    caption(d,"Nguồn scores.csv và summary.json, paired. SE là sai số chuẩn theo danh mục. Các lượt phụ không "
            "thay cho lượt kiểm chính. Không cộng mức thiếu đuôi vào điểm kinh tế.")

def stress(d):
    page(d,"Kết luận đổi thế nào khi thay luật sinh?")
    p(d,"Mỗi lần thử dưới đây chỉ thay một giả định của mô hình rủi ro. Hai cách vẫn dùng danh sách cũ. "
      "Cùng vùng nghĩa là thêm một thành phần nhiễu chung cho các hồ sơ trong một vùng. "
      "Hai vùng nóng xét cặp vùng xấu nhất.")
    caption(d,"Tỷ lệ vượt tổng hoặc vùng trong các lượt phụ (%)",lead=True,size=12)
    chart(d,figures,2,height=2.18)
    caption(d,"Nhãn cột dùng dấu thập phân của máy. Nguồn scores.csv, aux_union, aux_correlated, aux_double_hot, aux_more_use và aux_lower_caps. "
            "“Dùng thêm” tăng hệ số sử dụng 10% trước khi chặn tại 100%. “Hạ trần” giảm "
            "đồng thời trần tổng và vùng 5%.")
    p(d,f"Hai vùng nóng đưa tỷ lệ vượt của cách theo vùng lên {pct(M[B]['aux_double_hot'])}, "
      f"so với {pct(M[A]['aux_double_hot'])} của đệm đều. Khi hạ trần, cả hai vượt trong hơn 30% số lượt phụ. "
      "Không thể mang kết luận dưới 5% của phép chính sang các luật sinh này.")
    sub(d,"Đổi cách chấm kinh tế, vẫn giữ quyết định")
    tab(d,["Thay đổi so với phép chính","Hiệu điểm","SE hiệu"],
        [[label,pos(delta(k)),num(D[k]["se"])] for k,label in [
            ("wide_score","Độ lệch chuẩn chung lên 0,15"),("penalty0","Không phạt thiếu vốn"),
            ("penalty2","Phạt gấp đôi phần thiếu vốn"),("weight0","Bỏ tình huống cầu tăng"),
            ("weight50","Tăng trọng số cầu tăng lên 50%")]],
        [3.73,1.43,1.34],"Độ nhạy kinh tế")
    caption(d,"Nguồn summary.json, paired. Đơn vị nghìn đồng. Khi đổi trọng số, phần còn lại chia đều cho hai "
            "tình huống kia. Các chênh lệch chỉ mô tả độ nhạy, không mở lại hai cổng.")


def replay(d):
    page(d,"Ba phép kiểm cùng trỏ tới một lô kết quả")
    p(d,"Theo giao thức, điều phối cam kết danh sách mã trước khi mở lô. Bước khóa nguồn chỉ nhận mã băm của danh sách. Phải lưu riêng dấu tệp khóa trước khi mở danh sách theo "
      "đúng thứ tự. Mỗi bản ghi nối với bản trước qua mã băm. Thiếu một vị trí hoặc đổi thứ tự thì "
      "phải dừng để kiểm tra. Dấu khớp không tự chứng minh thời điểm cam kết hay cách bốc mẫu.")
    sub(d,"Đối chiếu sau khi ghi đủ lô")
    runtime = manifest["runtime"]
    p(d,f"Lô xác nhận chạy trên Windows {runtime['machine']}, {runtime['implementation']} {runtime['python']}, "
      f"NumPy {runtime['libraries']['numpy']} và SciPy {runtime['libraries']['scipy']}. Nhật ký ghi "
      f"{len(execution)} đợt, tổng cộng {n(N)} danh mục. Đợt cuối ghi lúc {execution[-1]['captured'][11:19]} UTC "
      f"ngày {execution[-1]['captured'][:10]}. Cả ba phép kiểm bắt đầu lúc {checks['proof']['start'][11:19]} UTC cùng ngày.")
    tab(d,["Phép kiểm","Nội dung đối chiếu","Phút","Mã thoát"],[
        [title,what,num(checks[key]["elapsed_s"]/60,1),checks[key]["exit"]] for key,title,what in [
        ("proof","Kiểm số học",f"{n(proof['count_plans'])} phương án, cận và {n(proof['ledgers'])} sổ kinh tế."),
        ("origin","Kiểm nguồn gốc",f"Dựng lại {n(origin['ladder_checks'])} phương án và {n(origin['historical_checks'])} đối chứng cũ."),
        ("strict","Tái giải",f"So toàn bộ bản ghi của {n(strict['n'])} danh mục với lần chạy gốc.")]],
        [1.53,3.28,.72,.97],"Ba kiểm tra kết quả",{2,3})
    caption(d,"Nguồn checks.json, trích biên bản proof, origin và strict. Các phép kiểm chạy chồng thời gian, "
            "không cộng ba thời lượng. Cả ba khớp dấu cuối và dấu tệp tổng hợp.")
    sub(d,"Cận tối ưu trả lời được câu hỏi nào?")
    p(d,"Bộ giải dùng quy hoạch tuyến tính và sửa về lựa chọn nguyên. Cận trên từ giá đối ngẫu giới hạn "
      "điểm dự báo tốt nhất dưới ma trận đang xét. Mỗi bài toán tuyến tính của hai dãy có tối đa 4 giây trên một luồng. Một nghiệm khả thi vẫn có thể cách cận. "
      "Cận không bảo đảm tối ưu sau biến động.")
    p(d,"Tái giải có thể lặp lại cùng lỗi. Kiểm nguồn gốc dùng chung thư viện giải. Đọc lại sổ và "
      "kiểm riêng phép tính bổ sung bằng chứng, nhưng chưa kiểm được giả định hành vi của người dùng thật.")
    caption(d,"Nguồn research/reserve_trial/SCHEMA.md và FREEZE.json, reports/reserve/evidence/manifest.json "
            "và reserve-execution.jsonl. Hướng dẫn kèm báo cáo nêu dấu đầy đủ.")


def portable(d):
    page(d,"Chấm lại quyết định đã lưu và giải mới")
    p(d,f"Thử tính di động trên 10 danh mục diễn tập 4201–4210, tách khỏi {n(N)} danh mục xác nhận. "
      "Trước hết, giữ lựa chọn đã lưu và chấm lại trên máy đích. Sau đó chạy bộ giải từ đầu và so "
      "từng phương án, lựa chọn cuối cùng và biến cố.")
    tab(d,["Kết quả trên 10 danh mục","Windows","Ubuntu"],
        [[label,*[f"{sum(predicate(r) for r in jobs[os])}/10" for os in ("Windows","Ubuntu")]]
         for label,predicate in [
             ("Chấm bản lưu trong dung sai",lambda r:r["fixed_max_k"]<=1e-8),
             ("Giải lại khớp mọi phương án",lambda r:r["solver_match"]),
             ("Giữ toàn bộ lựa chọn cuối",lambda r:not r["detail"]["selected"]),
             ("Giữ toàn bộ biến cố",lambda r:not r["detail"]["events"])]],
        [3.95,1.3,1.25],"Kiểm tính di động")
    caption(d,f"Nguồn quality/reserve_portability/observed.json, lượt {observed['workflow_run']}. "
            "Khi chấm quyết định đã lưu, sai lệch tiền cho phép là 10⁻⁸ nghìn đồng. Kết quả khớp trong dung sai "
            "không đòi hỏi từng bit giống nhau.")
    sub(d,f"Vì sao cần xem kỹ danh mục {case['seed']}?")
    p(d,f"Trên Ubuntu, {len(case['detail']['picks'])} phương án trong dãy khác bản gốc. Số lần vượt trong một bước hiệu chỉnh "
      f"đổi từ {case['detail']['first_mismatch'].split()[-3]} sang {case['detail']['first_mismatch'].split()[-1]}. Cả hai giá trị vẫn đạt ngưỡng, nhưng lựa chọn cuối theo vùng đã đổi. Chênh lệch "
      f"điểm lớn nhất ở một tình huống là {num(case['detail']['max_score_diff_k'],3)} nghìn đồng. "
      "Biến cố chính vẫn giống nhau.")
    p(d,"Một lượt khác lại thấy sai khác trên Windows. Khi ấn định nhân tính toán OpenBLAS Haswell, "
      "cả hai hệ điều hành tái giải khớp 10 danh mục diễn tập. Sai khác rất nhỏ khi nhân hai vectơ có thể đảo thứ tự "
      "các lựa chọn gần bằng điểm.")
    sub(d,"Giới hạn khi chuyển máy")
    p(d,"Chỉ kết luận cho lô xác nhận trên môi trường Windows đã khóa. Trước khi đổi môi trường, "
      "cần kiểm lại cả danh sách và sổ. Không dùng kết quả diễn tập để nối lô xác nhận trên máy khác.")
    caption(d,"Nguồn quality/reserve_portability/README.md, mục Kết quả đo trên hai hệ điều hành, "
            "lượt 52081182508 và 52081801232.")


def defense(d):
    page(d,"Bảo vệ kết luận trước hội đồng")
    sub(d,"Vì sao là 38 biến cố mà không phải 39?")
    p(d,"Giả sử xác suất vượt trần bằng 5%. Phép kiểm nhị thức đòi hỏi xác suất thấy nhiều nhất x biến cố trong cả lô không quá 0,05. "
      "Nếu lấy mẫu đều không hoàn lại từ hai tỷ mã có nhãn cố định, có thể đối chiếu bằng phân phối siêu bội.")
    tab(d,["Số giả định x","Đuôi trái nhị thức","Đuôi trái siêu bội","Quyết định"],
        [[ex["hypothetical_count"],num(float(ex["protocol_binomial"]["left_at_five_percent"]),8),
          num(float(ex["finite_hypergeometric"]["left_at_five_percent"]),8),
          "Đạt" if ex["protocol_binomial"]["at_most_alpha"] else "Trượt"] for ex in finite["examples"]],
        [1.25,1.93,1.98,1.34],"Ngưỡng hữu hạn",{0,1,2})
    caption(d,"Nguồn quality/reserve_finite/evidence.json, examples. Cả hai cách cho cùng ngưỡng. "
            "Không lặp mã chưa đủ để chứng minh mọi tập mã đều có cơ hội được chọn như nhau.")
    sub(d,"Ba câu hỏi trước khi dùng dữ liệu thật")
    tab(d,["Câu hỏi thẩm định","Bằng chứng cần xem trước khi quyết định"],[
        ["Lúc chốt, ta biết gì?", "Dấu thời gian, tiêu chí đủ điều kiện, nguồn dữ liệu được phép dùng và phiên bản hạn mức. Loại thông tin đến sau."],
        ["Ai bù phần vượt trần?", "Khả năng bù vốn theo vùng, thời gian huy động và mức thiếu đuôi có thể chịu. Xác định người dừng quy trình."],
        ["Làm sao biết hiệu quả tăng?", "Kế hoạch so sánh được phê duyệt, nhóm đối chứng, đủ 12 tháng quan sát và cách xử lý hồ sơ thiếu kết quả."],
    ],[2.18,4.32],"Câu hỏi trước áp dụng",set())
    sub(d,"Cách trình bày trong buổi phỏng vấn")
    p(d,f"“Trên dữ liệu giả lập, tôi so hai quy tắc đã chốt trước. Cả hai qua ngưỡng tần suất vượt vốn. "
      f"Quy tắc theo vùng hơn {num(P['mean'])} nghìn đồng về điểm bình quân nhưng mức thiếu ở đuôi "
      f"tăng {num(delta('aux_es95_k'))} nghìn đồng. Tôi muốn kiểm thêm khả năng bù vốn trước khi đề xuất thay đổi.”")
    caption(d,"Đây là lời tập trình bày. Chỉ nhận phần việc có thể chứng minh. Chưa có thử nghiệm trên khách hàng "
            "hoặc chứng cứ về thu nhập thực tế.")


def build():
    doc = template()
    doc.core_properties.title = TITLE
    doc.core_properties.subject = "P04, tác động của quy tắc dự trữ vốn trong mô phỏng"
    doc.sections[0].footer.paragraphs[0].runs[0].text = "Retail Decision Lab     /     P04     Dự trữ vốn     /     Trang "
    for page_fn in (opening,plan,gate,economics,examples,tail,stress,replay,portable,defense):
        page_fn(doc)
    out = BytesIO()
    doc.save(out)
    result = BytesIO()
    # Use a context-appropriate A1 instead of the generic dispatch workbook header.
    with ZipFile(BytesIO(clean(out))) as src, ZipFile(result,"w") as dest:
        for name in sorted(src.namelist()):
            data = src.read(name)
            if name == "word/charts/chart2.xml":
                # Keep the two series distinguishable even at similar percentages.
                data = data.replace(b'<c:dLbls><c:numFmt formatCode="0"',b'<c:dLbls><c:numFmt formatCode="0.00"')
                data = data.replace(b'<c:gapWidth val="75"', b'<c:gapWidth val="38"')
            if name.startswith("word/embeddings/") and name.endswith(".xlsx"):
                wb = load_workbook(BytesIO(data))
                wb.active["A1"] = "Tình huống" if name.endswith("1.xlsx") else "Luật sinh"
                out = BytesIO()
                wb.save(out)
                data = clean(out)
            dest.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED)
    return result.getvalue()


if __name__ == "__main__":
    data = build()
    OUT.write_bytes(data)
    print(NOTICE, OUT.name, sha256(data).hexdigest(),sep="\n")
