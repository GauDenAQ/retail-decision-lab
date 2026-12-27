"""Compose 12 P10 briefing pages from the dispatch Word reference and public evidence."""
from io import BytesIO
from pathlib import Path
from hashlib import sha256
from docx import Document
from docx.oxml.ns import qn
from lxml import etree

from evidence import METHODS, SCENES, NOTICE, UBUNTU_JOB, budget_step, checked, require, verify, six_states
from reports.dispatch.word.layout import paragraph as p, sub, table, chart, page, caption, clean, num

OUTPUT = Path(__file__).with_name("Impact_Review.docx")
S, Q, X, DEMO = verify()
F = S["environments"]["future"]
CO = F["contrasts"]["R_minus_T"]
P = S["primary"]
N = S["n"]
M = {k:v["mean"] for k,v in F["methods"].items()}
T, R, H = M["T"], M["R"], M["risk"]
GROSS = H["score_k"] + H["cost_k"]
CUT = GROSS / H["cost_k"]
TOTAL = Q["unique_test_profiles"]
MOVES = Q["policy_counts_T_rows_R_columns"]
CHANGED = TOTAL-sum(MOVES[j][j] for j in range(3))
PILOT = Q["regimes"]["future"]["pilot_estimates"]
LINKS = {
    "T":"https://arxiv.org/pdf/1706.03461#page=5",
    "R":"https://arxiv.org/pdf/1712.04912#page=3",
    "DR":"https://arxiv.org/pdf/1103.4601#page=3",
    "C":"https://arxiv.org/pdf/1908.05372#page=4",
    "Ubuntu":UBUNTU_JOB,
}


def n(x):
    return num(x, 0)


def s(x):
    return num(x, 2, True)


def interval(o):
    return f'{s(o["low"])} đến {s(o["high"])}'


def template():
    doc = Document(BytesIO(checked("reports/dispatch/word/Dispatch_Review.docx")))
    body = doc._element.body
    for el in list(body):
        if el.tag != qn("w:sectPr"):
            body.remove(el)
    for key, rel in list(doc.part.rels.items()):
        if rel.reltype.split("/")[-1] in ("chart", "hyperlink"):
            doc.part.drop_rel(key)
    require(doc.sections[0].header.paragraphs[0].text == NOTICE, "header")
    doc.sections[0].footer.paragraphs[0].runs[0].text = (
        "Retail Decision Lab      /      P10     Đánh giá tác động      /      Trang ")
    doc.core_properties.title = "So sánh hai chính sách giữ chân khách hàng"
    doc.core_properties.subject = "Báo cáo bằng chứng mô phỏng cho Hội đồng R&D"
    return doc


def figures():
    return {
        1: ("Giá trị kỳ vọng sau phí, nghìn đồng trên danh mục 90 ngày",
            "P10, confirmation.csv, score_k trung bình trên 100 danh mục theo từng kịch bản.",
            list(SCENES.values()), ["T", "R"],
            [[round(S["environments"][c]["methods"][k]["mean"]["score_k"], 6)
              for c in SCENES] for k in ("T","R")], -10000, 15000, 5000, "0.000000"),
        2: ("Giá trị ròng của lịch ưu tiên nguy cơ, nghìn đồng trên danh mục",
            "P10, confirmation.csv, risk, future. Giữ nguyên lịch, thay mức phí giả định.",
            [f"{i}%" for i in (0,25,50,75,100)], ["Nghìn đồng trên danh mục"],
            [[round(GROSS - H["cost_k"] * i/100, 6) for i in (0,25,50,75,100)]],
            -2000, 2500, 500, "0.000000"),
    }


def decision(d):
    d.add_paragraph("Giữ chân khách hàng bằng lịch T hay R?", style="Title")
    p(d, "Đề xuất với Hội đồng R&D là giữ phương pháp T làm đối chứng cho vòng nghiên cứu tiếp theo. "
      "Chưa có căn cứ để thay T bằng R hoặc dùng một trong hai lịch để liên hệ người thật.")
    sub(d, "Hai phương pháp cùng dùng một ngân sách")
    p(d, "T dự báo riêng xác suất duy trì hoạt động ở từng phương án. R học trực tiếp mức thay đổi so "
      "với không hỗ trợ. Cả hai chọn giữa hướng dẫn số, hẹn hỗ trợ và không liên hệ. "
      f"Với quỹ {n(T['cost_k'])} nghìn đồng trong 90 ngày, hai phương pháp cùng dùng một bộ phân bổ.")
    table(d, ["Câu hỏi", "Kết quả", "Hàm ý cho hội đồng"], [
        ["R có hơn T?", s(P["mean"]), "R tạo ít giá trị hơn sau phí."],
        ["Khoảng 95% của hiệu", interval(P), "Cả hai cận đều âm theo tiêu chí đã chốt."],
        ["Nhật ký có đủ rõ?", interval(CO["aipw_k"]), "Khoảng 95% từ nhật ký còn chứa 0."],
    ], [1.82,1.88,2.80], {1}, "Tóm tắt quyết định", size=11)
    caption(d, f"R trừ T, nghìn đồng trên một danh mục. Hai dòng đầu dùng xác suất ẩn. Dòng cuối dùng "
            f"AIPW, phép đo có hiệu chỉnh dự báo từ một nhãn mỗi người. Nguồn P10, confirmation.json, future.")
    sub(d, "Điều cần quyết định trước vòng tiếp theo")
    p(d, f"Trong {N} danh mục xác nhận, R thắng {P['wins']}, hòa {P['ties']} và thua {P['losses']} lần. "
      f"Mức hụt bằng {num(-100*P['mean']/T['score_k'])}% giá trị trung bình của T. "
      "Kết quả này đủ để giữ đối chứng trong mô hình đang xét. Mức chênh nhỏ cần được đặt cạnh chi phí triển khai.")
    p(d, "Rủi ro lớn hơn là hiệu quả của cả hai kênh cùng giảm. Trong kịch bản bất lợi đã thử, cả T lẫn R đều lỗ trên mọi danh mục. "
      "Ưu tiên kiểm giả định chi phí, khả năng tạm dừng và độ chính xác của phép đo trước khi cải tiến mô hình.")
    caption(d, "Trang 4–6 giải thích cách đo. Trang 7–9 phân tích rủi ro và chi phí. Trang 10 hướng dẫn thực hành. "
            "Hai trang cuối nêu phạm vi tái lập và điều kiện chuyển giao.")


def design(d):
    page(d, "Ai được xét và khi nào có thể dùng nhãn?")
    p(d, "Mỗi danh mục bắt đầu với 4.096 hồ sơ giả lập. Chỉ xét người đồng ý, có dưới hai lần tiếp cận gần đây, "
      "mức hoạt động không quá 0,65 và đã giảm ít nhất 0,08. Kết quả bằng 1 nếu người đó còn hoạt động "
      "ở cả ngày 60 và ngày 90 tính từ ngày chốt.")
    sub(d, "Ba kỳ dùng ba tập người riêng")
    logs = S["overlap"]
    table(d, ["Kỳ", "Ngày chốt", "Nhãn đến", "Trước lọc", "Sau lọc"], [
        [label,day,end,n(count),num(logs[key]["mean_n"])] for label,day,end,count,key in (
            ("Học mô hình","−240","−150 đến −145",32768,"train_log"),
            ("Chọn mức phạt","−120","−30 đến −25",8192,"validation_log"),
            ("Đánh giá","0","+90 đến +95",4096,"test_log"))],
        [1.59,1.03,1.51,1.14,1.23], {1,3,4}, "Thời điểm khóa và số hồ sơ", size=11)
    caption(d, "Sau lọc là số hồ sơ trung bình mỗi kỳ trong 100 danh mục xác nhận. Nguồn PROTOCOL.md "
            "và confirmation.json, overlap. Ngày 0 là mốc chốt hai chính sách.")
    p(d, "Ngày −120, chỉ học từ nhãn đã đủ hạn của kỳ đầu. Ngày 0, chọn mức phạt theo kết quả kỳ giữa "
      "rồi giữ nguyên trọng số. Chốt hành động trước khi cho phép xem phân công và nhãn của kỳ cuối.")
    sub(d, "Nhật ký ghi đúng một hành động mỗi người")
    table(d, ["Mức quen số", "Không hỗ trợ", "Hướng dẫn số", "Hẹn hỗ trợ"], [
        ["Dưới 0,5","35%","15%","50%"],["Từ 0,5","35%","50%","15%"],["Thiếu thông tin","40%","30%","30%"]],
        [1.93,1.51,1.64,1.42], {1,2,3}, "Xác suất phân công theo tầng")
    caption(d, "Xác suất do thiết kế ngẫu nhiên quy định. Tỷ lệ che thông tin quen số qua ba kỳ là 8%, 15% "
            "và 24%. Nguồn PROTOCOL.md, mục Lịch và dữ liệu được phép.")
    p(d, f"Có {n(TOTAL)} hồ sơ đủ điều kiện ở kỳ cuối. Trong cả 100 danh mục, ô nhỏ nhất khi chia theo "
      f"tầng và nhánh có {logs['test_log']['smallest_cell']} người. Nếu mất một nhánh, phải dừng và báo. "
      "Bốc lại cho đến khi đủ nhánh có thể thay đổi phân phối phân công.")
    sub(d, "Ranh giới thông tin")
    p(d, "Khi thiếu điểm quen số, mô hình điền 0,5 và giữ riêng cờ thiếu. Thuật toán không biết hạt sinh "
      "dữ liệu, mức đáp ứng ẩn hay kịch bản chấm. Xác suất phân công của kỳ đánh giá chỉ dùng khi "
      "đo hiệu quả từ nhật ký, sau khi đã chọn lịch.")


def models(d):
    page(d, "T và R khác nhau trước khi xếp lịch")
    p(d, "Một người dễ rời đi chưa chắc hưởng lợi từ hỗ trợ. Điều cần dự báo là xác suất duy trì hoạt động "
      "tăng bao nhiêu so với để người đó tự quyết định, sau đó mới trừ phí kênh.")
    sub(d, "Hai cách học cùng một bài toán")
    p(d, "T dùng ba hồi quy logistic có phạt, mỗi nhánh một mô hình. Lấy dự báo của từng gói trừ dự báo "
      "không hỗ trợ. Đây là cách mở rộng ý tưởng học riêng hai nhóm trong ",
      ("Künzel và cộng sự, tr. 5", LINKS["T"]), " sang ba lựa chọn.")
    p(d, "R loại phần kết quả đã giải thích được bằng hồ sơ và trừ xác suất phân công khỏi chỉ báo nhận gói. "
      "Hồi quy đồng thời hai phần chênh lệch giúp ước lượng hai tác động. Mô hình phụ dùng năm phần dữ liệu, "
      "mỗi hàng được dự báo từ bốn phần còn lại.")
    p(d, ("Nie và Wager, công thức (4), tr. 3", LINKS["R"]), " trình bày phương pháp học từ phần dư. "
      "P10 biết trước xác suất phân công và dùng hai tương phản tuyến tính. Không mặc định R chính xác hơn.")
    sub(d, "Từ dự báo đến quyết định")
    table(d, ["Lựa chọn", "Phí", "Điều kiện riêng để bù phí"], [
        ["Không hỗ trợ","0","Mốc so sánh, giá trị tăng thêm bằng 0."],
        ["Hướng dẫn ngày 1","4","Ngưỡng xấp xỉ 3,33 điểm phần trăm."],
        ["Hẹn ngày 7","12","Cần tăng ít nhất 10 điểm phần trăm."]],
        [1.88,.65,3.97], {1}, "Mức tăng cần thiết theo phí", size=11.5)
    caption(d, "Phí tính bằng nghìn đồng. Với giá trị đóng góp 120 nghìn đồng, ngưỡng bằng phí chia 120. "
            "Trong mô phỏng, giá trị đóng góp bằng 70 cộng 0,9% chi tiêu tháng, tối đa 270 nghìn đồng.")
    p(d, "Một người nhận nhiều nhất một gói. Quy hoạch động xét lần lượt bỏ qua, chi một hoặc ba đơn vị quỹ, "
      "mỗi đơn vị 4 nghìn đồng. Mỗi lựa chọn dùng kết quả trước khi xét người đó. Khi hòa, giữ phương án cũ.")
    p(d, "Bộ giải tối đa hóa tổng lợi ích dự báo đã làm tròn từng gói tới đồng. Khi ở chính giữa hai số nguyên, "
      "chọn số chẵn. Dù đạt tối ưu theo dự báo, "
      "lịch vẫn có thể thua khi chấm bằng xác suất ẩn. Nguồn P10, learn.py và allocate.py.")
    p(d, "Hai quy tắc đơn giản cũng dùng dự báo T. Một quy tắc hướng dẫn số cho người dễ rời đi nhất. "
      "Quy tắc kia xếp các gói theo lợi ích ròng trên phí từ cao xuống thấp, bỏ qua gói không sinh lợi, "
      "vượt quỹ còn lại hoặc trùng người.")


def result(d):
    page(d, "Chênh lệch âm trên 100 danh mục xác nhận")
    p(d, "Với từng người, nhân giá trị đóng góp với mức tăng xác suất so với không hỗ trợ rồi trừ phí. "
      "Cộng các kết quả này để được giá trị kỳ vọng của lịch. Chỉ tiêu chính là hiệu R trừ T trong môi trường cơ sở.")
    p(d, "Mỗi danh mục cung cấp một hiệu Δ = giá trị R − giá trị T. Hai lịch cùng chi hết quỹ, nên "
      "chênh lệch đến từ cách chọn người và kênh hỗ trợ. Xem phân rã theo nhóm ở trang 9.")
    table(d, ["Chính sách", "Liên hệ", "Tăng thêm", "Thực chi", "Sau phí"], [
        [label, num(M[k]["contacts"]), num(M[k]["expected_durable"]), n(M[k]["cost_k"]), num(M[k]["score_k"])]
        for k,label in METHODS.items()], [1.9,1.04,1.18,1.05,1.33], {1,2,3,4}, "Kết quả trung bình trên danh mục")
    caption(d, "Hai cột đầu sau tên là số người trung bình được liên hệ và số người dự kiến duy trì hoạt động "
            "tăng thêm. Hai cột cuối tính bằng nghìn đồng trên danh mục. Nguồn confirmation.csv, future.")
    sub(d, "Mức giảm không đồng đều giữa các danh mục")
    p(d, f"Chênh lệch trung vị là {s(P['median'])} nghìn đồng. Phân vị 10% bằng {s(P['p10'])}. "
      f"Hiệu nhỏ nhất là {s(P['minimum'])}, lớn nhất là {s(P['maximum'])}. Tần suất thắng của R "
      "không cho biết số tiền được hoặc mất ở từng lần.")
    p(d, f"Độ lệch chuẩn mẫu của các hiệu là {num(P['sd'])}. Chia cho căn bậc hai của {N} được sai số "
      f"chuẩn {num(P['sd']/N**.5)}. Dùng phân vị t {num(Q['critical_99'],4)} với 99 bậc tự do, "
      f"khoảng 95% cho trung bình là {interval(P)} nghìn đồng. Cả khoảng nằm dưới 0.")
    sub(d, "Có cần bộ tối ưu phức tạp hơn?")
    b = F["contrasts"]["T_minus_ratio"]["score_k"]
    p(d, f"T hơn cách xếp theo lợi ích trên phí trung bình {num(b['mean'])} nghìn đồng. Khoảng mô tả "
      f"từ {interval(b)} chứa 0. Nên giữ cách xếp đơn giản làm đối chứng về chi phí vận hành. "
      "Đây là so sánh phụ, chưa đủ để kết luận hai cách tương đương.")
    caption(d, "Nguồn confirmation.json, primary và T_minus_ratio. Tính từ các giá trị chưa làm tròn. "
            "Không trộn 32 danh mục phát triển vào 100 danh mục xác nhận.")


def estimation(d):
    page(d, "Một nhật ký có phân biệt được R và T?")
    p(d, "Trình mô phỏng biết xác suất của mọi lựa chọn. Người đánh giá từ nhật ký chỉ có nhãn ứng với "
      "nhánh đã phân công. Cùng một câu hỏi về R trừ T nhưng lượng thông tin khác nhau.")
    table(d, ["Cách chấm", "Trung bình", "Cận dưới", "Cận trên", "R thắng"], [
        [name, s(CO[k]["mean"]),s(CO[k]["low"]),s(CO[k]["high"]),str(CO[k]["wins"])]
        for k,name in (("score_k","Xác suất ẩn"),("realized_k","Một lượt ghép"),("ipw_k","IPW"),("aipw_k","AIPW"))],
        [1.68,1.34,1.12,1.18,1.18], {1,2,3,4}, "Bốn phép đo hiệu R trừ T")
    caption(d, "Nghìn đồng trên danh mục, khoảng t 95% và số lần thắng trong 100 cặp. Chỉ dòng đầu là "
            "tiêu chí xác nhận chính. Nguồn confirmation.json, future, R_minus_T.")
    sub(d, "Vì sao hai dòng cuối còn chứa 0?")
    p(d, "IPW dùng trọng số nghịch đảo xác suất phân công. Lấy nhãn quan sát chia cho xác suất được phân "
      "vào đúng hành động cần đo. Với người không "
      "khớp hành động, số hạng đó bằng 0. AIPW bắt đầu bằng dự báo phụ, rồi hiệu chỉnh phần sai số "
      "quan sát bằng cùng trọng số.")
    p(d, "Áp dụng riêng cho hành động R và T, lấy hiệu hai ước lượng xác suất, nhân với giá trị đóng góp "
      "rồi trừ chênh lệch phí. Vì hai lịch dùng chung nhật ký, mọi người nhận cùng hành động ở hai lịch "
      "đều có đóng góp bằng 0.")
    p(d, "Khi lựa chọn hiếm, mỗi lần trùng nhánh có trọng số lớn. ",
      ("Dudík, Langford và Li, tr. 3", LINKS["DR"]), " phân tích cách kết hợp dự báo và trọng số. "
      "Đánh giá ở đây dùng dự báo cố định từ kỳ học và cơ chế phân công đã biết.")
    a, b = PILOT["ipw"], PILOT["aipw"]
    ra, rb = a["error"]["rmse"], b["error"]["rmse"]
    p(d, f"So với hiệu ẩn từng lô, căn sai số bình phương trung bình giảm từ {num(ra)} xuống "
      f"{num(rb)} nghìn đồng, tức {num(100*(1-rb/ra))}%. AIPW vẫn cho dấu ngược với hiệu ẩn "
      f"ở {b['opposite_sign']} danh mục. Chưa thể chọn chính sách chỉ từ hai khoảng nhật ký.")
    sub(d, "Một lượt ghép cũng cần dữ liệu ẩn")
    p(d, "Dòng thứ hai dùng cùng một số ngẫu nhiên để dựng kết quả của mọi hành động trên một người. "
      "Cách ghép đó có thể giảm dao động của hiệu. Nhật ký chỉ cho thấy một kết quả, nên không thể "
      "tái tạo trực tiếp dòng này ngoài mô phỏng.")
    caption(d, "Nguồn kiểm độc lập trong quality/uplift_confirmation/results.json, future, pilot_estimates.")


def hand(d):
    page(d, "Vì sao một nhãn có thể cho ước lượng lớn?")
    states, target, var = six_states()
    _, _, poor = six_states((.4,.1,.05),(.8,1.,1.))
    p(d, "Xét một người có giá trị 120 nghìn đồng. Nhánh 0 không hỗ trợ. R chọn hướng dẫn số (nhánh 1), "
      "T chọn hẹn hỗ trợ (nhánh 2). Phí R thấp hơn "
      "8 nghìn đồng. Xác suất phân công cho ba nhánh 0, 1, 2 lần lượt là 35%, 15%, 50%. "
      "Dự báo phụ lần lượt là 80%, 20%, 95%.")
    sub(d, "Nếu quan sát một người thành công ở nhánh 1")
    p(d, "IPW ghi 120 × (1 / 0,15) + 8 = 808. Với AIPW, phần dự báo ròng là "
      "120 × (0,20 − 0,95) + 8 = −82. Phần hiệu chỉnh là 120 × (1 − 0,20) / 0,15 = 640. "
      "Cộng lại được 558 nghìn đồng.")
    table(d, ["Nhánh", "Nhãn", "Xác suất", "IPW", "AIPW"], [
        [str(a),str(y),num(100*w)+"%",n(h),n(z)] for a,y,w,h,z in states],
        [1.22,1.11,1.58,1.25,1.34],{0,1,2,3,4},"Sáu trạng thái quan sát",padding=78)
    caption(d, "Hiệu R trừ T tính bằng nghìn đồng. Chỉ ví dụ này đặt xác suất thật bằng 40%, 59%, 46%. "
            "Xác suất của từng dòng bằng xác suất phân công nhân xác suất nhận đúng nhãn.")
    p(d, f"Nhân mỗi dòng với xác suất của nó rồi cộng lại, cả hai cột đều cho {num(target)} nghìn đồng. "
      "Đây cũng là 120 × (0,59 − 0,46) + 8. Các số lớn trong bảng là đóng góp vào ước lượng, "
      "không phải số tiền có thể quy cho một người.")
    sub(d, "AIPW có thể nhiễu hơn IPW")
    p(d, f"Trong ví dụ trên, phương sai giảm từ {num(var[0])} xuống {num(var[1])}. Nếu xác suất thật là "
      "40%, 10%, 5% còn dự báo phụ là 80%, 100%, 100%, phương sai lại tăng từ "
      f"{n(poor[0])} lên {n(poor[1])}. Chất lượng dự báo phụ vẫn quan trọng.")
    caption(d, "Phương sai tính bằng bình phương nghìn đồng. Nguồn quality/uplift_confirmation/lesson.py, six_states.")


def shocks(d):
    page(d, "Khi cả hai kênh cùng giảm hiệu quả")
    p(d, "Giữ nguyên lịch, quỹ và hồ sơ. Kịch bản bất lợi trừ 0,8 trên thang logarit của tỷ số khả năng "
      "duy trì so với rời đi ở cả hai gói. Mốc không hỗ trợ giữ nguyên. Kịch bản cuối đặt mọi tác động về 0.")
    caption(d, "Hình 1. Giá trị ròng kỳ vọng so với không hỗ trợ, nghìn đồng trên danh mục", True)
    chart(d, figures, 1, 2.55)
    caption(d, "Nguồn confirmation.csv, trung bình 100 danh mục. Nhãn cột làm tròn đến nghìn đồng. "
            "Ba tình huống dùng chung lịch và số ngẫu nhiên. Đơn vị suy luận vẫn là 100 danh mục.")
    table(d, ["Tình huống","T","R","R trừ T"], [
        [name,num(S["environments"][c]["methods"]["T"]["mean"]["score_k"]),
         num(S["environments"][c]["methods"]["R"]["mean"]["score_k"]),
         s(S["environments"][c]["contrasts"]["R_minus_T"]["score_k"]["mean"])] for c,name in SCENES.items()],
        [2.11,1.52,1.49,1.38],{1,2,3},"Giá trị từng môi trường")
    caption(d, "Đơn vị như hình 1. Chênh lệch tính trước khi làm tròn. Không hỗ trợ có điểm 0 ở cả ba tình huống.")
    sub(d, "Chọn phương án lỗ ít hơn vẫn có thể là quyết định sai")
    p(d, "Khi hiệu quả giảm, cả T và R đều có giá trị âm ở 100 trên 100 danh mục. Trên chính các lịch này, "
      "ngừng toàn bộ hỗ trợ có giá trị kỳ vọng cao hơn. Chưa biết một lịch được tối ưu lại dưới cú sốc "
      "sẽ đạt bao nhiêu.")
    null = S["environments"]["null"]["contrasts"]["R_minus_T"]
    p(d, f"Khi không có tác động, hai lịch cùng mất toàn bộ phí nên hiệu ẩn bằng 0. Từ nhật ký, IPW vẫn "
      f"cho {s(null['ipw_k']['mean'])} và AIPW cho {s(null['aipw_k']['mean'])} nghìn đồng. "
      "Một mẫu hữu hạn có thể cho chênh lệch khác 0 dù tác động thật bằng 0.")


def cost(d):
    page(d, "Giữ thêm người vẫn có thể lỗ")
    p(d, f"Quy tắc ưu tiên nguy cơ hướng dẫn số cho {n(H['online'])} người và dự kiến giúp thêm "
      f"{num(H['expected_durable'])} người duy trì hoạt động. Lợi ích trước phí là {num(GROSS)} nghìn đồng. "
      f"Chi {n(H['cost_k'])} nghìn đồng, lịch còn {s(H['score_k'])} nghìn đồng.")
    caption(d, "Hình 2. Giá trị ròng theo tỷ lệ phí hướng dẫn số, nghìn đồng trên danh mục", True)
    chart(d, figures, 2, 2.27)
    caption(d, "Nguồn confirmation.csv, risk và future. Phân tích bổ sung giữ cố định người nhận và tác động. "
            "Mức 100% tương ứng 4 nghìn đồng mỗi lượt. Không áp dụng mức phí này để báo giá.")
    sub(d, "Ngưỡng hòa vốn của lịch ưu tiên nguy cơ")
    p(d, f"Chia lợi ích trước phí cho {n(H['online'])} lượt, mức phí bình quân tối đa để không lỗ là "
      f"{num(GROSS/H['online'],3)} nghìn đồng mỗi lượt, bằng {num(100*CUT)}% giả định gốc. "
      f"Nếu phí giảm một nửa và giữ nguyên lịch, giá trị ròng thành {s(GROSS-H['cost_k']/2)} nghìn đồng.")
    table(d, ["Khoản chi", "Nghìn đồng", "Cách đọc"], [
        ["Lịch T hoặc R",n(T["cost_k"]),"Quỹ thực hiện của một chính sách."],
        ["Nhật ký kỳ cuối",num(S["overlap"]["test_log"]["mean_fee_k"]),"Quỹ đo lường riêng, không trừ lần hai."],
    ], [1.68,1.35,3.47], {1},"Hai quỹ độc lập",size=11)
    p(d, "Trong P10, phí phát sinh khi liên hệ. ", ("Zhao và Harinen, tr. 4", LINKS["C"]),
      " phân biệt khoản chi này với phí chỉ trả khi có phản hồi. Nếu hợp đồng đổi cơ chế tính phí, "
      "cần lập lại bài toán và tính thêm công suất nhân sự, chi phí đo lường và chi phí phần mềm.")
    caption(d, "Nguồn quỹ đo lường trong confirmation.json, overlap, test_log. Chưa tính chi phí phát triển mô hình.")


def switching(d):
    page(d, "R thay đổi quyết định ở nhóm nào?")
    p(d, f"Trong {n(TOTAL)} hồ sơ, hai lịch khác nhau ở {n(CHANGED)} người, tương đương "
      f"{num(100*CHANGED/TOTAL)}%. Những người có cùng hành động đóng góp đúng 0 vào hiệu R trừ T. "
      "Có thể tập trung kiểm các trường hợp đổi quyết định.")
    table(d, ["Hàng T, cột R","Không hỗ trợ","Hướng dẫn số","Hẹn hỗ trợ"], [
        [name,*map(n, row)] for name,row in zip(("Không hỗ trợ","Hướng dẫn số","Hẹn hỗ trợ"),MOVES)],
        [1.8,1.6,1.65,1.45], {1,2,3}, "Tổng số người theo cặp hành động")
    caption(d, f"Số người cộng dồn trên 100 danh mục. Đọc theo hàng, có {n(MOVES[0][1])} người T bỏ qua "
            "còn R hướng dẫn số. Nguồn confirmation.jsonl, actions.")
    sub(d, "Nhóm ít quen dùng kênh số đóng góp phần âm lớn nhất")
    strata = Q["regimes"]["future"]["strata"]
    table(d, ["Quen số","Số người","T liên hệ","R liên hệ","R trừ T"], [
        [label,num(g["people"]),*[num(F["methods"][k]["strata"][i]["contacts"]) for k in ("T","R")],
         s(g["delta_score_k"])] for i,(label,g) in enumerate(zip(("Dưới 0,5","Từ 0,5","Thiếu điểm"),strata))],
        [1.45,1.2,1.27,1.29,1.29], {1,2,3,4}, "Phân rã giá trị theo mức quen số")
    caption(d, "Trung bình trên một danh mục cơ sở. Cột cuối là nghìn đồng của cả nhóm, chưa chia theo đầu người. "
            "Nguồn results.json, strata và confirmation.json, future.")
    p(d, f"Ở nhóm thiếu điểm, R có thêm {num(strata[2]['delta_harmed'])} lượt liên hệ mà mô hình sinh dữ liệu "
      "gán xác suất duy trì thấp hơn khi không hỗ trợ. Chỉ số này không cho biết đích danh ai sẽ rời đi "
      "vì nhận gói. Các so sánh nhóm chỉ để mô tả, chưa đánh giá được tính công bằng.")
    sub(d, "Dự báo tốt từng nhánh chưa bảo đảm chọn đúng người")
    cal = F["calibration"]
    p(d, f"Trên nhật ký, sai số bình phương trung bình của xác suất dự báo, tức điểm Brier, là "
      f"{num(cal['R']['brier'],6)} cho R và {num(cal['T']['brier'],6)} cho T. R nhỉnh hơn rất ít theo "
      "thước đo này nhưng vẫn thua về giá trị. Lịch phụ thuộc vào hiệu hai dự báo, phí và thứ tự ưu tiên.")


def demo(d):
    page(d, "Thực hành với danh mục 8801")
    p(d, f"Đây là một trong 32 mẫu phát triển. Với {n(len(X['rows']))} hồ sơ đủ điều kiện, thử dự đoán "
      "điều gì xảy ra khi quỹ tăng nhưng hiệu quả hỗ trợ giảm. Ghi lựa chọn trước khi mở kết quả.")
    sub(d, "Mở bản học tập trên máy")
    p(d, "Tại thư mục gốc dự án, chạy lệnh sau để tự mở trang cục bộ với quỹ gốc. Nếu trình duyệt "
      "không mở, dùng địa chỉ 127.0.0.1 kèm cổng và đường dẫn mà lệnh in ra.")
    p(d, "python -m impact.web")
    p(d, "Chọn danh mục 8801, bấm “Về quỹ gốc”, chọn “T · Ba hồi quy”. Ghi dự báo rồi bấm “Chốt và xem "
      "kết quả”. Đổi giữa “Cơ sở”, “Hiệu quả giảm” và “Không tác động”. Bấm “Thử chính sách khác” để "
      "lặp lại với R. Chọn “Khác nhau giữa T và R” để xem các hồ sơ đổi lịch.")
    b = X["budget"]
    table(d, ["Lịch","Quỹ","Chi","Dự báo","Cơ sở","Giảm"], [
        [k,n(i),n(v["spend"]),n(v["projection"]),n(v["scores"]["future"]),n(v["scores"]["shock"])]
        for k,i in (("T",b),("R",b),("T",768000),("T",4608000),("T",6144000)) for v in (DEMO[k,i],)],
        [.55,1.13,1.1,1.22,1.2,1.3], {1,2,3,4,5}, "Kiểm lại danh mục 8801 bằng đồng",size=10.5)
    caption(d, "Trang này dùng đồng, làm tròn tới đơn vị. Ba cột cuối đều đã trừ phí. Cột Giảm là kịch bản "
            "hiệu quả giảm. Nguồn impact/golden.json và hai tệp ví dụ 8801.")
    sub(d, "Tăng quỹ có làm tăng giá trị?")
    next_budget, forecast, delta = budget_step(X, DEMO["T",b])
    p(d, f"Bấm “Thử chính sách khác”, chọn T và đưa quỹ về {n(b)} đồng. Dùng Tab để chọn thanh ngân sách, "
      f"nhấn mũi tên phải một lần để tăng lên {n(next_budget)} đồng rồi chốt lại. "
      f"Lịch thêm một lượt hướng dẫn số. Dự báo tăng {n(forecast)} đồng "
      f"nhưng giá trị kỳ vọng ở “Cơ sở” giảm khoảng {n(-delta)} đồng. Vì sao hai số trái chiều?")
    p(d, "Bộ giải tối đa hóa dự báo. Lượt mới có thể làm giảm giá trị khi chấm bằng xác suất ẩn. "
      "Đây là quan sát trên một mẫu phát triển, chưa đủ để chọn mức quỹ mới.")
    v = DEMO["T",6144000]
    p(d, f"Tại hai hạn mức lớn nhất trong bảng, T chỉ chi {n(v['spend'])} đồng. Dùng thêm quỹ không cải thiện "
      "tổng dự báo. Đổi sang “Không tác động” để kiểm tra giá trị ròng bằng đúng số âm của thực chi.")
    caption(d, "Có thể chọn “Tải CSV” để đối chiếu từng hành động. Dừng máy chủ bằng Ctrl+C sau khi thực hành.")


def replication(d):
    page(d, "Phát lại có làm thay đổi kết luận?")
    p(d, "Hai phép kiểm trả lời hai câu hỏi. Tính lại theo cách độc lập giúp phát hiện sai công thức hoặc "
      "sai quyết định. Chạy lại chính mã đã khóa cho biết kết quả có trùng trên môi trường đang dùng hay không.")
    sub(d, "Kiểm độc lập các lịch và điểm")
    p(d, "Bộ kiểm đối chiếu 25 dấu tệp nguồn, 100 bản ghi quyết định và 1.500 dòng kết quả. Bộ giải riêng "
      "xét người cuối cùng được chọn theo từng mức quỹ. Đã kiểm 600 lượt xét mức phạt, 200 lịch T và R "
      "cùng 300 cận tối ưu biết trước xác suất ẩn. Hai bên dùng chung bộ sinh nên vẫn có thể cùng mắc lỗi.")
    sub(d, "Phát lại trên Windows")
    table(d, ["Python", "Quyết định và CSV", "Bản tổng hợp JSON"], [
        ["3.10.7","Trùng từng byte","Trùng từng byte."],
        ["3.13.17","Trùng từng byte","Khác hai số phụ, chỉ ở kịch bản cơ sở."]],
        [1.04,2.07,3.39], set(), "Kết quả sau chuẩn hóa xuống dòng LF")
    caption(d, "Nguồn quality/impact/REPLAY.md. Tệp JSONL và CSV phải khớp nguyên văn sau khi chuẩn hóa "
            "xuống dòng. Không đổi dữ liệu gốc hoặc nới tiêu chí của nghiên cứu.")
    p(d, "Ở Python 3.13.17, độ lệch chuẩn có điều kiện của sai số trung bình AIPW lệch khoảng "
      "2,84 × 10⁻¹⁴ nghìn đồng. Sai số chuẩn hóa lệch khoảng 1,11 × 10⁻¹⁶. Phép kiểm bổ sung chỉ cho "
      "phép hai trường này lệch tuyệt đối tối đa 10⁻¹². Hiệu chính, khoảng 95% và kết luận đều giữ nguyên.")
    caption(d, "Lệnh phát lại bổ sung trên Windows, chạy một luồng tại thư mục gốc dự án.")
    p(d, "python -m quality.impact.replay --check")
    sub(d, "Ubuntu cho cùng lựa chọn dù số thực có sai khác")
    p(d, ("Lượt kiểm trên Ubuntu", LINKS["Ubuntu"]), " đối chiếu 100 danh mục, 300 kịch bản và 1.500 điểm. "
      "Mọi lựa chọn đều khớp. So với Windows, hai ô lịch sử ở cột level cùng lệch 1,11 × 10⁻¹⁶. "
      "Có 81.687 trên 1.590.684 dự báo khác nhau, lệch tối đa 2,22 × 10⁻¹⁶.")
    p(d, "Bộ kiểm độc lập cho phép sai số trong giới hạn đã nêu. Kết quả này chưa chứng minh các tệp "
      "trùng từng byte hay lệnh kiểm gốc của nghiên cứu đã chạy trên Ubuntu.")
    caption(d, "Nguồn quality/uplift_confirmation/README.md, mục RDL-119. Thử riêng trên Windows khi đổi "
            "lõi OpenBLAS cho 143.940 dự báo khác nhau, lệch tối đa 3,33 × 10⁻¹⁶ và vẫn giữ nguyên lịch.")


def governance(d):
    page(d, "Điều kiện để xem xét một thử nghiệm mới")
    p(d, "Đề nghị giữ T và cách xếp theo lợi ích trên phí làm hai đối chứng. Dành vòng tiếp theo cho việc "
      "ước lượng lợi ích tối thiểu đủ bù chi phí và kiểm khả năng dừng khi hiệu quả giảm. "
      "Chưa dùng kết quả này để phê duyệt chiến dịch.")
    sub(d, "Những điều mô phỏng đang giả định")
    p(d, "Một lượt hỗ trợ không làm thay đổi kết quả của người khác. Lịch hẹn luôn có nhân sự phục vụ, "
      "không trễ và không có chi phí hàng đợi. Giá trị đóng góp được coi là đã biết. Nếu các lượt hẹn "
      "cạnh tranh cùng một ca làm việc, phải đưa công suất theo ngày vào bộ phân bổ.")
    table(d, ["Đầu mối", "Bằng chứng cần chuẩn bị trước khi mở thử nghiệm"], [
        ["Tài chính", "Định nghĩa giá trị tăng thêm sau phí kênh, nhân sự, phần mềm và đo lường. Chốt mức lợi ích tối thiểu có ý nghĩa."],
        ["Vận hành", "Xác nhận số chỗ theo ca, giới hạn tiếp cận, quyền từ chối và cách dừng khi vượt tải hoặc có phản hồi bất lợi."],
        ["Dữ liệu", "Kiểm điều kiện đồng ý, mốc khóa nhãn, xác suất thực tế từng nhánh và tính đầy đủ của nhật ký."],
        ["Nghiên cứu", "Chọn đơn vị ngẫu nhiên hóa, tính cỡ mẫu theo độ nhiễu, khóa đối chiếu chính, ngưỡng dừng và quy tắc phân tích."]],
        [1.34,5.16],set(),"Trách nhiệm chuẩn bị",size=11.5)
    caption(d, "Đề xuất quản trị của báo cáo. Đây là các việc cần chuẩn bị, chưa có bằng chứng thực địa.")
    sub(d, "Tách kiểm chứng mới khỏi khám phá sau khi xem kết quả")
    p(d, "Nếu đổi quỹ, mô hình hoặc nhóm cần theo dõi sau khi xem mẫu, hãy lưu riêng phiên bản đó và "
      "đánh giá trên mẫu mới. Khi thiếu phân công, mất nhánh hoặc nhãn chưa đủ hạn, dừng tính hiệu quả. "
      "Không suy diễn xác suất ẩn từ một nhãn quan sát.")
    p(d, "Hội đồng chỉ nên xem xét chuyển bước khi đã có thẩm định độc lập về dữ liệu, quyền riêng tư, "
      "chi phí và an toàn vận hành. P10 hiện cung cấp tình huống học tập và quy trình kiểm định.")


def compose():
    doc = template()
    sections = (decision, design, models, result, estimation, hand, shocks, cost, switching,
                demo, replication, governance)
    for section in sections:
        section(doc)
    # Keep the zero axis but omit gridlines that cross negative labels in Word.
    for part in doc.part.package.parts:
        if str(part.partname) == "/docProps/app.xml":
            # Omit the template application's stale word count, creator software and page count.
            props = etree.fromstring(part.blob)
            props.clear()
            etree.SubElement(props, etree.QName(etree.QName(props).namespace, "Pages")).text = str(len(sections))
            part._blob = etree.tostring(props, encoding="UTF-8", xml_declaration=True)
        if part.content_type.endswith("drawingml.chart+xml"):
            node = etree.fromstring(part.blob)
            for line in node.findall(".//{*}majorGridlines"):
                line.getparent().remove(line)
            part._blob = etree.tostring(node, encoding="UTF-8", xml_declaration=True)
    buf = BytesIO()
    doc.save(buf)
    return clean(buf)


if __name__ == "__main__":
    payload = compose()
    require(not OUTPUT.is_symlink(), "symlink")
    OUTPUT.write_bytes(payload)
    print(NOTICE, OUTPUT.name, sha256(payload).hexdigest())
