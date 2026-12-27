"""Build a workshop manuscript from the pinned public dispatch artifacts."""
from io import BytesIO
from pathlib import Path
from statistics import mean, stdev
from hashlib import sha256

from evidence import verify, consent_groups, SCENES, METHODS, EVENTS, FEES
from layout import (caption, chart, clean, num, page, paragraph as p, sub, table, template,
                    DISCLAIMER, require)

TARGET = Path(__file__).with_name("Dispatch_Review.docx")
TITLES = [
    "Có nên giữ lịch khi nguồn lực thay đổi?",
    "Ca 3701. Chọn lịch trước khi biết kết quả",
    "Kiểm phí từ từng dòng thay đổi",
    "Vì sao lịch dẫn trước lại thua?",
    "Cận trên cho biết điều gì?",
    "Đọc đúng kết quả của 100 danh mục",
    "Tình huống nào dễ đảo chiều?",
    "Khi nào phí làm đổi kết luận?",
    "Kiểm tra trước khi chốt hoặc tạm dừng",
    "Bài thực hành và câu hỏi phỏng vấn",
]
C, OUT, SAMPLES, STATS, PAIRS, EFFECTS, TOY = verify()
BLOCK, _ = consent_groups(C)
A = C["plans"]["candidate"]
B = C["plans"][C["reference"]]
Y, Z = OUT["candidate"], OUT[C["reference"]]
P, BY = STATS["primary"], STATS["scenarios"]
SAVING = -mean(r["friction"] for r in PAIRS.values())
FREE = mean(r["gross"]-r["spend"] for r in PAIRS.values())
CUT = -FREE/SAVING
REV = sum(len(s["reversed"]) for s in BY.values())
REACHED = sum(s["reached"] for s in BY.values())
LAB = "https://github.com/GauDenAQ/retail-decision-lab"
DESK = "https://gaudenaq.github.io/retail-decision-lab/desk/"


def n(x):
    return num(x, 0)


def sign(x, digits=0):
    return num(x, digits, True)


def figures():
    return {
        1: ("Số lượt theo kết quả cuối kỳ, mỗi tình huống có 100 danh mục",
            "dispatch/evidence/observations.csv, hiệu ứng viên trừ đối chứng đã chọn. Đơn vị là lượt.",
            list(SCENES.values()), ["Thắng","Hòa","Thua"],
            [[BY[k]["delta"][field] for k in SCENES] for field in ("wins","ties","losses")],
            0, 100, 20, "0"),
        2: ("Chênh lệch trung bình khi nhân đồng thời ba loại phí",
            "dispatch/evidence/observations.csv, giữ lịch và đối chứng cố định. Đồng trên một danh mục.",
            [f"{factor}%" for factor in range(0,201,50)], ["Đồng trên danh mục"],
            [[round(FREE + SAVING*factor/100,5) for factor in range(0,201,50)]],
            -10000, 25000, 5000, "0.00000"),
    }


def opening(doc):
    doc.add_paragraph(TITLES[0], style="Title")
    p(doc, "Sau khi xếp lịch, một nhân viên nghỉ, một số mã khách bị chặn liên hệ hoặc ngân sách giảm. "
      "Nếu lập lại từ đầu, một số việc phải hủy hoặc bàn giao. Liệu phần giá trị thu thêm có bù nổi "
      "chi phí đổi lịch trong 30 ngày tới?")
    sub(doc, "Quyết định dành cho chủ nhiệm nghiệp vụ")
    p(doc, "Nên tiếp tục thử trên dữ liệu giả lập và đo riêng chi phí xáo trộn trước khi cân nhắc "
      "thí điểm. Lợi thế của phương án tính phí ngay khi xếp phụ thuộc vào chi phí của ba việc "
      "gồm hủy, thay đề xuất và chuyển người phụ trách.")
    table(doc, ["Nếu giữ nguyên các lịch", "Chênh lệch", "Điều cần kiểm tra"], [
        ["Bỏ phí thay đổi", sign(FREE,2), "Lợi ích gộp có đủ bù thực chi?"],
        ["Dùng phí giả định", sign(P["mean"],2), "Hủy và bàn giao thực sự tốn bao nhiêu?"],
        ["Nhân đôi phí", sign(FREE+2*SAVING,2), "Kết luận nhạy với phí đến đâu?"],
    ], [2.04,1.22,3.24], {1}, "Độ nhạy của quyết định")
    caption(doc, "Đồng trên danh mục 1.000 khách trong 30 ngày. Dấu cộng có lợi cho lịch tính phí "
            "khi xếp so với lịch đối chứng chọn bằng dự báo. Bảng dùng lại các lịch đã giải.")
    sub(doc, "Lịch tính phí thua ở 30 danh mục")
    p(doc, f"Trong {P['n']} danh mục xác nhận, lịch tính phí khi xếp thắng {P['wins']} và thua "
      f"{P['losses']} sau khi lấy trung bình bốn tình huống. Khoảng tin cậy 95% cho chênh lệch "
      f"trung bình từ {sign(P['ci95'][0],2)} đến {sign(P['ci95'][1],2)} đồng. Các con số này "
      "chỉ mô tả cơ chế giả lập với mức phí đã đặt.")
    p(doc, f"Điểm đáng kiểm trước là ngưỡng {num(100*CUT,2)}% ở trang 8. Nếu cả ba mức phí cùng "
      "giảm xuống dưới ngưỡng này mà các lịch không đổi, lợi thế trung bình chuyển thành bất lợi.")
    p(doc, "Để tự kiểm, hãy quyết định ở trang 2 trước khi mở trang 4. Trang 5 giải thích "
      "cận tối ưu. Trang 6–8 phân tích mẫu xác nhận và giá trị của việc giảm xáo trộn. "
      "Hai trang cuối dành cho buổi diễn tập và phỏng vấn.")
    caption(doc, "Nguồn số liệu trong kho Retail Decision Lab 2.2 gồm dispatch/evidence/REPORT.md "
            "và observations.csv. Tài liệu dùng cho đào tạo, chưa tính chi phí vận hành phần mềm.")


def decide(doc):
    page(doc,TITLES[1])
    p(doc, f"Tình huống Kết hợp thuộc mẫu phát triển. Lịch gốc có {C['original']['contacts']} việc. "
      f"Quỹ giảm từ {n(C['original_budget'])} xuống {n(C['budget'])} đồng. NV07 vắng. "
      f"Trong 1.000 mã khách, {BLOCK['blocked']} mã bị chặn liên hệ. Trong số này, "
      f"{BLOCK['agreed']} khách đã đồng ý từ đầu và {BLOCK['never']} khách chưa đồng ý. "
      "Không lịch mới nào được chứa mã bị chặn.")
    sub(doc, "Chọn một trong sáu lịch hoặc ghi lý do tạm dừng")
    table(doc, ["Phương án", "Số việc", "Giữ chỗ", "Giá trị ròng", "Phí đổi", "Dự báo"],
          [[name,n(d["contacts"]),n(d["reserve"]),n(d["gain"]),n(d["friction"]),n(d["score"])]
           for k,name in METHODS.items() for d in [C["plans"][k]]],
          [1.63,.65,1.09,1.1,.89,1.14], {1,2,3,4,5}, "Sáu lịch trước khi biết kết quả",11,89)
    caption(doc, "Các khoản tính bằng đồng. Giá trị ròng đã trừ chi phí dự kiến của đề xuất và kênh. "
            "Lấy giá trị ròng trừ phí đổi để ra dự báo. Giữ chỗ chỉ dùng để kiểm quỹ.")
    p(doc, "Bốn lịch đầu lần lượt ưu tiên giữ việc cũ, giá trị, phần tăng so với bỏ việc và phần "
      "tăng trên một đồng giữ chỗ. Lập từ đầu dùng cùng bộ giải với lịch cuối nhưng bỏ qua lịch "
      "cũ lúc chọn. Cả sáu đều chịu phí đổi khi chấm.")
    sub(doc, "Khóa lựa chọn trước khi xem thực chi")
    p(doc, "Tìm điểm dự báo lớn nhất trong năm dòng đầu, ưu tiên dòng sớm hơn nếu hòa. "
      "Đó là đối chứng chính. Chỉ đề xuất dòng cuối khi điểm cao hơn hẳn đối chứng. "
      "Ghi lựa chọn và mức chênh lệch vào biên bản.")
    p(doc, f"Kiểm thêm dòng cuối. Có {A['usage'][0]} cuộc gọi, {A['usage'][1]} tin nhắn và "
      f"{A['usage'][2]} lượt qua ứng dụng. Ba hạn mức lần lượt là "
      f"{', '.join(map(str,C['capacity'][:2]))} và {C['capacity'][2]}. Quỹ còn "
      f"{n(C['budget']-A['reserve'])} đồng. Quỹ và lượt gọi còn dư chưa đủ để kết luận "
      "có thể thêm việc.")
    p(doc, "Ví dụ, một cuộc rà soát ở vùng của NV07 cần 20 phút. Đồng nghiệp NV03 cùng vùng "
      f"và đủ kỹ năng còn {C['staff'][2]['minutes']-A['loads'][2]} phút. Nếu việc mới cần "
      f"{n(SAMPLES['moved'][2][7])} đồng giữ chỗ thì vẫn phải điều chỉnh lịch hoặc từ chối việc đó.")
    caption(doc, "Nguồn lịch và danh sách chặn tại docs/desk/examples/3701-combined.json. Trạng thái đồng ý "
            "ban đầu lấy từ bộ sinh trong src/retail_lab/world.py. Chưa cần xem kết quả cuối kỳ.")


def offer(row):
    if row is None:
        return "Không có"
    code = ("P02","P03","P04")[row[1]]
    label = f"gọi NV{row[4]+1:02d}" if not row[3] else ("SMS" if row[3]==1 else "ứng dụng")
    return f"{code}, {label}"


def sample_rows():
    for action,label in EVENTS.items():
        i, earlier, later = SAMPLES[action]
        yield [label,f"KH{i+1:04d}",offer(earlier),offer(later),n(FEES[action])]


def ledger(doc):
    page(doc,TITLES[2])
    p(doc, "So từng mã khách giữa lịch cũ và lịch Tính phí khi xếp. Nếu mã bị chặn đã có lịch, "
      "phải hủy việc đó. Với khách được phép liên hệ, xét theo thứ tự bỏ việc, đổi đề xuất, "
      "rồi mới đến đổi người. Mỗi khách chịu nhiều nhất một khoản.")
    table(doc, ["Thay đổi", "Mã", "Lịch cũ", "Lịch mới", "Phí"],
          list(sample_rows()), [1.35,.88,1.83,1.9,.54], {4}, "Đối soát từng khách",11.5,84)
    caption(doc, "Mỗi loại lấy mã đầu tiên sau khi ghép hai lịch theo khách. P02 là gói dịch vụ, "
            "P03 là tái tục, P04 chỉ xếp việc rà soát. Mã khách và nhân viên đều giả lập. Đơn vị phí là đồng.")
    old, new = SAMPLES["changed"][1:]
    p(doc, f"KH0007 chuyển từ cuộc gọi {old[5]} phút sang SMS. Đổi kênh đã chịu "
      f"{n(FEES['changed'])} đồng nên không cộng phí bàn giao. Dòng này giải phóng "
      f"{n(old[7]-new[7])} đồng giữ chỗ, nhưng giá trị dự báo trước phí giảm {n(old[6]-new[6])} đồng.")
    p(doc, "KH0092 vẫn cần rà soát qua điện thoại. Việc chuyển từ NV07 sang NV03 giữ nguyên "
      "đề xuất và chỉ phát sinh 50 đồng. KH0156 có tên trong danh sách chặn nên phải hủy cuộc gọi. "
      "Hủy bắt buộc không tính phí.")
    sub(doc, "Đối chiếu số lượng rồi mới đối chiếu tiền")
    z = A["changes"]
    p(doc, f"Trong {BLOCK['blocked']} mã bị chặn, chỉ {BLOCK['cancelled']} mã có lịch phải hủy. "
      f"Còn {BLOCK['unscheduled']} mã không có lịch cũ, gồm {BLOCK['unscheduled_agreed']} khách "
      f"đã đồng ý từ đầu và {BLOCK['never']} khách chưa đồng ý. Nhóm này không phát sinh lượt hủy.")
    p(doc, f"Từ {C['original']['contacts']} việc cũ, trừ {z['withdrawn']} việc hủy bắt buộc và "
      f"{z['dropped']} việc bỏ chủ động. Còn {z['kept']} việc giữ nguyên, {z['changed']} việc đổi đề xuất "
      f"và {z['moved']} việc đổi người. Thêm {z['added']} việc mới thành {A['contacts']} việc.")
    p(doc, f"Phí đổi bằng {z['dropped']} × 600 + {z['changed']} × 200 + {z['moved']} × 50 = "
      f"{n(A['friction'])} đồng. Điểm dự báo bằng {n(A['gain'])} − {n(A['friction'])} = "
      f"{n(A['score'])} đồng.")
    caption(doc, "Khi đối chiếu JSON, cộng 1 vào chỉ số để tra mã hiển thị. Chẳng hạn chỉ số khách 6 ứng với KH0007.")


def reveal_rows():
    diff = [
        ("Giá trị dự báo trước phí",A["gain"],B["gain"]),
        ("Phí thay đổi",A["friction"],B["friction"]),
        ("Dự báo sau phí",A["score"],B["score"]),
        ("Lợi ích gộp cuối kỳ",Y["gross"],Z["gross"]),
        ("Thực chi",Y["spend"],Z["spend"]),
        ("Kết quả sau phí",Y["realized"],Z["realized"]),
    ]
    return [[title,n(a),n(b),sign(a-b)] for title,a,b in diff]


def reveal(doc):
    page(doc,TITLES[3])
    delta, final = A["score"]-B["score"], Y["realized"]-Z["realized"]
    p(doc, "Ở ca 3701, đối chứng mạnh nhất theo dự báo là Lập từ đầu. Theo quy tắc đã chốt, "
      f"lịch Tính phí khi xếp được chọn vì dẫn {n(delta)} đồng. Sau khi mở kết quả mô phỏng "
      f"30 ngày, lịch này lại thấp hơn {n(-final)} đồng.")
    table(doc, ["Khoản mục", "Tính phí khi xếp", "Lập từ đầu", "Chênh lệch"],
          reveal_rows(),[2.32,1.56,1.31,1.31],{1,2,3},"Đối soát kết quả sau khi chốt")
    caption(doc, "Đồng trên danh mục. Cột cuối lấy lịch tính phí trừ lịch lập từ đầu. "
            "Chênh lệch âm ở hàng phí là tiền tiết kiệm. Chênh lệch dương ở hàng thực chi là chi nhiều hơn.")
    sub(doc, "Một phép trừ để phát hiện đảo chiều")
    saved, gross, spend = B["friction"]-A["friction"], Y["gross"]-Z["gross"], Y["spend"]-Z["spend"]
    p(doc, f"Trước khi mở nhãn, giá trị dự báo trước phí thấp hơn {n(B['gain']-A['gain'])} đồng, "
      f"nhưng tiết kiệm {n(saved)} đồng phí. Cuối kỳ, lợi ích gộp tăng {n(gross)} đồng, trong khi "
      f"thực chi tăng {n(spend)} đồng. Vậy {n(gross)} − {n(spend)} + {n(saved)} = {n(final)} đồng.")
    p(doc, f"Nếu giữ lợi ích gộp và phí, chênh lệch thực chi lớn nhất để hòa là {n(gross+saved)} đồng. "
      f"Thực chi vượt ngưỡng này đúng {n(-final)} đồng. Cả hai lịch đều nằm trong quỹ.")
    sub(doc, "Có thể kết luận thuật toán sai không?")
    p(doc, "Chưa thể. Bộ giải tìm cách tăng điểm dự báo từ dữ liệu đầu kỳ. Khi chấm, bộ mô phỏng dùng cùng "
      "biến động nhu cầu theo khách cho cả sáu lịch. Chọn lại lịch sau khi mở nhãn sẽ làm sai "
      "phép thử. Ca phát triển này cũng không góp vào 100 danh mục xác nhận.")
    p(doc, "Trong mô hình, P04 luôn chi đủ. Với P02 và P03, mỗi khách có một số ngẫu nhiên "
      "từ 0 đến dưới 1. Khi số đó dưới 0,60, mô hình ghi nhận đủ chi phí. Các trường hợp còn "
      "lại chỉ chịu phí kênh. Lịch khác nhau vì vậy có thể có thực chi rất khác nhau.")
    caption(doc, "Kết quả diễn tập trong docs/desk/examples/3701-combined-outcomes.json. "
            "Cách tính thực chi theo đề xuất được mô tả tại quality/replan/README.md.")


def proof(doc):
    page(doc,TITLES[4])
    p(doc, "Chọn tối đa một đề xuất cho mỗi khách đủ điều kiện. Mỗi cuộc gọi cần một người "
      "đúng vùng và kỹ năng. Giữ tổng tiền, lượt mỗi kênh và phút mỗi người trong hạn mức. "
      "Bộ giải tối đa hóa tổng giá trị dự báo ròng trừ phí đổi lịch.")
    sub(doc, "Tự chứng minh tối ưu với hai khách")
    p(doc, "Quỹ 5.000 đồng, một lượt gọi, một tin nhắn và một nhân viên đủ kỹ năng. "
      "Khách A đã hẹn gọi, khách B chưa có lịch. Bỏ A mất 600 đồng. Bỏ B không mất phí.")
    table(doc, ["Lựa chọn", "Trước phí", "Giữ chỗ", "Phí đổi", "Sau phí"],
          [[choice,n(t["gain"]),n(t["reserve"]),n(f),n(t["gain"]-f)]
           for t,choice,f in zip(TOY,("A giữ cuộc gọi","A đổi sang SMS","Gọi B để rà soát"), (0,200,0))],
          [2.08,1.2,1.15,.95,1.12],{1,2,3,4},"Ví dụ kiểm cận bằng tay")
    p(doc, "Gửi SMS cho A và gọi B cần giữ chỗ 3.700 đồng. Điểm đạt 2.900 + 5.000 = 7.900 đồng. "
      "Để chứng minh không lịch nào tốt hơn, tạm trừ 1.900 đồng cho mỗi cuộc gọi. "
      "Khi đó A đạt tối đa 2.900, B đạt tối đa 3.100. Vì hạn mức chung chỉ có một lượt gọi, "
      "cộng lại nhiều nhất 1.900. Cận trên là 7.900, đúng bằng lịch vừa tìm.")
    sub(doc, "Khi vẫn còn khoảng cách đến cận")
    p(doc, "Ở quy mô lớn, bộ giải dùng quy hoạch tuyến tính để ước giá tài nguyên rồi tìm "
      "lịch nguyên trên tập lựa chọn thu hẹp. Bộ kiểm dùng giá không âm và số học nguyên để "
      "tính lại cận. Chạm cận mới được ghi BOUND_MET.")
    p(doc, "Có thể hình dung cận bằng cách cho mỗi khách chọn phương án tốt nhất sau khi "
      "trừ giá tài nguyên, kể cả bỏ việc. Cộng lại giá của toàn bộ hạn mức sẽ bù ít nhất phần "
      "đã trừ, vì không lịch hợp lệ nào được dùng quá hạn mức.")
    p(doc, f"Ở ca 3701, cận {n(C['ceiling'])} trừ điểm {n(A['score'])} còn {n(C['ceiling']-A['score'])} "
      "đồng. FEASIBLE xác nhận lịch khả thi. Nếu có lịch tốt hơn thì phần tăng dự báo không "
      "vượt khoảng này. Cận không giới hạn sai số cuối kỳ.")
    caption(doc, "Ví dụ và quy tắc chứng nhận trong dispatch/CONTRACT.md và dispatch/ALGORITHM.md.")


def study(doc):
    page(doc,TITLES[5])
    p(doc, "Mỗi hạt mô phỏng tạo một danh mục gồm 1.000 khách, tám nhân viên và một lịch gốc "
      "trong 30 ngày. Mỗi biến động bắt đầu từ cùng lịch ấy. Khi chấm một đề xuất, mọi phương án "
      "dùng chung kết quả ẩn của khách. Vì vậy có thể so từng cặp.")
    table(doc, ["Tình huống", "Quỹ còn", "Người vắng", "Bị chặn", "Cặp lịch"],
          [[SCENES[k],f"{q}%",str(absent),f"{w}%",str(BY[k]["delta"]["n"])]
           for k,q,absent,w in zip(SCENES,(100,100,75,80),(1,0,0,1),(0,10,0,6))],
          [1.86,1.09,1.29,1.18,1.08],{1,2,3,4},"Thiết kế ghép cặp")
    caption(doc, "Tỷ lệ bị chặn tính trên cả danh mục, kể cả khách chưa đồng ý từ đầu. Chỉ hủy nếu mã bị chặn "
            "đã có lịch. Cùng một nhân viên nghỉ trong hai tình huống có người vắng. Mỗi cặp so lịch tính phí "
            "khi xếp với đối chứng tốt nhất theo dự báo.")
    sub(doc, "Vì sao 2.400 dòng chỉ cho 100 quan sát độc lập?")
    refs = sum(s["references"].get("rebuild",0) for s in BY.values())
    p(doc, f"Mỗi tình huống có sáu lịch. Theo quy tắc ở trang 2, Lập từ đầu làm đối chứng "
      f"{refs} lần, Giữ lịch {len(PAIRS)-refs} lần. Luôn chấm lịch Tính phí khi xếp, kể cả khi "
      "hòa hoặc thua dự báo. Lấy điểm cuối kỳ của lịch này trừ điểm cuối kỳ của đối chứng.")
    p(doc, "Lấy trung bình bốn hiệu trong từng danh mục rồi lấy trung bình 100 số đó. "
      "Nếu coi 400 tình huống là độc lập, ta bỏ qua việc dùng chung khách, lịch đầu kỳ và nhãn. "
      "Khi đó cách tính sai số chuẩn không còn phù hợp.")
    sub(doc, "Đọc độ bất định theo đơn vị danh mục")
    p(doc, f"Độ lệch chuẩn {num(P['sd'])} đồng chia cho căn bậc hai của 100 cho sai số chuẩn "
      f"{num(stdev(EFFECTS)/10)} đồng. Kiểm định t hai phía với 99 bậc tự do cho p = "
      f"{num(P['p_two_sided'],7)}. Khoảng 95% ở trang 1 áp dụng cho trung bình khi giữ nguyên "
      "bộ sinh và giả định.")
    p(doc, f"Trung vị {sign(P['median'],2)} đồng và phân vị 10% {sign(P['p10'],2)} đồng cho thấy "
      "mức phân tán giữa các danh mục. Không dùng khoảng của trung bình để cam kết kết quả "
      "cho một danh mục mới.")
    caption(doc, "Xem dispatch/PROTOCOL.md, dispatch/evidence/seeds.json và quality/dispatch_stats/verify.R.")


def risks(doc):
    page(doc,TITLES[6])
    p(doc, f"Có {REV}/{len(PAIRS)} lần lịch tính phí dẫn trước theo dự báo nhưng thua khi mở nhãn. "
      "Bảng và biểu đồ dưới đây chỉ mô tả từng tình huống. Phép kiểm chính vẫn là trung bình "
      "trên 100 danh mục.")
    caption(doc, "Hình 1. Số lượt thắng, hòa và thua sau thực chi trên 100 danh mục mỗi nhóm",True,11.5)
    chart(doc,figures,1,2.26)
    caption(doc, "Nguồn bảng observations.csv. So với đối chứng riêng của từng lượt. "
            "Hòa khi hai kết quả cuối kỳ bằng nhau đến đồng.")
    table(doc, ["Tình huống", "Dự báo", "Cuối kỳ", "Phân vị 10%", "Đảo chiều"],
          [[name, sign(s["plan"]["mean"],2),sign(s["delta"]["mean"],2),
            sign(s["delta"]["p10"],2),str(len(s["reversed"]))]
           for k,name in SCENES.items() for s in [BY[k]]],
          [1.53,1.16,1.26,1.38,1.17], {1,2,3,4}, "Đánh đổi và tổn thất theo tình huống",11,78)
    caption(doc, "Dự báo và cuối kỳ là chênh lệch trung bình. Phân vị tính trên hiệu cuối kỳ. "
            "Đơn vị là đồng. Cột cuối đếm số lượt đảo chiều.")
    p(doc, "Khi chỉ chặn liên hệ, số lần thắng nhiều hơn số lần thua nhưng hiệu trung bình "
      "lại âm. Đếm lượt thắng bỏ qua độ lớn của từng lần mất điểm.")
    (seed,k),worst = min(PAIRS.items(),key=lambda t:t[1]["realized"])
    p(doc, "Đảo chiều đòi hỏi đồng thời dự báo tốt hơn và kết quả thấp hơn. Các lượt hòa "
      "dự báo không được tính là đảo chiều, ngay cả khi kết quả về sau kém hơn.")
    p(doc, f"Ca thấp nhất trong 400 lần thay đổi là hạt {seed}, quỹ còn 75%. Dự báo hơn "
      f"{n(worst['score'])} đồng. Lợi ích gộp giảm {n(-worst['gross'])}, thực chi tăng "
      f"{n(worst['spend'])}, phí giảm {n(-worst['friction'])}. Chênh lệch cuối kỳ "
      f"là {n(worst['realized'])} đồng. Ca này được chọn sau khi xem kết quả.")


def sensitivity(doc):
    page(doc,TITLES[7])
    p(doc, f"Giữ nguyên lịch và đối chứng. Trước phí thay đổi, lịch tính phí khi xếp kém {num(-FREE)} đồng "
      f"trung bình trên mỗi danh mục. Với phí đã đặt, lịch này tiết kiệm {num(SAVING)} đồng "
      "do ít xáo trộn hơn. Tổng hai phần cho hiệu trung bình ở trang 1.")
    caption(doc, "Hình 2. Chênh lệch cuối kỳ theo tỷ lệ phí, đồng trên danh mục",True,11.5)
    chart(doc,figures,2,2.38)
    caption(doc, "Nguồn bảng observations.csv. Nhân đồng thời cả ba mức phí với cùng hệ số. "
            "Nhãn làm tròn đến đồng, giá trị trong bảng tính nhúng giữ đủ chữ số.")
    sub(doc, "Tính điểm hòa vốn trong mô phỏng")
    p(doc, f"Gọi k là hệ số phí. Chênh lệch trung bình bằng {num(FREE,4)} + {num(SAVING,4)} × k. "
      f"Đặt biểu thức này bằng 0, thu được k ≈ {num(100*CUT,2)}%. Nếu chỉ tính một phần tư phí, "
      f"hiệu còn {sign(FREE+.25*SAVING,2)} đồng. Nếu tính một nửa, hiệu là "
      f"{sign(FREE+.5*SAVING,2)} đồng.")
    table(doc, ["Hai trường hợp cần so", "Bỏ phí", "Đúng giả định", "Gấp đôi"],
          [[SCENES[k],sign(s["free"],2),sign(s["delta"]["mean"],2),sign(s["double"],2)]
           for k in ("withdrawals","contraction") for s in [BY[k]]],
          [2.24,1.24,1.57,1.45], {1,2,3},"Hai tình huống phản ứng khác nhau với phí",11,85)
    p(doc, "Khi phí gấp đôi, cả hai tình huống trên đều có hiệu dương. Với phí gốc, chỉ trường hợp "
      "quỹ còn 75% có hiệu dương. Muốn biết lịch mới sẽ ra sao khi đổi giá, cần giải lại cả sáu "
      "phương án và chọn lại đối chứng trước khi chấm.")
    caption(doc, "Đây là phép kiểm độ nhạy sau khi có dữ liệu. Chưa đo giá bàn giao hoặc thời gian hủy tại đơn vị vận hành.")


def controls(doc):
    page(doc,TITLES[8])
    p(doc, "Trên Bàn điều phối, chọn một lịch để so với lịch gốc, ghi quyết định rồi mới mở "
      "kết quả. Nếu thiếu căn cứ, chọn Tạm dừng và lưu lý do. Khi đó cả sáu kết quả đều là "
      "giả định. Chưa có mô hình chi phí chờ để tính điểm cho việc dừng.")
    table(doc, ["Dấu hiệu cần dừng", "Việc phải làm trước khi xem xét lại"],[
        ["Quyền liên hệ chưa rõ", "Đối chiếu từng dòng. Chỉ giữ khách đã đồng ý và không bị chặn."],
        ["Thiếu người hoặc quá tải", "Kiểm vùng, kỹ năng, phút từng người và số lượt từng kênh. Không giao việc cho người vắng."],
        ["Phí đổi lịch chưa xác minh", "Đo thời gian hủy, đổi đề xuất và bàn giao riêng. Kiểm cả chi phí chạy phần mềm."],
        ["Dự báo thiếu căn cứ", "So giả định nhu cầu và thực chi với kịch bản bất lợi. Giữ nguyên dấu vết quyết định trước khi mở nhãn."],
    ],[2.28,4.22],set(),"Bốn lý do tạm dừng",11.5,100)
    p(doc, "Nếu phát hiện sai quyền, trùng khách hoặc vượt quỹ, loại lịch vi phạm trước khi "
      "so điểm. Điều kiện bắt buộc không thể được bù bằng dự báo cao hơn.")
    sub(doc,"Ba lớp kiểm chéo")
    p(doc, "Kiểm sổ bằng mã trong quality/replan. Bộ kiểm tái tạo nguồn đề xuất, tải nhân viên, "
      "phí và cận. Nó dùng lại một phần dữ liệu và mã nền nên có thể bỏ sót lỗi chung. "
      "Muốn so đúng từng lựa chọn, cần giải lại và đối chiếu lịch.")
    p(doc, "Mã R kiểm thống kê từ bảng 2.400 dòng. Khi bỏ lần lượt từng danh mục, trung bình "
      f"nằm trong khoảng {num(min((sum(EFFECTS)-v)/99 for v in EFFECTS))} đến "
      f"{num(max((sum(EFFECTS)-v)/99 for v in EFFECTS))} đồng. Phép kiểm bổ sung này dùng lại "
      "cùng mẫu. Bảng tổng hợp không chứng minh tính hợp lệ của từng cuộc gọi.")
    p(doc, "Kiểm quyết định trên máy. So mã lượt và phiên bản với sổ cục bộ trước khi chốt. "
      "Khi có xung đột, đọc lại trạng thái. Tệp xuất rời không chứng minh ai đã quyết định. "
      "Trang mẫu chỉ giữ lựa chọn trong phiên.")
    caption(doc, "Phạm vi kiểm tại desk/README.md, desk/LEDGER.md, quality/replan/README.md "
            "và quality/dispatch_stats/README.md. Không nhập dữ liệu thật hoặc phát lệnh liên hệ.")


def workshop(doc):
    page(doc,TITLES[9])
    p(doc, "Mở ",("Bàn điều phối", DESK), " và thử ca 3701 Kết hợp. Từ thư mục gốc của ",
      ("kho mã", LAB), ", có thể chạy các lệnh dưới đây trong môi trường Python 3.10 đã cài theo "
      "README. Lệnh cuối cần R và gói jsonlite.")
    table(doc, ["Lệnh từ thư mục gốc", "Kết quả cần kiểm"], [
        ["python -m desk.examples","Đối chiếu 12 tình huống đã lưu."],
        ["python -m dispatch.publication verify","Kiểm bảng gồm 2.400 dòng."],
        ["python -m pytest -q dispatch/test_counterexample.py","Thử ca bỏ sót hai đề xuất tốt."],
        ["Rscript --vanilla quality/dispatch_stats/verify.R","Kiểm hiệu trung bình và khoảng t."],
    ],[3.9,2.6],set(),"Bốn lệnh tự kiểm",11,80)
    sub(doc, "Ba câu hỏi cho buổi bảo vệ")
    p(doc, "1. Trong 510 khách, mỗi người có một lựa chọn gửi SMS. Quỹ 198, đủ lượt gửi. "
      "Giá trị bằng khoản giữ chỗ, đều là 100 trừ lựa chọn thứ 481 và 482 bằng 99. Không có "
      "lịch cũ. Nếu bộ giải chỉ đạt 100 điểm, hãy tìm một lịch tốt hơn và chứng minh tối ưu.")
    p(doc, "2. Khi đã biết kết quả cuối kỳ của cả sáu lịch, vì sao không chọn đối chứng tốt nhất "
      "theo kết quả này? Nêu một ca đảo chiều và giải thích bằng lợi ích gộp, thực chi, phí.")
    p(doc, "3. Chủ nhiệm đề nghị triển khai vì trung bình dương. Bạn sẽ yêu cầu đo khoản nào "
      "trước? Nêu tình huống bắt buộc loại việc dù dự báo có lợi.")
    sub(doc, "Đáp án đối chiếu và thang 10 điểm")
    p(doc, "Câu 1 được 4 điểm nếu chỉ ra 99 + 99 = 198 và quỹ là cận trên. Giới hạn 480 khách "
      "được xét lại mỗi lượt có thể bỏ sót cả hai. Bộ giải tham chiếu đạt 100, cận 198. "
      f"Trong mẫu xác nhận chỉ {REACHED}/{len(PAIRS)} lượt chạm cận.")
    p(doc, "Câu 2 được 3 điểm khi nêu được lỗi nhìn trước và tính lại ca 3701 ở trang 4. "
      "Câu 3 được 3 điểm khi tách ba loại phí và loại mọi mã bị chặn hoặc chưa đồng ý. Khi trình bày trên CV, "
      "ghi rõ phần đã tự làm, phép kiểm đã chạy và phạm vi mô phỏng.")
    caption(doc, "Mẫu thực hành không có chức năng phê duyệt, nhận diện người dùng hoặc kết nối ngân hàng.")


def compose():
    doc = template()
    for section in (opening,decide,ledger,reveal,proof,study,risks,sensitivity,controls,workshop):
        section(doc)
    stream = BytesIO()
    doc.save(stream)
    return clean(stream)


if __name__ == "__main__":
    blob = compose()
    require(blob == compose(), "Nondeterministic output")
    TARGET.write_bytes(blob)
    require(TARGET.read_bytes() == blob, "Delivery changed")
    print(DISCLAIMER)
    print(TARGET.name, len(blob), "bytes", sha256(blob).hexdigest())
