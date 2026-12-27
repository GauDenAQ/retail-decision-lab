"""Rebuild the 2.1 decision review from the two independently checked score sources."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from statistics import fmean

from docx import Document
from docx.shared import Pt

from evidence import DEMO, DEV, KEYS, NOISY, QA, SCENES, STUDIES, TRIALS, verify
from layout import caption, chart, clean, font, num, page, paragraph, require, sub, table, template

TARGET = Path(__file__).resolve().with_name("Adaptive_Review.docx")
TITLES = [
    "Quyết định khi thị trường đổi hướng",
    "Cách đọc một kết quả qua ba tình huống",
    "P02. Biểu phí giảm lỗ khi cầu yếu, giảm lãi ở cơ sở",
    "P03. Giá trị của phần vốn thực sự tăng thêm",
    "P03. Vì sao phải thay cả mẫu xác nhận?",
    "P04. Vẫn có thể vượt vốn sau khi chốt danh mục",
    "P09. Dời ca sớm có thể thiếu người cuối ngày",
    "P13. Giảm chi phí chưa chắc tăng mức đáp ứng",
    "Kết luận đổi thế nào nếu đổi trọng số?",
    "Cách kiểm một kết quả khi phỏng vấn kỹ thuật",
]
LABELS = ["Cơ sở", "Dịch chuyển", "Đảo chiều"]
NAMES = ["Gói dịch vụ", "Tái tục", "Dự phòng", "Ca làm", "Tiếp quỹ"]


def scene(k, c):
    return STUDIES[k]["scenarios"][c]


def metric(k, c, field, m="candidate"):
    return scene(k, c)["indicators"][m][field]


def mean(k, c, m="candidate"):
    return scene(k, c)["means"][m]


def effect(k, c, m="reference"):
    return scene(k, c)["paired"][m]["mean"]


def change(x):
    return num(x, 2, True)


def pair(k, c, field, percent=False, decimals=2):
    return " / ".join(num(metric(k, c, field, m)*(100 if percent else 1), decimals)
                      for m in ("candidate", "reference"))


def tally(d):
    return "/".join(str(d[k]) for k in ("wins", "ties", "losses"))


def interval(d):
    return " đến ".join(num(x) for x in d["ci95"])


def figures():
    capital = [[round(100*metric("reserves", c, "over_count", m)) for c in SCENES[:2]]
               for m in ("reference", "candidate", "fixed_10")]
    shifts = [[round(mean("shifts", c, m)) for c in SCENES]
              for m in ("reference", "candidate", "baseline")]
    return {
        1: ("Lượt vượt vốn tổng sau thực hiện trên 100 danh mục",
            "adaptive/summary.json, reserves, indicators, mean, over_count × 100",
            ["Cơ sở", "Nhu cầu tăng"], ["Đệm 5%", "Theo vùng", "Đệm 10%"],
            capital, 0, 90, 15, "0"),
        2: ("Điểm mỗi ngày, hồ sơ đúng hạn tương đương, làm tròn đơn vị",
            "adaptive/summary.json, shifts, scenarios, means",
            ["Cơ sở", "Đến sớm", "Dồn cuối ngày"], ["Một lần", "Hai lần xét", "Lịch cũ"],
            shifts, 0, 800, 200, "0"),
    }


def code(doc, command):
    p = paragraph(doc, command)
    p.paragraph_format.line_spacing = 1
    p.paragraph_format.space_after = Pt(5)
    font(p.runs[0], 11, True, "17466A")
    return p


def report_table(doc, key, title):
    data = []
    for c, label in zip(SCENES, LABELS):
        d = scene(key, c)
        data.append([label, num(mean(key, c)), num(mean(key, c, "reference")),
                     change(effect(key, c)), str(d["negative_scores"]["candidate"])])
    caption(doc, title, True, 11.5)
    table(doc, ["Tình huống", "Mới", "Đối chứng", "Hiệu", "Lượt âm"],
          data, [1.44, 1.32, 1.37, 1.32, 1.05], {1,2,3,4}, title)
    caption(doc, f"adaptive/summary.json, {key}. Lượt âm đếm điểm mới dưới 0 trên 100 hạt.")


def intro(doc):
    doc.add_heading(TITLES[0], 0)
    p = paragraph(doc, "Báo cáo thẩm định sản phẩm và kỹ thuật, bộ nghiên cứu 2.1")
    font(p.runs[0], 12, True, "17466A")
    paragraph(doc, "Ưu tiên lịch tiếp quỹ P13 và ưu đãi tái tục P03 cho vòng thử tiếp theo. Hai phương án "
              "này cùng vượt đối chứng về điểm trung bình trong cả ba tình huống. Trước khi thử, "
              "cần đặt ngưỡng phục vụ cho P13 và kiểm lại nguồn tiền tăng thêm ở P03.")
    caption(doc, "Phương án mới so với đối chứng đã chọn trước", True, 11.5)
    data = []
    for (k, label), name in zip(KEYS.items(), NAMES):
        primary = STUDIES[k]["primary"]
        data.append([f"{label}  {name}", change(primary["mean"]), interval(primary),
                     tally(primary)])
    table(doc, ["Nghiên cứu", "Hiệu chính", "Khoảng 95%", "Thắng/hòa/thua"], data,
          [1.70, 1.15, 2.34, 1.31], {1,2,3}, "Hiệu chính và số cụm thắng, hòa, thua", size=11)
    caption(doc, "adaptive/summary.json, primary. Mỗi dòng có 100 cụm. Hiệu dương cho biết "
            "phương án mới có điểm trung bình cao hơn đối chứng. Khoảng 95% tính riêng từng dòng.")
    paragraph(doc, "P02 và P04 tính bằng nghìn đồng trên cả danh mục trong 12 tháng. P03 dùng "
              "nghìn đồng trên toàn kỳ hạn, P13 trên 14 ngày. P09 tính bằng hồ sơ đúng hạn tương "
              "đương mỗi ngày. Không cộng điểm hoặc xếp hạng quy mô tác động giữa các dòng.")
    sub(doc, "Ba quyết định cần xem lại")
    paragraph(doc, "Giữ biểu danh nghĩa P02 làm mốc cho vòng sau. Biểu mới giảm lỗ khi nhu cầu dịch "
              "chuyển, song mất nhiều hơn ở hai tình huống còn lại. Với P04, vẫn có 43 trên 100 "
              "danh mục vượt vốn tổng khi nhu cầu tăng. Với P09, nên kiểm tra thêm những ngày "
              "lượng hồ sơ đầu buổi cao nhưng phần việc còn lại dồn về cuối ngày.")
    sub(doc, "Phạm vi của kết luận")
    paragraph(doc, "Các kết quả dựa trên 1.500 lượt mô phỏng. Chưa có bằng chứng từ vận hành "
              "thực tế. Trang 2 hướng dẫn đọc điểm. Trang 3–8 trình bày từng quyết định và ca lỗi. "
              "Trang 9–10 kiểm tra độ nhạy và hướng dẫn tái hiện kết quả.")
    caption(doc, "Nguồn chung gồm pilots/CONTRACT.md, adaptive/REPORT.md và quality/crosscheck/verified.json.")


def methods(doc):
    page(doc, TITLES[1])
    paragraph(doc, "Mỗi bài dùng 100 số khởi tạo ngẫu nhiên, gọi là hạt. Mỗi hạt tạo một bộ "
              "dữ liệu ban đầu để chấm ở ba tình huống liên quan. Ba tình huống này tạo một cụm. "
              "Năm bài tạo 500 cụm và 1.500 lượt chấm. Tính cả các cách đối chiếu phụ có 8.700 điểm.")
    sub(doc, "So sánh từng cặp trên cùng dữ liệu")
    paragraph(doc, "Ở mỗi tình huống, lấy điểm phương án mới trừ điểm đối chứng. Lấy trung bình "
              "cộng ba hiệu của cùng hạt, rồi tính trung bình và sai số trên 100 cụm. Mỗi tình huống "
              "có trọng số 1/3 do thiết kế. Tần suất thực tế chưa được biết.")
    data = [[KEYS[k], *[change(effect(k, c)) for c in SCENES], change(STUDIES[k]["worst"]["mean"])]
            for k in KEYS]
    table(doc, ["Bài", "Cơ sở", "Dịch chuyển", "Đảo chiều", "Hiệu cực tiểu"],
          data, [.65, 1.18, 1.61, 1.48, 1.58], {1,2,3,4}, "Hiệu điểm theo tình huống và mức thấp nhất")
    caption(doc, "adaptive/summary.json, scenarios và worst. Đơn vị của mỗi dòng theo trang 1.")
    sub(doc, "Hai cách đọc rủi ro cho kết quả khác nhau")
    paragraph(doc, "Với P04, cộng ba hiệu trung bình ở bảng rồi chia ba thu được khoảng +257,35. "
              "Ở cột cuối, trong mỗi hạt lấy điểm thấp nhất của phương án mới trừ điểm thấp nhất "
              "của đối chứng rồi mới tính trung bình. P04 giảm 376,72 theo thước đo này.")
    paragraph(doc, "Ví dụ, ở hai tình huống, điểm mới là 7 và 3, đối chứng là 2 và 5. Lấy hai "
              "mức thấp nhất rồi trừ cho nhau được 3 − 2 = 1. Nếu trừ từng cặp trước, hiệu "
              "nhỏ nhất lại bằng 3 − 5 = −2.")
    sub(doc, "Độ chắc chắn chỉ nằm trong mô phỏng")
    paragraph(doc, "Khoảng t 95% trên trang 1 tính riêng từng bài. Năm kiểm định hai phía cho hiệu "
              "chính dùng hiệu chỉnh Holm ở mức 5%. Giá trị p đã hiệu chỉnh của P02 là 0,0245, "
              "bốn bài khác đều dưới 0,0001. Riêng P02 có hiệu chính âm. So sánh từng tình huống "
              "và các phương án phụ chỉ dùng để tìm hiểu nguyên nhân.")
    caption(doc, "Giai đoạn phát triển dùng 30 hạt mỗi bài và lấy cơ sở làm phép chính. Các điểm đó "
            "không tham gia 100 cụm xác nhận của mỗi bài. Dung sai hòa là 10⁻⁸.")


def pricing(doc):
    page(doc, TITLES[2])
    paragraph(doc, "Với 1.000 hồ sơ và một biểu chung trong 12 tháng, có 1.872 cách kết hợp hai "
              "bậc bắt buộc và một bậc tùy chọn. Khách có thể giữ dịch vụ cũ, dùng lẻ hoặc ngừng dùng. "
              "Bên cung cấp vẫn phải mở ít nhất hai bậc trong phép xác nhận này.")
    paragraph(doc, "Đối chứng chọn biểu lãi cao nhất theo dự báo danh nghĩa. Phương án mới tính "
              "mức lãi bỏ lỡ so với biểu tốt nhất ở từng trạng thái thiết kế. Nó chọn biểu sao cho "
              "khoản bỏ lỡ lớn nhất trong sáu trạng thái giảm đến mức thấp nhất có thể. "
              "Cả hai chốt biểu trước khi biết thị trường.")
    report_table(doc, "pricing", "Lãi tăng thêm so với dịch vụ cũ, nghìn đồng trong 12 tháng")
    sub(doc, "Thắng đối chứng vẫn có thể lỗ")
    paragraph(doc, "Khi cơ cấu dịch chuyển về nhóm nhạy phí, biểu mới hơn đối chứng ở 79 hạt, "
              "hòa 1 và thua 20. Cả 100 hạt đều có lãi tăng thêm âm. Khi cơ cấu đổi hướng, "
              "mức lãi bỏ lỡ so với đối chứng tăng lên 3.186,18 nghìn đồng mỗi danh mục.")
    k, c = "pricing", "base"
    paragraph(doc, f"Nhóm theo dõi có thu nhập giả lập dưới 9 triệu đồng mỗi tháng. Ở cơ sở, "
              f"tỷ lệ người trong nhóm chọn gói có phí vượt 0,5% thu nhập "
              f"tháng giảm từ {num(metric(k,c,'watch_high_fee_pct','reference'))}% xuống "
              f"{num(metric(k,c,'watch_high_fee_pct'))}%. Tỷ lệ chọn gói cũng giảm từ "
              f"{num(metric(k,c,'watch_uptake_pct','reference'))}% xuống {num(metric(k,c,'watch_uptake_pct'))}%. "
              "Cần xem đồng thời gánh nặng phí và khả năng tiếp cận.")
    sub(doc, "Câu hỏi phát triển riêng về quyền chưa mở")
    value = DEMO["scenes"]["equal"]["paired"]["option_minus_immediate"]
    paragraph(doc, f"Một thử nghiệm riêng dùng 18 hạt phát triển để học và 12 hạt khác để chấm. "
              f"Trả phí chờ phản hồi rồi chọn mở hoặc hủy giúp tăng {num(value['mean'])} nghìn "
              "đồng so với quyết định ngay theo cùng mô hình. Nếu 15% phản hồi bị ghi ngược mà "
              "mô hình không biết, chênh lệch lại là "
              f"{change(float(NOISY['gain']))}. Phép thử dùng đối chứng khác và chưa được "
              "xác nhận trên hạt mới.")
    caption(doc, "Thiết kế trong pilots/pricing/PROTOCOL.md. Dữ liệu quyền chờ trong thư mục "
            "research/menu_option, tệp summary.json và sensitivity.csv.")


def deposits(doc):
    page(doc, TITLES[3])
    paragraph(doc, "Mỗi hạt gồm 8.000 hồ sơ. Với tối đa 12 nhóm đủ điều kiện, bên lập kế hoạch "
              "có thể giữ nguyên hoặc ưu đãi kỳ hạn 3, 6 hay 12 tháng. Lãi suất cộng thêm 10, 20 "
              "hoặc 30 điểm cơ bản mỗi năm. Mười điểm cơ bản bằng 0,10 điểm phần trăm. "
              "Quỹ chung và từng kỳ hạn đều có trần.")
    paragraph(doc, "Đối chứng tối đa hóa giá trị danh nghĩa. Phương án mới xét bốn đường giá trị "
              "vốn và khả năng nhiều người cùng thay đổi hành vi. Mục tiêu đặt 80% trọng số vào "
              "trung bình dự kiến, 20% vào đường bất lợi nhất. Khi chấm, mỗi hạt dùng chung 256 "
              "đường mô phỏng cho các phương án.")
    report_table(doc, "deposits", "Giá trị tăng thêm so với giữ nguyên, nghìn đồng trên toàn kỳ hạn")
    sub(doc, "Tách vốn mới khỏi tiền chuyển nội bộ")
    paragraph(doc, "Nếu một khoản 100.000 được tái tục nhờ ưu đãi nhưng 12.000 đến từ nguồn "
              "khác trong cùng tổ chức thì chỉ tính thêm 88.000. Vốn vượt nhu cầu phát sinh chi phí. "
              "Người vốn sẽ tự tái tục vẫn nhận lãi ưu đãi. Bỏ qua khoản này làm lợi ích có vẻ cao hơn.")
    paragraph(doc, "Trong ví dụ một năm của giao thức, lợi ích 1.600 phải trừ 20 cho vốn dư, "
              "72 cho chuyển nguồn, 100 ưu đãi và 0,40 liên hệ. Giá trị ròng còn 1.407,60. Nếu "
              "người đó chắc chắn tự tái tục thì chỉ còn hai khoản chi cuối, tức lỗ 100,40.")
    sub(doc, "Khi đường giá trị vốn đảo dốc")
    k, c = "deposits", "reversal"
    paragraph(doc, f"Trong 100 hạt, phương án mới thắng đối chứng cả 100 nhưng vẫn có 35 hạt "
              f"âm. Ở tình huống này, quy tắc cộng đều 10 điểm cho kỳ hạn 6 tháng đạt "
              f"{num(mean(k,c,'uniform'))}, cao hơn mức {num(mean(k,c))} của phương án mới. "
              "Cần kiểm độ bền trước biến động nguồn vốn và phản ứng của người tự tái tục.")
    caption(doc, "Nguồn tính chi phí và ví dụ trong pilots/deposits/PROTOCOL.md. Bảng so sánh "
            "dùng mẫu P03 thay thế. Xem lý do ở trang 5.")


def rejected(doc):
    page(doc, TITLES[4])
    paragraph(doc, "Ở hạt thứ 63 của lần xác nhận ban đầu, bộ giải báo thành công và khoảng cách "
              "tối ưu bằng 0. Bộ kiểm tìm được một phương án khả thi có mục tiêu tốt hơn nghiệm "
              "đối chứng. Chỉ một phản ví dụ như vậy đã đủ để bác bỏ tuyên bố tối ưu.")
    b = QA["excluded_initial_deposits"]
    paragraph(doc, f"Mục tiêu bị bác là {num(b['reference'])} nghìn đồng. Phương án khả thi do bộ "
              f"kiểm phát hiện đạt {num(b['challenger'])}, cao hơn {num(b['difference'])}. "
              "Không cần chứng minh phương án thứ hai tối ưu để chỉ ra sai sót của phương án thứ nhất.")
    caption(doc, "Chẩn đoán cùng một hạt, nghìn đồng trên toàn kỳ hạn", True, 11.5)
    rows = []
    for i, label in [(0, "Mặc định"), (2, "Tắt rút gọn")]:
        old, new = TRIALS[i:i+2]
        rows.append([label, num(old["evaluated_objective"]), num(-old["mip_dual_bound"]),
                     num(old["simulated_score"]), num(new["simulated_score"]-old["simulated_score"])])
    table(doc, ["Chế độ", "Mục tiêu", "Cận trên", "Điểm cũ", "Lợi thế mới"],
          rows, [1.3,1.27,1.25,1.28,1.40], {1,2,3,4}, "Phân biệt cận, mục tiêu và điểm P03")
    caption(doc, "pilots/round1/diagnostic.json. Ba cột tiền đầu thuộc đối chứng. Cột cuối là điểm "
            "ứng viên trừ điểm đối chứng. Cả hai dòng đều nằm ngoài mẫu báo cáo.")
    sub(doc, "Nếu giữ nghiệm lỗi thì điều gì xảy ra?")
    paragraph(doc, "Mục tiêu dùng khi chọn danh mục. Điểm chấm dùng dòng tiền mô phỏng sau "
              "khi chọn. Ở cả hai chế độ, điểm ứng viên giữ nguyên 68.877,89. Đối chứng bị chấm "
              "thấp làm lợi thế ứng viên tăng 7.422,36 nghìn đồng. Tắt bước rút gọn chỉ là phép "
              "chẩn đoán tại một hạt, chưa đủ để quy kết lỗi cho mọi phiên bản bộ giải.")
    sub(doc, "Quyết định loại dữ liệu và thử lại")
    paragraph(doc, "Dừng sau 62 cụm, loại đủ 186 lượt đã qua kiểm cùng hạt lỗi. Thay toàn bộ 100 "
              "hạt của P03 bằng tập mới sau khi sửa cách giải và khóa mã. Bốn bài còn lại giữ nguyên "
              "thứ tự và dữ liệu. Mục tiêu, trọng số và quy tắc tính điểm không đổi.")
    paragraph(doc, "Bản sửa trong repair/deposits/solver.py chia các nhóm làm hai phần và ghép "
              "các lựa chọn còn khả năng cải thiện. Bài toán tuyến tính cung cấp cận để loại các "
              "cặp không thể thắng nghiệm đang giữ. Lệnh dưới đây tái hiện lỗi của bản cũ.")
    code(doc, "python -m pilots.round1.diagnose")
    caption(doc, "Tái hiện trên Python 3.10.7, SciPy 1.15.3 và NumPy 2.2.6. Xem pilots/round1/README.md.")


def reserves(doc):
    page(doc, TITLES[5])
    paragraph(doc, "Với 3.000 hồ sơ, trần vốn tổng là 165.000 nghìn đồng, trần mỗi vùng bằng "
              "31% trần tổng. Đối chứng giữ đệm 5%. Phương án mới bảo vệ toàn danh mục trước "
              "hệ số nhu cầu 1,16 và một vùng bất kỳ trước mức 1,32. Đây là giới hạn thiết kế.")
    caption(doc, "Số danh mục vượt vốn tổng sau thực hiện trên 100 hạt", True, 11.5)
    chart(doc, figures, 1, 2.28)
    caption(doc, "adaptive/summary.json, reserves, over_count. Khi nhu cầu giảm, cả ba cách đều có "
            "0 lượt vượt tổng. Đệm 10% là phép so sánh phụ.")
    paragraph(doc, "Khi chấm tình huống tăng, nhu cầu nhân 1,20 trên toàn danh mục và 1,45 ở "
              "một vùng ẩn. Đó là cú sốc mạnh hơn thiết kế. So với đệm 5%, phương án theo vùng "
              "giảm từ 76 xuống 43 lần vượt tổng. Đệm 10% còn 13 lần.")
    data = []
    for name, m in [("Đệm 5%", "reference"), ("Theo vùng", "candidate"), ("Đệm 10%", "fixed_10")]:
        val = scene("reserves", "shift")["indicators"][m]
        data.append([name, num(mean("reserves","shift",m)), num(val["shortfall_k"]),
                     str(round(100*val["regions_over_count"]))])
    table(doc, ["Cách dự phòng", "Điểm", "Phần thiếu", "Lượt vượt vùng"],
          data, [1.76,1.43,1.52,1.79], {1,2,3}, "Chỉ tiêu sau cú sốc tăng nhu cầu")
    caption(doc, "Cùng nguồn, shift. Điểm và phần thiếu bình quân tính bằng nghìn đồng trong 12 tháng.")
    paragraph(doc, "Điểm trừ chi phí giữ vốn chưa phân bổ và phần thiếu, tránh phạt trùng nếu "
              "vừa vượt tổng vừa vượt vùng. Kế hoạch hợp lệ vẫn có thể vượt vốn sau biến động. "
              "Khi nhu cầu giảm, phương án mới thua đối chứng cả 100 hạt. Nên giữ cả đệm 10% "
              "trong vòng thử kế tiếp.")
    caption(doc, "Giới hạn, công thức phạt và tập cú sốc thiết kế trong pilots/reserves/PROTOCOL.md.")


def shifts(doc):
    page(doc, TITLES[6])
    paragraph(doc, "Một ngày có 750 hồ sơ và 68 người. Tối đa 24 người được dời giờ vào ca. "
              "Đối chứng xét một lần ở phút 30. Phương án mới cân nhắc thêm ở phút 90. Mỗi lần "
              "đều phải báo trước 30 phút và chỉ được dùng lượng hồ sơ đã đến. Quy tắc mới "
              "chọn mức điều động để hạn chế thiệt hại lớn nhất nếu dự báo tải sai.")
    caption(doc, "Hồ sơ đúng hạn tương đương mỗi ngày, làm tròn đến đơn vị", True, 11.5)
    chart(doc, figures, 2, 2.27)
    caption(doc, "adaptive/summary.json, shifts, means. Lịch cũ không mua quyền dời ca. Số tương "
            "đương trừ phạt chờ lâu, tồn, làm lại và chi phí điều động quy đổi.")
    rows = [[label, pair("shifts", c, "on_time"), pair("shifts", c, "long_wait_count"),
             pair("shifts", c, "moved_staff")] for c, label in zip(SCENES, ["Cơ sở", "Đến sớm", "Dồn cuối ngày"])]
    table(doc, ["Tải trong ngày", "Đúng hạn", "Chờ trên 120 phút", "Người dời ca"], rows,
          [1.54, 1.60, 1.93, 1.43], {1,2,3}, "Chỉ tiêu vật lý của ngày làm việc")
    caption(doc, "Cùng nguồn, indicators. Mỗi ô ghi phương án mới / đối chứng. Hai cột giữa đếm hồ sơ.")
    paragraph(doc, "Nếu cả ngày đến sớm hai giờ, xét hai lần làm giảm 26,07 điểm. Nếu đầu ngày "
              "cũng đến sớm nhưng sau đó hồ sơ dồn về cuối ngày, xét hai lần tăng 107,40 điểm so "
              "với một lần. Trong tình huống này, giữ nguyên lịch cũ lại cho điểm cao nhất.")
    paragraph(doc, "Ở cơ sở, hai cách điều động hòa 98 ngày trong 100 ngày. Không suy từ mức tăng "
              "trung bình 27,50 điểm ra số hồ sơ chắc chắn được xử lý thêm. Nên xác định trước "
              "mức chờ lâu có thể chấp nhận trong một phép thử ngoại tuyến khác.")
    caption(doc, "Quy tắc báo trước và chấm việc quay lại trong pilots/shifts/PROTOCOL.md.")


def refill(doc):
    page(doc, TITLES[7])
    paragraph(doc, "Trong 14 ngày có 180 máy và tối đa 604 chuyến tiếp quỹ. Đối chứng chốt "
              "lịch từ đầu kỳ. Phương án mới cập nhật vào đầu các ngày 4, 7 và 10, tính từ ngày 0. "
              "Nó chỉ thấy số bó có thể cấp và số đã cấp đến hết hôm trước. Nếu máy còn ba bó và "
              "cấp hết ba, ta chỉ biết nhu cầu ít nhất ba bó. Khi máy rỗng từ đầu, không suy ra cầu. "
              "Mô hình Poisson tính xác suất cầu đạt hoặc vượt số bó khả dụng khi máy cạn.")
    sub(doc, "Đọc dấu âm của điểm P13")
    paragraph(doc, "Điểm là số đối của tổng chi phí vận chuyển, tồn quỹ, thiếu bó và hụt mục tiêu "
              "cuối kỳ. Ở cơ sở, điểm tăng từ −49.085,83 lên −46.637,68, tức chi phí giảm 2.448,15 "
              "nghìn đồng. Cả 100 điểm âm không đồng nghĩa 100 lần kinh doanh thua lỗ.")
    rows = [[label, num(-mean("refill",c)), num(-mean("refill",c,"reference")),
             num(effect("refill",c)), pair("refill",c,"fill_rate", True)]
            for c,label in zip(SCENES, ["Cơ sở", "Cầu giảm", "Đảo chiều"])]
    table(doc, ["Tình huống", "Chi phí mới", "Đối chứng", "Tiết kiệm", "Đáp ứng (%)"],
          rows, [1.22,1.23,1.23,1.15,1.67], {1,2,3,4}, "Chi phí kỳ và tỷ lệ phục vụ")
    caption(doc, "adaptive/summary.json, refill. Chi phí tính theo nghìn đồng cho toàn mạng. Cột "
            "cuối ghi tỷ lệ số bó đáp ứng của phương án mới / đối chứng.")
    sub(doc, "Khoản tiết kiệm khi nhu cầu tăng trở lại")
    paragraph(doc, "Cầu giảm còn 40% trong bảy ngày đầu, sau đó tăng lên 160% mức gốc. Quy tắc "
              "mới giảm chi phí song tỷ lệ đáp ứng thấp hơn đối chứng. Phần tiết kiệm lớn nhất "
              "đến từ việc giảm khoản phạt cuối kỳ.")
    fields = [("Chuyến xe","transport_k"), ("Tồn quỹ","holding_k"), ("Thiếu bó","shortage_cost_k"),
              ("Cuối kỳ","terminal_cost_k")]
    savings = [metric("refill","reversal",f,"reference") - metric("refill","reversal",f)
               for _,f in fields]
    require(abs(sum(savings)-effect("refill","reversal")) < 1e-6, "Cash reconciliation")
    table(doc, [label for label,_ in fields], [[change(v) for v in savings]], [1.62,1.63,1.62,1.63],
          {0,1,2,3}, "Tiết kiệm từng khoản khi đảo chiều")
    caption(doc, "Chi phí đối chứng trừ chi phí mới. Số âm là khoản chi thêm. Tổng bằng +7.744,77.")
    paragraph(doc, "Muốn xem chi phí giảm có đáng với mức phục vụ giảm hay không, hãy chốt "
              "trước mức đáp ứng tối thiểu rồi so các lịch thỏa điều kiện đó trên dữ liệu mới.")
    caption(doc, "Nguồn thiết kế và ước lượng nhu cầu bị che khi cạn máy trong pilots/refill/PROTOCOL.md.")


def weight_rows():
    for k, focus in (("pricing","shift"), ("reserves","shift"), ("shifts","reversal")):
        rest = fmean(effect(k, c) for c in SCENES if c != focus)
        slope = effect(k,focus) - rest
        require(-slope < rest < 0, "Reconsider threshold")
        yield [KEYS[k], "Đảo chiều" if focus=="reversal" else "Dịch chuyển",
               num(-100*rest/slope)+"%", change(rest+.1*slope), change(rest+.5*slope)]


def sensitivity(doc):
    page(doc, TITLES[8])
    paragraph(doc, "Phân tích bổ sung này giữ nguyên các quyết định đã chấm. Chỉ thay tỷ trọng "
              "một tình huống bằng q rồi chia đều phần còn lại cho hai tình huống kia. Tại ngưỡng "
              "hòa, điểm trung bình của hai cách bằng nhau. Với ba dòng dưới đây, khi q cao hơn "
              "ngưỡng đó thì phương án mới có điểm trung bình cao hơn.")
    table(doc, ["Bài", "Tình huống", "Ngưỡng hòa", "q = 10%", "q = 50%"], list(weight_rows()),
          [.72, 1.6,1.52,1.33,1.33], {2,3,4}, "Độ nhạy của hiệu điểm khi đổi tỷ trọng")
    caption(doc, "Tính thêm từ adaptive/summary.json, scenarios. Hai cột cuối là chênh lệch mới "
            "trừ đối chứng theo đơn vị của trang 1. Không ước lượng xác suất thị trường.")
    paragraph(doc, "P02 cần tình huống dịch chuyển chiếm gần một nửa để hai phương án ngang nhau. "
              "Với P09, nếu chỉ một phần mười số ngày dồn tải muộn, lợi thế trung bình đã đổi "
              "dấu. Cùng một tỷ trọng không mang cùng ý nghĩa nghiệp vụ giữa hai bài.")
    sub(doc, "Tự tính ngưỡng của P04")
    paragraph(doc, "Nếu nhu cầu không tăng, lấy trung bình hai hiệu còn lại được −466,50. "
              "Nếu nhu cầu tăng, hiệu là +1.705,04. Khi thay đổi trọng số q, hiệu chung xấp xỉ "
              "−466,50 + 2.171,54 × q. Đặt bằng 0 cho ngưỡng xấp xỉ 21,48%. Đó là phép tính "
              "cho hai chính sách cố định. Chưa có khoảng bất định cho ngưỡng này.")
    sub(doc, "Đổi đối chứng cũng có thể đổi kết luận")
    late = fmean(effect("shifts", c, "delayed") for c in SCENES)
    paragraph(doc, "Ở P09, có thể giữ toàn bộ quyền dời ca đến lần xét thứ hai và chỉ dùng khi "
              "lượng hồ sơ vẫn cao. So với cách chờ đó, phương án mới có hiệu trung bình "
              f"{change(late)} điểm mỗi ngày, dù hơn đối chứng chính 27,50. Vì đây là phép so "
              "phụ, cần kiểm trên dữ liệu mới trước khi chọn lại đối chứng.")
    sub(doc, "Điều kiện cho vòng thử tiếp theo")
    paragraph(doc, "P03 và P13 đều có hiệu trung bình dương trong từng tình huống, nên chỉ đổi "
              "trọng số ba tình huống này không thể làm hiệu trung bình đổi dấu. Điều đó chưa giải "
              "quyết nguy cơ vốn mới bị tính trùng hoặc máy hết quỹ. Cần giữ các chỉ tiêu này khi "
              "thử trên một cơ chế sinh dữ liệu khác.")
    caption(doc, "Quy tắc dời ca chậm trong pilots/shifts/PROTOCOL.md. Phân tích trang này mang "
            "tính thăm dò, nằm ngoài năm phép kiểm chính.")


def practice(doc):
    page(doc, TITLES[9])
    paragraph(doc, "Bắt đầu ở thư mục gốc của mã nguồn phiên bản 2.1. Kích hoạt môi trường dự "
              "án theo README.md. Ví dụ dưới đây dùng hạt phát triển, chạy cục bộ và ghi vào "
              "một thư mục mới. Mỗi lần lặp cần chọn tên đầu ra chưa tồn tại.")
    sub(doc, "1. Khi nào thắng mà vẫn lỗ?")
    code(doc, "python -m workbench.revision run pricing --seed 4601 --scenario shift --out runs/p02-4601")
    captions = ["Biểu cố định", "Đối chứng", "Biểu mới", "Hiệu điểm"]
    vals = [num(float(DEV[k])) for k in ("baseline","reference","candidate")] + [change(float(DEV["delta"]))]
    table(doc, captions, [vals], [1.64, 1.61, 1.61, 1.64], {0,1,2,3}, "Kết quả hạt phát triển 4601")
    caption(doc, "pilots/pricing/by_seed.csv, 4601, shift. Đơn vị nghìn đồng trên 1.000 hồ sơ trong 12 tháng.")
    paragraph(doc, "Thử giải thích vì sao mức chênh dương không đủ để mở gói. Kể cả khi biết trước "
              f"tình huống, biểu tốt nhất trong lưới bắt buộc mở chỉ đạt {num(float(DEV['oracle']))}. "
              "Giữ nguyên dịch vụ hiện tại có lãi tăng thêm bằng 0. Lựa chọn này chưa được đưa vào "
              "lưới xác nhận.")
    sub(doc, "2. Tái kiểm bảng và từng quyết định")
    code(doc, "python -m workbench.revision verify")
    paragraph(doc, "Lệnh trên kiểm bảng điểm và thống kê đã lưu. Để kiểm cả bản ghi, đặt gói "
              "adaptive-1500.zip tương ứng phiên bản 2.1 cạnh thư mục adaptive ở gốc kho rồi chạy lệnh dưới đây.")
    code(doc, "python -m workbench.revision verify --archive adaptive-1500.zip")
    paragraph(doc, "Gói gồm 1.500 bản ghi và các tệp mô tả. Thêm tùy chọn --resolve để giải lại "
              "và đối chiếu từng quyết định bằng mã đã khóa. Kết quả trùng cho thấy khả năng tái "
              "lập. Muốn kết luận tối ưu còn phải kiểm cận hoặc duyệt đủ các lựa chọn.")
    paragraph(doc, "Kết quả kiểm gói phải có thông báo “8700 scores verified. Archive audited.” "
              "Nếu chỉ thấy “Table only.” thì mới kiểm bảng. Khi phát hiện chênh lệch, giữ nguyên "
              "bản ghi lỗi và kiểm mã băm của gói trong adaptive/summary.json.")
    sub(doc, "3. Ba câu hỏi khi xem lại mã")
    paragraph(doc, "Tại thời điểm quyết định, mô hình đã biết thông tin nào? Nếu thay dữ liệu "
              "tương lai, hành động đã khóa có đổi không? Nếu đổi mức phạt hoặc đối chứng thì "
              "kết luận còn giữ được đến đâu?")
    caption(doc, "Điểm bắt đầu cho kỹ sư gồm workbench/revision.py, quality/crosscheck/review.py "
            "và adaptive/observations.csv. Mỗi hạt chỉ đóng góp một cụm.")


def main():
    checked = verify()
    doc = template()
    for section in (intro, methods, pricing, deposits, rejected, reserves, shifts,
                    refill, sensitivity, practice):
        section(doc)
    stream = BytesIO()
    doc.save(stream)
    blob = clean(stream)
    reopened = Document(BytesIO(blob))
    require(len(reopened.inline_shapes) == 2 and len(reopened.tables) == 11, "Missing content")
    TARGET.write_bytes(blob)
    print(QA["disclaimer"])
    print(f"{checked} score rows. {TARGET.name} {len(blob)} bytes {sha256(blob).hexdigest()}")


if __name__ == "__main__":
    main()
