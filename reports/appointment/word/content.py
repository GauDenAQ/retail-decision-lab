"""Vietnamese publication text and editable tables and charts for P07."""

from decimal import Decimal, ROUND_HALF_UP

from reports.dispatch.word.layout import caption, chart, font, page, paragraph as p, sub, table

from .evidence import (A, ALL, B, C, EXAMPLE, GATE, H, MAIN, MATRIX, METHODS, N,
                       POLICIES, REG, REVIEW, SUMMARY, TAIL, require)

TITLE = "Giữ hẹn khi bốn chuyên viên nghỉ giữa ca"
ISSUE = "https://github.com/GauDenAQ/retail-decision-lab/issues/"
LINKS = {
    "study": ISSUE+"32",
    "result": ISSUE+"32#issuecomment-8120577519",
    "incident": ISSUE+"31",
}
NAMES = {"reference":"Danh nghĩa", "candidate":"Ứng viên", "p07":"P07 gốc", "baseline":"Giữ lịch"}
KEYS = ("R30", "candidate", "R0", "R60")
LABEL = {"R30":"R30", "candidate":"Ứng viên", "R0":"R0", "R60":"R60"}
S = MAIN["d_score"]
X = MAIN["d_utility"]
Y = MAIN["d_bad"]
CHOSEN = MAIN["chosen"]
REF = MAIN["reference"]
FEE = MAIN["fee"]


def f(value, places=0, signed=False):
    x = Decimal(str(value)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return ("+" if signed and x>0 else "") + format(x, f",.{places}f").translate(
        str.maketrans(",.-", ".,−"))


def delta(value, places=0):
    return f(value, places, True)


def rate(ratio, places=3):
    return f(100*ratio, places)+"%"


def tab(d, title, columns, rows, widths, align=None, *, size=11.5, pad=72):
    nums = set(range(1,len(columns))) if align is None else set(align)
    table(d,columns,rows,widths,nums,title,size=size,padding=pad)


def note(d, text):
    caption(d,text,size=10.5)


def figures():
    return {
        1: ("Chênh điểm sau quy đổi của R30 so với lịch danh nghĩa, số ca",
            "trial/observations.csv, policy R30, dấu d_utility, 1.024 ca",
            ["Tăng điểm","Bằng điểm","Giảm điểm"], ["Số ca"],
            [[X[k] for k in ("wins","ties","losses")]], 0,650,100,"0"),
        2: ("Số ca theo mức thay đổi từ một đến bảy hẹn, bỏ riêng nhóm bằng nhau",
            "trial/observations.csv, policy R30, phân phối d_bad, loại 629 ca d_bad bằng 0",
            [str(i) for i in range(1,8)], ["Ít hẹn lỡ hơn (ca)","Nhiều hẹn lỡ hơn (ca)"],
            [[TAIL[sign*i] for i in range(1,8)] for sign in (-1,1)],0,130,20,"0"),
    }


def opening(d):
    d.add_paragraph(TITLE,style="Title")
    p(d,"Khi mỗi vùng mất một chuyên viên, có nên đổi lịch để giữ hẹn tốt hơn? "
      "Trong 1.024 ca giả lập, quy tắc R30 đạt cả hai điều kiện đã đăng ký. "
      "Đề xuất thử tiếp dưới sự giám sát của người xếp ca, với quyền giữ nguyên lịch.")
    sub(d,"Hai kết quả cần đọc cùng nhau")
    p(d,"R30 chọn một trong bốn lịch trước khi biết thời lượng thực hiện. "
      "Đối chứng là lịch danh nghĩa, lập theo thời lượng dự kiến. Mỗi hàng trong bảng lấy "
      "kết quả của R30 trừ kết quả đối chứng trong cùng ca.")
    tab(d,"Hai điều kiện đã đăng ký",["Chỉ tiêu theo ca","Hiệu trung bình","Cận một phía","Cần đạt"],
        [["Điểm quy đổi, đồng",delta(X["mean"],2),"Cận dưới "+delta(GATE["lower_utility"],2),"> 0"],
         ["Số hẹn bất lợi",delta(Y["mean"],6),"Cận trên "+delta(GATE["upper_bad"],6),"≤ 0"]],
        [2.00,1.56,1.95,.99])
    note(d,"Nguồn trial/summary.json, primary và policies.R30. Mỗi cận t có mức tin cậy xấp xỉ 95%. "
         "Hai cận được xét đồng thời để ra quyết định. Mức 95% chỉ áp dụng cho từng cận riêng.")
    p(d,"Một hẹn bất lợi là hẹn cũ còn chờ tại phút 125 mà khách không được phục vụ trong ca "
      "hoặc bắt đầu muộn hơn giờ hẹn trên 30 phút. R30 trừ thêm 14.000 đồng mô phỏng cho mỗi "
      "hẹn như vậy. Điểm phản ánh quy ước đánh giá, chưa đo lợi nhuận hay chi phí bồi thường thực tế.")
    sub(d,"Mức trung bình che khuất điều gì?")
    p(d,f"R30 tăng điểm sau quy đổi ở {f(X['wins'])} ca. Trong đó {f(MATRIX[1,1])} ca có nhiều hẹn "
      f"bất lợi hơn đối chứng. Xét toàn bộ lô, số hẹn bất lợi tăng ở {f(Y['losses'])} ca "
      f"và giảm ở {f(Y['wins'])} ca. Không thể hứa bảo vệ từng lời hẹn chỉ từ hiệu bình quân.")
    p(d,f"Ngay cả với R30, còn {f(CHOSEN['totals']['bad'])} hẹn bất lợi trên {f(CHOSEN['cohort'])} "
      f"hẹn trong phạm vi so sánh, tương đương {rate(CHOSEN['pooled_bad_rate'])}. "
      "Vì vậy, cải thiện so với lịch danh nghĩa chưa đủ để kết luận mức phục vụ đã chấp nhận được.")
    p(d,"Trước khi dùng để hỗ trợ điều hành, cần xác định riêng hẹn nào không được phép hủy "
      "và khách nào không thể đến sớm. Mô hình hiện tại coi mọi việc đều sẵn sàng.")
    note(d,"Tra cứu theo trang. Mẫu và phương pháp ở trang 2–5. Điểm, hẹn và các ca bất lợi ở "
         "trang 6–9. Bốn phép so và chi phí chạy ở trang 10–13. Hướng dẫn đối chiếu ở trang 14.")
    p(d,("Đăng ký và nhật ký đợt 2",LINKS["study"]),"     •     ",
      ("Biên bản kết quả",LINKS["result"]))


def scope(d):
    page(d,"Lô nào được dùng để kết luận?")
    p(d,"Câu hỏi xuất phát từ một tình huống khó xử. Lịch giúp hoàn tất nhiều việc có giá trị cao "
      "cũng có thể khiến nhiều khách đã hẹn phải chờ. Nhóm phát triển thử nhiều mức quy đổi "
      "trước khi chọn ngưỡng 30 phút và trọng số 14.000 đồng cho giả thuyết chính.")
    tab(d,"Phân biệt các nguồn bằng chứng",["Nguồn","Quan sát","Vai trò trong báo cáo"],
        [["Phát triển","30 ca cũ, hạt 19701–19730","Đặt giả thuyết, kiểm phép tính."],
         ["Đợt 1, #31","330 ca đã chốt riêng, chưa chấm ca nào","Dừng ở bước lập lịch. Loại cả 1.024 hạt của lô."],
         ["Chẩn đoán","Hạt 220950 trên dữ liệu phát triển khác","Thử một cơ chế có thể gây lỗi."],
         ["Đợt 2, #32","1.024 ca mới, mỗi ca 144 hồ sơ","Chỉ lô này dùng cho hai điều kiện chính."]],
        [1.28,2.27,2.95],align=())
    note(d,"Nguồn incident/README.md, research/appointment_trial/PROTOCOL.md và diagnostic.json. "
         "Kế hoạch mới không trùng hạt với toàn bộ kế hoạch đã dừng.")
    sub(d,"Vì sao không nối tiếp lô đã dừng?")
    p(d,"Đợt đầu dừng tại chỉ số 330, khi bộ kiểm báo lỗi lập lịch. Nhật ký cũ gộp nhiều loại lỗi "
      "vào cùng một thông báo. Ca chẩn đoán cho thấy có thể gặp giới hạn tìm kiếm dù đã có "
      "nghiệm khả thi. Chưa xác định đó là nguyên nhân thật của lần dừng.")
    p(d,"Bản 2 cho phép một ngoại lệ hẹp khi gặp đúng thông báo giới hạn nghiệm ở trang 13. "
      "Thay đổi cách giữ nghiệm "
      "có thể làm đổi cả lịch đối chứng, vì vậy phải đăng ký lại và chạy lô mới.")
    sub(d,"Ba lần chốt trước khi xem điểm")
    p(d,"Dấu C ghi phiên bản mã và quy tắc. Dấu H ghi đúng thứ tự 1.024 hạt. Dấu B ghi lựa chọn "
      "và phiếu bộ giải của toàn lô. Chỉ sau khi chốt B mới được chấm. Không đổi lịch sau khi "
      "thấy điểm và không thêm hạt để bù ca bất lợi.")
    p(d,("Nhật ký dừng đợt 1",LINKS["incident"]),"     •     ",
      ("Đăng ký bản 2 tại f1175fee",LINKS["study"]))
    note(d,"Nguồn trial/manifest.json, trial/plan.json và incident/PLAN.json. "
         "Chỉ số ca trong báo cáo giữ nguyên cột index, bắt đầu từ 0.")


def clocks(d):
    page(d,"Hai đồng hồ cho cùng một lời hẹn")
    p(d,"Ca kéo dài 360 phút, có 12 chuyên viên tại bốn vùng. Đến phút 125, một chuyên viên đa kỹ năng "
      "ở mỗi vùng xin nghỉ sau khi xong việc đang làm. Người xếp ca biết việc nào đã bắt đầu, "
      "chưa biết chính xác khi nào việc dở kết thúc.")
    p(d,"Giữ nguyên việc đã bắt đầu. Phần còn lại phải đúng vùng, đủ kỹ năng và không vượt quỹ phút. "
      "Tập hẹn dùng để so sánh chỉ gồm các hẹn ban đầu chưa bắt đầu lúc chốt. "
      "Một hồ sơ thuộc tập này được đếm là bất lợi nhiều nhất một lần.")
    sub(d,"Hạn hoàn tất quyết định điểm gốc S")
    p(d,"Cộng giá trị các việc hoàn tất. Nếu xong sau hạn, trừ phần nguyên của 40% giá trị việc đó. "
      "Khi khách có chuyên viên phụ trách, người khác phục vụ sẽ phát sinh 18.000 đồng. "
      "Đổi chuyên viên đã hẹn hoặc hủy "
      "tốn 6.000 đồng một lần. Mỗi hồ sơ tồn cuối ca tốn 8.000 đồng.")
    sub(d,"Giờ bắt đầu quyết định khoản trừ thêm")
    p(d,"Gọi N là số hẹn bất lợi. Điểm sau quy đổi U bằng S trừ 14.000 × N. "
      "Khoản trừ thêm có thể phản ánh một phần bất lợi đã nằm trong S. Cần kiểm khả năng tính trùng "
      "trước khi áp dụng cách quy đổi này.")
    sub(d,"Thử tính một hẹn lúc phút 150, hạn hoàn tất ở phút 205")
    p(d,"Giả sử việc có giá trị 100.000 đồng. Khi phục vụ, giữ nguyên chuyên viên và chủ quan hệ. "
      "Bảng tính phần đóng góp của riêng việc này bằng đồng mô phỏng.")
    tab(d,"Ba kết quả cho một hẹn minh họa",["Bắt đầu","Kết thúc","Điểm S","Bất lợi N","Điểm U"],
        [[str(b) if b else "Hủy",str(e) if e else "—",f(s),f(n),f(u)] for b,e,s,n,u in EXAMPLE],
        [1.14,1.13,1.42,1.32,1.49])
    p(d,"Bắt đầu ở phút 180 vừa đúng ngưỡng nên không bị trừ thêm, dù xong muộn. "
      "Bắt đầu ở phút 181 đã trễ hẹn dù xong trước hạn. Nếu hủy, trừ 6.000 đồng đổi hẹn, "
      "8.000 đồng tồn và 14.000 đồng bất lợi.")
    note(d,"Ví dụ tự tạo theo research/appointment_trial/PROTOCOL.md, mục Đối chứng, điểm và hậu quả "
         "của lỡ hẹn. Hàm example trong evidence.py kiểm lại ba hàng. Ví dụ nằm ngoài mẫu.")


def strategy(d):
    page(d,"Chọn lịch trước khi biết thời lượng")
    p(d,"Bộ chọn chỉ nhận dữ liệu thấy được lúc chốt và trình tự hồ sơ của từng chuyên viên. "
      "Không đưa hạt, thời lượng ẩn, điểm thực hiện, cận hoặc nhật ký giải vào bước chọn.")
    tab(d,"Bốn lịch để chọn trước khi chấm",["Tên dùng trong báo cáo","Khóa dữ liệu","Cách lập"],
        [["Danh nghĩa","reference","Phân vùng theo hạn hoàn tất và thời lượng danh nghĩa. Có phương án dự phòng."],
         ["Ứng viên","candidate","Cải thiện cục bộ lịch dựa trên thời lượng có thể xảy ra."],
         ["P07 gốc","p07","Phân công theo thuật toán P07 ban đầu."],
         ["Giữ lịch","baseline","Giữ việc phù hợp và lấp các khoảng trống."]],
        [1.98,1.15,3.37],align=())
    sub(d,"Hai giả thuyết về năm phút chênh lệch")
    p(d,"Mỗi việc có thể ngắn hơn 5 phút, đúng dự kiến hoặc dài hơn 5 phút, lần lượt với xác suất "
      "20%, 60% và 20%. Theo I, thời lượng biến động độc lập giữa các việc. Theo C, các việc chưa "
      "bắt đầu trong cùng vùng dùng chung một mức lệch. Cả hai cách đều loại các giờ kết thúc việc dở mâu thuẫn "
      "với trạng thái đã quan sát.")
    p(d,"Với từng lịch, tính chênh lệch kỳ vọng U so với lịch danh nghĩa dưới từng giả thuyết. "
      "Lấy số nhỏ hơn làm điểm thận trọng của lịch. So sánh bốn điểm này bằng phân số "
      "chính xác rồi chọn lịch có điểm cao nhất. "
      "Khi hòa, ưu tiên theo thứ tự từ trên xuống của bảng.")
    sub(d,"Vì sao phải trừ điểm đối chứng trước?")
    p(d,"Giả sử lịch danh nghĩa đạt kỳ vọng 100 theo I và 80 theo C. Một lịch khác cho 95 và 90. "
      "So riêng mức thấp nhất, lịch khác có vẻ hơn 10. Nhưng khi ghép theo từng giả thuyết, "
      "mức tăng lần lượt là −5 và +10. Quy tắc R giữ lịch danh nghĩa nếu chỉ có hai lựa chọn.")
    p(d,"Có thể giữ nguyên lịch nên mức tăng dự báo thận trọng luôn ít nhất bằng 0. "
      "Khi chấm, mọi ca đều đi theo luật I. Kết quả không kiểm chứng hiệu quả nếu cả vùng cùng chậm "
      "theo luật C, cũng không đảm bảo thắng từng ca.")
    note(d,"Nguồn research/appointment_trial/solver.py và PROTOCOL.md. Ví dụ 100 và 80 chỉ minh họa "
         "thứ tự so sánh, đơn vị điểm giả định. Luật C khác với dấu C dùng nhận diện mã.")


def inference(d):
    page(d,"Hai điều kiện cùng quyết định kết luận")
    p(d,"Mỗi ca tạo một cặp kết quả trên cùng đường thực hiện. Với R30 và lịch danh nghĩa, "
      "gọi X là hiệu điểm U, Y là hiệu số hẹn bất lợi. X dương là tốt. Y âm là tốt. "
      "Giữ cả ca hòa và ca R30 chọn nguyên lịch danh nghĩa.")
    tab(d,"Thống kê ghép cặp R30 trừ lịch danh nghĩa",
        ["Đại lượng","Tổng hiệu","Bình quân","Độ lệch chuẩn","Sai số chuẩn"],
        [[label,delta(r["sum"]),delta(r["mean"],digits),f(r["sd"],digits),
          f(r["sd"]/32,digits)] for label,r,digits in (("X, đồng",X,2),("Y, hẹn",Y,6))],
        [1.10,1.39,1.23,1.41,1.37])
    note(d,"Nguồn trial/observations.csv, policy R30, các cột d_utility và d_bad. "
         "Độ lệch chuẩn mẫu chia tổng bình phương sai lệch cho 1.023 trước khi lấy căn. "
         "Sai số chuẩn bằng độ lệch chuẩn mẫu chia 32, căn bậc hai của 1.024.")
    sub(d,"Điểm tăng sau quy đổi")
    p(d,f"Lấy trung bình X trừ hệ số t nhân sai số chuẩn. Cận dưới bằng {delta(GATE['lower_utility'],2)} "
      "đồng mỗi ca, lớn hơn 0. Điều kiện này yêu cầu tăng điểm thực sự theo thước đo đã định. "
      "Cận vừa bằng 0 sẽ không đạt.")
    sub(d,"Số hẹn bất lợi không tăng bình quân")
    p(d,f"Lấy trung bình Y cộng hệ số t nhân sai số chuẩn. Cận trên bằng {delta(GATE['upper_bad'],6)} "
      "hẹn mỗi ca, không lớn hơn 0. Điều kiện thứ hai chấp nhận cả trường hợp cận bằng 0.")
    p(d,"Hệ số t một phía tại mức 95%, với 1.023 bậc tự do, là 1,6463444953385555. "
      "Hai điều kiện được chốt từ trước. Khi kiểm dấu, chương trình dùng phân số và so bình phương "
      "sau khi kiểm chiều của hiệu, không dùng số đã làm tròn trong bảng.")
    sub(d,"Giới hạn của suy luận")
    p(d,"Đơn vị mẫu là ca. Các hạt được xem là gần độc lập dưới giả định lấy đều không hoàn lại "
      "từ miền rất lớn đã loại hạt cũ. Dấu tệp chỉ xác định nội dung của danh sách. "
      "Nó không chứng minh cách lấy mẫu.")
    p(d,"Nếu một điều kiện sai, muốn kết luận nhầm là có triển vọng thì ít nhất phải vượt nhầm "
      "điều kiện đó. Đây là lý do xét đồng thời cả hai. Điểm cao không thể bù cho việc trượt "
      "điều kiện giữ hẹn.")
    p(d,"Hiệu theo ca rời rạc, nhiều giá trị bằng 0 và có ca cực đoan. Hai cận t chỉ xấp xỉ. "
      "Không diễn giải thành bảo đảm cho từng khách hoặc khoảng đồng thời 95%.")
    note(d,"Nguồn research/appointment_trial/PROTOCOL.md, mục Hai điều kiện chính bắt buộc. "
         "Cả hai phương sai mẫu đều dương. Giữ đủ 1.024 ca đã đăng ký.")


def gains(d):
    page(d,"Điểm tăng đến từ hai khoản")
    p(d,f"Điểm gốc S tăng trung bình {f(S['mean'],2)} đồng một ca. Số hẹn bất lợi giảm nên lịch "
      f"mới chịu ít hơn {f(-FEE*Y['mean'],2)} đồng quy đổi một ca. Cộng hai phần trước khi "
      f"làm tròn cho mức tăng {f(X['mean'],2)} đồng.")
    tab(d,"Tách tổng điểm của hai lịch, đơn vị đồng mô phỏng",
        ["Cộng trên 1.024 ca","Danh nghĩa","R30","R30 trừ danh nghĩa"],
        [[name,f(v),f(w),delta(w-v)] for name,v,w in
         (("Điểm S",REF["totals"]["score"],CHOSEN["totals"]["score"]),
          ("Trừ cho hẹn lỡ", -FEE*REF["totals"]["bad"], -FEE*CHOSEN["totals"]["bad"]),
          ("Điểm U", REF["totals"]["utility"],CHOSEN["totals"]["utility"]))],
        [1.53,1.60,1.58,1.79])
    note(d,"Nguồn trial/summary.json, policies.R30. Hàng giữa ghi khoản trừ với dấu âm. "
         "Mỗi hẹn bất lợi bớt đi làm hiệu U tăng 14.000 đồng nếu giữ S cố định.")
    sub(d,"So điểm U của R30 với lịch danh nghĩa, đơn vị ca")
    chart(d,figures,1,height=1.98)
    note(d,"Nguồn trial/observations.csv. Các cột theo dấu của d_utility trên toàn bộ ca, gồm cả ca "
         "R30 và đối chứng đi cùng lịch.")
    sub(d,"Hòa khi chọn khác hòa khi chấm")
    count = MAIN["selected"]["reference"]
    p(d,f"Trước khi thấy thời lượng, {MAIN['multiple_best']} ca có nhiều lịch cùng đạt mức dự báo tốt nhất. "
      f"R30 chọn lịch danh nghĩa ở {count} ca. Sau khi chấm, {X['ties']} ca có điểm U bằng nhau. "
      f"Trong đó {X['ties']-count} ca chọn lịch mang tên khác mà vẫn bằng điểm.")
    plus = sum(r["d_utility"] for r in A if r["d_utility"]>0)
    p(d,f"Các ca tăng điểm đóng góp {f(plus)} đồng. Các ca giảm điểm làm mất "
      f"{f(plus-X['sum'])} đồng. Vì hơn nửa số ca hòa điểm, trung vị của hiệu U bằng 0 "
      "dù trung bình dương. Hai số đo khác nhau ngay trong cùng lô.")


def service(d):
    page(d,"Ít hẹn bị ảnh hưởng hơn ở đâu?")
    p(d,f"Trong {f(REF['cohort'])} hẹn cũ chưa bắt đầu, R30 giảm tổng số hẹn bất lợi "
      f"{f(-Y['sum'])} lượt. Mỗi ca có từ {min(r['cohort'] for r in A)} đến "
      f"{max(r['cohort'] for r in A)} hẹn thuộc phạm vi so sánh. Mọi ca đều có hẹn.")
    tab(d,"Các thành phần của số hẹn bất lợi",
        ["Hẹn thuộc tập đã chốt","Danh nghĩa","R30","Hiệu số hẹn"],
        [[name,f(REF["totals"][key]),f(CHOSEN["totals"][key]),
          delta(CHOSEN["totals"][key]-REF["totals"][key])]
         for name,key in (("Hủy hoặc chưa phục vụ","cancelled"),
                          ("Bắt đầu trễ trên 30 phút","delayed"),("Cộng","bad"))],
        [2.54,1.42,1.19,1.35])
    note(d,"Nguồn trial/summary.json, policies.R30. Hẹn hủy không được tính thêm lần nữa vào hẹn trễ. "
         "So sánh dùng cùng tập hẹn ban đầu ở hai lịch.")
    sub(d,"Chênh từ một đến bảy hẹn trong một ca")
    chart(d,figures,2,height=2.18)
    note(d,f"Nguồn trial/observations.csv, R30. Trục ngang là độ lớn chênh lệch số hẹn. "
         f"Trục đứng đếm ca. Để thấy rõ hai phía, biểu đồ tách riêng {TAIL[0]} ca không đổi.")
    up = sum(k*v for k,v in TAIL.items() if k>0)
    down = -sum(k*v for k,v in TAIL.items() if k<0)
    p(d,f"Ở {Y['wins']} ca cải thiện, tổng số hẹn bất lợi giảm {down}. Ở {Y['losses']} ca "
      f"xấu đi, số này tăng {up}. Do đó toàn lô giảm {down} − {up} = {down-up} hẹn. "
      "Số hẹn chênh ròng chưa cho biết những khách nào được lợi.")
    pooled = CHOSEN["pooled_bad_rate"]-REF["pooled_bad_rate"]
    per_shift = CHOSEN["mean_bad_rate"]-REF["mean_bad_rate"]
    p(d,f"Nếu gộp mọi hẹn, tỷ lệ bất lợi giảm {f(-pooled*100,4)} điểm phần trăm. "
      f"Nếu cho mỗi ca trọng số bằng nhau, bình quân tỷ lệ giảm {f(-per_shift*100,4)} điểm phần trăm. "
      "Hai tỷ lệ này giúp mô tả. Điều kiện chính vẫn xét số hẹn chênh lệch mỗi ca.")


def tradeoff(d):
    page(d,"54 ca tăng điểm nhưng lỡ thêm hẹn")
    p(d,"Đọc theo hàng để biết điều gì xảy ra với lời hẹn khi điểm U tăng. Đọc theo cột để biết "
      "khi lỡ thêm hẹn, điểm có đủ bù cho khoản trừ 14.000 đồng mỗi hẹn hay không.")
    rows = []
    for label,side in (("U tăng",1),("U bằng nhau",0),("U giảm",-1)):
        vals = [MATRIX[side,c] for c in (-1,0,1)]
        rows.append([label,*map(f,vals),f(sum(vals))])
    rows.append(["Tổng ca",f(Y["wins"]),f(Y["ties"]),f(Y["losses"]),f(N)])
    tab(d,"Bảng chéo dấu hai hiệu của R30, đơn vị ca",
        ["Hiệu điểm U","Ít hẹn lỡ hơn","Bằng nhau","Lỡ nhiều hơn","Tổng ca"],
        rows,[1.41,1.44,1.19,1.49,.97])
    note(d,"Nguồn trial/observations.csv, lọc R30, đếm theo dấu d_utility và d_bad. "
         "So với lịch danh nghĩa. Hẹn lỡ gồm cả hẹn hủy và hẹn trễ trên 30 phút.")
    p(d,f"Nhóm {MATRIX[1,1]} ca bằng {rate(MATRIX[1,1]/N,2)} toàn lô hoặc "
      f"{rate(MATRIX[1,1]/X['wins'],2)} trong số ca tăng U. Nếu chỉ xét điểm gốc S, "
      f"có {MAIN['score_up_but_more_bad']} ca tăng điểm mà lỡ thêm hẹn. "
      "Khoản trừ làm thu nhỏ nhóm này nhưng không loại hết đánh đổi.")
    sub(d,"Hai ca cùng lỡ thêm bốn hẹn")
    picks = [A[824],A[21]]
    require(all(r["d_bad"]==4 and r["cancelled"]==r["ref_cancelled"]
                and r["selected"]=="candidate" for r in picks),"cặp minh họa")
    tab(d,"Hai trường hợp cùng tăng bốn hẹn trễ",
        ["Chỉ số ca","Trễ cũ","Trễ mới","Hiệu S (đồng)","Hiệu U (đồng)"],
        [[r["index"],f(r["ref_delayed"]),f(r["delayed"]),delta(r["d_score"]),delta(r["d_utility"])]
         for r in picks],[1.04,.87,.91,1.79,1.89])
    p(d,"Cả hai ca đều chọn lịch ứng viên, số hẹn hủy giữ nguyên so với đối chứng. "
      "Bốn hẹn trễ tăng thêm làm giảm lợi thế 4 × 14.000 = 56.000 đồng. "
      "Ở ca 824, phần tăng S vẫn đủ bù. Ở ca 21, dấu của chênh lệch đảo chiều.")
    p(d,f"Giữ nguyên hai lịch và thời lượng đã xảy ra ở ca 824. Mức quy đổi hòa điểm là "
      f"{f(picks[0]['d_score'])} ÷ 4 = {f(picks[0]['d_score']/4,2)} đồng mỗi hẹn. "
      "Phép chia này chỉ giải thích cặp lịch đã lưu. Nếu thay trọng số từ đầu, quy tắc R có thể chọn lịch khác.")
    note(d,"Hai ca được chọn sau quan sát để minh họa. Chỉ số ca chính là index của sổ, "
         "không cộng 1 và không bỏ hai ca này khỏi kết quả chính.")


def extremes(d):
    page(d,"Mức giảm điểm và nguy cơ lỡ hẹn")
    lower = min(A,key=lambda r:r["d_utility"])
    upper = max(A,key=lambda r:r["d_utility"])
    harm = max(A,key=lambda r:r["d_bad"])
    require((lower["index"],upper["index"],harm["index"])==(600,923,106),"ca biên")
    p(d,"Ca làm mất nhiều điểm nhất khác ca lỡ thêm nhiều hẹn nhất. "
      "Nếu chỉ rà các ca giảm điểm sâu, người quản lý có thể bỏ qua sự cố phục vụ.")
    tab(d,"Ba cực trị theo ca của R30",
        ["Chỉ số ca","Hẹn cũ","Hiệu S (đồng)","Hiệu N","Hiệu U (đồng)"],
        [[r["index"],f(r["cohort"]),delta(r["d_score"]),delta(r["d_bad"]),delta(r["d_utility"])]
         for r in (lower, upper, harm)],[1.06,.96,1.73,.91,1.84])
    note(d,"Nguồn trial/observations.csv, R30. Hẹn cũ là số hẹn còn chờ tại phút 125. "
         "Lấy lần đầu trong thứ tự kế hoạch khi nhiều ca cùng đạt một cực trị.")
    sub(d,"Ca 600 có hiệu U thấp nhất")
    p(d,f"R30 chọn lịch ứng viên. Số hẹn hủy tăng từ {lower['ref_cancelled']} lên {lower['cancelled']}, "
      f"số hẹn trễ tăng từ {lower['ref_delayed']} lên {lower['delayed']}. Điểm gốc giảm "
      f"{f(-lower['d_score'])} đồng. Ba hẹn bất lợi tăng thêm làm mất 42.000 đồng nữa. "
      f"Điểm U giảm {f(-lower['d_utility'])} đồng.")
    p(d,f"Ở chiều ngược lại, ca 923 vừa tăng S thêm {f(upper['d_score'])} đồng vừa giảm ba hẹn "
      f"bất lợi. Điểm U tăng {f(upper['d_utility'])} đồng. Chọn riêng ca này để giới thiệu sẽ "
      "phóng đại mức tăng bình quân của cả lô.")
    sub(d,"Ca 106 lỡ thêm nhiều hẹn nhất")
    p(d,f"Số hẹn hủy vẫn bằng {harm['cancelled']}, nhưng số hẹn trễ tăng từ {harm['ref_delayed']} "
      f"lên {harm['delayed']}. Điểm S tăng {f(harm['d_score'])} đồng, chưa đủ bù 70.000 đồng "
      f"trừ thêm. Có {TAIL[harm['d_bad']]} ca cùng lỡ thêm năm hẹn trong lô.")
    sub(d,"Khi số hẹn bất lợi không đổi")
    r = A[45]
    mixed = sum(x["d_bad"]==0 and x["cancelled"]!=x["ref_cancelled"] for x in A)
    p(d,f"Trong {Y['ties']} ca có cùng số hẹn bất lợi, {mixed} ca có thay đổi giữa hủy và trễ. "
      f"Ví dụ, ở ca 45, R30 chọn P07 gốc và tăng U thêm {f(r['d_utility'])} đồng. "
      f"Số hẹn trễ giảm từ {r['ref_delayed']} xuống {r['delayed']}, nhưng số hẹn hủy tăng từ "
      f"{r['ref_cancelled']} lên {r['cancelled']}.")
    p(d,"Nếu hủy hẹn được coi là hậu quả nặng hơn chờ thêm, cần quy định ràng buộc riêng cho hủy "
      "trước một lần thử mới. Không dùng giả thiết đó để sửa điểm hay đổi kết luận của lô này.")
    note(d,"Phân tích sau quan sát. Giảm và tăng là chênh giữa hai lịch cùng ca. "
         "Sổ tổng hợp không xác định hai nhóm khách bị ảnh hưởng có trùng nhau hay không.")


def policies(d):
    page(d,"Bốn phép so trên cùng 1.024 ca")
    p(d,"Mỗi dòng so với lịch danh nghĩa theo cùng ngưỡng trễ và trọng số của dòng đó. "
      "Ba dòng sau R30 chỉ mô tả độ nhạy hoặc đối chiếu thuật toán. R0 thay khoản trừ "
      "nhưng vẫn đếm trễ trên 30 phút. R60 thay cả cách chọn và định nghĩa trễ.")
    tab(d,"Hiệu trung bình mỗi ca ở bốn cấu hình",
        ["Cặp","Phút","Đồng/hẹn","Hiệu S (đồng)","Hiệu N","Hiệu U (đồng)"],
        [[LABEL[k],str(row["delay"]),f(row["fee"]),delta(row["d_score"]["mean"],2),
          delta(row["d_bad"]["mean"],4),delta(row["d_utility"]["mean"],2)]
         for k,row in ((key,ALL[key]) for key in KEYS)],
        [.95,.56,.96,1.43,1.08,1.52],size=11)
    note(d,"Nguồn trial/summary.json, policies. Mỗi hiệu lấy chính sách đang xét trừ đối chứng. "
         "Hiệu N đo bằng hẹn trên ca. Dòng ứng viên áp dụng thẳng lịch candidate ở mọi ca.")
    sub(d,"Lịch nào được chọn trước khi chấm?")
    tab(d,"Số lần chọn từng lịch và số lần nhiều lịch hòa dự báo",
        ["Cặp","Danh nghĩa","Ứng viên","P07 gốc","Giữ lịch","Hòa dự báo"],
        [[LABEL[k],*[f(ALL[k]["selected"][m]) for m in METHODS],
          f(ALL[k]["multiple_best"]) if k!="candidate" else "—"] for k in KEYS],
        [1.06,1.25,1.06,.98,.96,1.19])
    p(d,"Ba quy tắc R dùng cùng bốn lịch, nhưng mỗi cấu hình có thể dẫn tới lựa chọn khác nhau. "
      "Mỗi ca chỉ chốt một lịch cho mỗi cấu hình. Ca hòa dự báo đã được tính một lần ở cột "
      "lịch được chọn. Dòng ứng viên không cần phá hòa.")
    sub(d,"Điểm gốc cao nhất đi kèm nhiều hẹn lỡ hơn")
    candidate = ALL["candidate"]
    p(d,f"Nếu áp dụng thẳng lịch ứng viên, tổng điểm S tăng {f(candidate['d_score']['sum'])} đồng. "
      f"Nhưng cả lô có thêm {f(candidate['d_bad']['sum'])} hẹn bất lợi. "
      f"Sau quy đổi, U trung bình vẫn tăng {f(candidate['d_utility']['mean'],2)} đồng, "
      f"dù U giảm ở {candidate['d_utility']['losses']} ca.")
    p(d,"Không thể xếp hạng cả bốn dòng chỉ bằng điểm U. R0 không trừ thêm tiền và R60 cho phép "
      "chờ lâu hơn trước khi tính trễ. So sánh công bằng giữa các cách chọn cần cùng một thước đo.")
    note(d,"Nguồn trial/summary.json, selected và multiple_best. Bảng chọn dùng số lần, không phải "
         "tỷ lệ. Có 4.096 dòng kết quả, tương ứng đúng 1.024 ca.")


def rates(d):
    page(d,"Đọc số hẹn theo đúng mẫu số")
    p(d,"Lịch danh nghĩa không đổi giữa các phép so. Riêng ở ngưỡng 60 phút, một số khách "
      "đã được phục vụ trễ trên 30 phút nhưng không trễ trên 60 phút. Vì thế mốc đối chứng "
      "của R60 có số hẹn bất lợi khác ba dòng còn lại.")
    def data_row(name, ledger):
        total = ledger["totals"]
        return [name, *[f(total[k]) for k in ("cancelled","delayed","bad")],
                rate(ledger["pooled_bad_rate"]),rate(ledger["mean_bad_rate"])]
    ref60 = ALL["R60"]["reference"]
    tab(d,"Số hẹn và tỷ lệ bất lợi theo hai cách tính",
        ["Lịch, phút","Hủy","Trễ","Cộng","Tỷ lệ gộp","TB theo ca"],
        [data_row("Danh nghĩa, 30",REF), data_row("R30, 30",CHOSEN),
         data_row("Ứng viên, 30",ALL["candidate"]["chosen"]),
         data_row("R0, 30",ALL["R0"]["chosen"]),
         data_row("Danh nghĩa, 60",ref60),data_row("R60, 60",ALL["R60"]["chosen"])],
        [1.58,.94,.90,.93,1.05,1.10])
    note(d,"Nguồn trial/summary.json, chosen và reference. TB theo ca là trung bình các tỷ lệ riêng từng ca. "
         "Mỗi dòng gồm cùng 66.070 hẹn. Không cộng số hẹn giữa các dòng.")
    sub(d,"Ví dụ với R30")
    p(d,f"Chia {f(CHOSEN['totals']['bad'])} hẹn bất lợi cho {f(CHOSEN['cohort'])} hẹn trong cả lô "
      f"cho tỷ lệ gộp {rate(CHOSEN['pooled_bad_rate'])}. Tính tỷ lệ từng ca rồi lấy trung bình "
      f"cho {rate(CHOSEN['mean_bad_rate'])}. Cách gộp cho ca nhiều hẹn trọng số lớn hơn.")
    sub(d,"Bao nhiêu ca tăng điểm mà lỡ thêm hẹn?")
    tab(d,"Số ca tăng điểm đồng thời tăng số hẹn bất lợi",
        ["Cặp","Tăng S và tăng N","Tăng U và tăng N"],
        [[LABEL[k],f(ALL[k]["score_up_but_more_bad"]),f(ALL[k]["gain_but_more_bad"])]
         for k in KEYS],[1.64,2.43,2.43])
    p(d,"Khi trọng số bằng 0, R0 có cùng hai số đếm vì U bằng S. Với R60, chỉ nhìn số ca "
      "đánh đổi thấp hơn có thể gây hiểu nhầm vì cả định nghĩa đếm trễ cũng thay đổi.")
    note(d,"Nguồn trial/observations.csv. Điều kiện ở mỗi ô yêu cầu cả hai hiệu đều dương cùng ca. "
         "Ca hòa ở một trong hai chỉ tiêu không được tính vào ô ấy.")


def spread(d):
    page(d,"Độ phân tán và cực trị của bốn cặp")
    p(d,"S và U tính bằng đồng mô phỏng mỗi ca, N bằng số hẹn mỗi ca. Tất cả là hiệu so với "
      "lịch danh nghĩa. Với S và U, tăng là thắng. Với N, giảm là thắng.")
    metrics = [("S","d_score",2),("U","d_utility",2),("N","d_bad",4)]
    pairs = [(LABEL[k]+" / "+symbol, ALL[k][key], digits)
             for k in KEYS for symbol,key,digits in metrics]
    tab(d,"Độ lệch chuẩn mẫu, thắng hòa thua và biên quan sát",
        ["Cặp / hiệu","Độ lệch chuẩn","Thắng","Hòa","Thua","Nhỏ nhất","Lớn nhất"],
        [[name,f(v["sd"],places),f(v["wins"]),f(v["ties"]),f(v["losses"]),
          delta(v["min"]),delta(v["max"])] for name,v,places in pairs],
        [1.16,1.30,.68,.55,.60,1.10,1.11],size=10.5,pad=51)
    note(d,"Nguồn trial/summary.json và trial/observations.csv. Độ lệch chuẩn dùng mẫu số 1.023. "
         "Mỗi dòng có tổng số ca thắng, hòa và thua bằng 1.024.")
    sub(d,"Hạt đầu tiên đạt mỗi cực trị")
    tab(d,"Hạt thí nghiệm ứng với cực trị đầu tiên theo thứ tự kế hoạch",
        ["Cặp","Cực trị","Hiệu S","Hiệu U","Hiệu N"],
        [[LABEL[k],side,*[str(ALL[k][field][suffix+"_seed"]) for _,field,_ in metrics]]
         for k in KEYS for side,suffix in (("Nhỏ nhất","min"),("Lớn nhất","max"))],
        [1.12,1.12,1.42,1.42,1.42],size=11,pad=50)
    note(d,"Nguồn trial/plan.json và trial/observations.csv. Các số ở ba cột cuối là mã hạt giả lập "
         "để tra cứu ca, không phải điểm. Cực trị được chọn sau quan sát, không dùng cho phép kiểm chính.")


def resources(d):
    page(d,"Một ca chạm giới hạn của bộ giải")
    item = REVIEW["status4"][0]
    case = A[item["index"]]
    require(case["selected"]=="reference" and case["d_utility"]==case["d_bad"]==0,"ca giới hạn")
    p(d,f"Trong {f(REVIEW['audited']['regions'])} lần xét vùng, vùng {item['region']} của ca "
      f"{item['index']} có một lần giải nguyên chạm giới hạn. Bộ kiểm nhận {item['chosen']} cột "
      f"trong {item['columns']} cột. Phương án vùng ấy được dùng trong lịch danh nghĩa. "
      "R30 cũng chọn lịch danh nghĩa nên hai hiệu chính của ca đều bằng 0.")
    sub(d,"Giữ nghiệm theo điều kiện đã đăng ký")
    p(d,"Chỉ chấp nhận mã 4 của SciPy 1.15.3 cho bài toán nguyên theo vùng khi khớp toàn bộ "
      "thông báo mã 16 của HiGHS về giới hạn nghiệm, có đúng 160 nút và có nghiệm qua mọi kiểm tra. "
      "Mỗi biến cách 0 hoặc 1 nhiều nhất 10⁻⁶. Sau khi làm tròn, kiểm mọi ràng buộc bằng số nguyên.")
    p(d,"Phiếu chẩn đoán phát triển 220950 cũng có mã 4 và 160 nút, nhưng ở vùng 1, với 14 cột "
      "được chọn trên 42 cột. Không dùng phiếu này thay cho ca 528 của đợt 2.")
    p(d,"Trạng thái ghi nhận là chạm giới hạn. Cờ timeout lặp trên cả "
      "bốn dòng của ca vì có thể chạm giới hạn số nút, chưa đủ căn cứ để kết luận hết giờ.")
    p(d,"Cận danh nghĩa chỉ áp dụng cho phần việc đang chờ. Chưa có chứng minh tối ưu cho "
      "điểm U toàn ca hoặc kỳ vọng của U.")
    note(d,"Nguồn trial/independent.json, status4 và resources.limits, cùng diagnostic.json. "
         "Thời hạn riêng của P07 gốc là hai giây, của phần tuyến tính và nguyên danh nghĩa cũng "
         "là hai giây. P07 gốc và phần tuyến tính không chạm giới hạn lần nào.")
    sub(d,"Chi phí đo trên một luồng")
    res = SUMMARY["resources"]
    timing = res["stages_ns"]
    tab(d,"Thời gian sáu công đoạn của toàn lô",
        ["Pha lập lịch","Giây","Pha chấm","Giây"],
        [[a,f(timing[x+"_ns"]/1e9,3),b,f(timing[y+"_ns"]/1e9,3)]
         for a,x,b,y in (("Chuẩn bị đề","prepare","Tái tạo đề","rebuild"),
                         ("Xếp bốn lịch","solve","Chấm thực hiện","score"),
                         ("Chọn lịch","choose","Kiểm sổ","audit"))],
        [2.14,1.07,2.22,1.07],align=(1,3))
    p(d,f"Tổng sáu công đoạn là {f(res['elapsed_ns']/1e9,3)} giây. Tổng thời gian CPU ghi nhận "
      f"{f(res['cpu_ns']/1e9,3)} giây. Ca có tổng thời gian lớn nhất mất "
      f"{f(res['max_shift_ns']/1e6,3)} mili giây. Đỉnh bộ nhớ tiến trình "
      f"{f(res['process_peak_bytes']/2**20,3)} MiB gồm cả thư viện đã nạp.")
    p(d,f"Lần kiểm độc lập sau khi đóng gói mất {f(REVIEW['review']['elapsed_s'],4)} giây, "
      f"đỉnh bộ nhớ {f(REVIEW['review']['peak_bytes']/2**20,3)} MiB. "
      "Phép đo riêng này nằm ngoài sáu công đoạn. Chưa đo độ trễ vận hành đầu cuối.")
    note(d,f"Nguồn trial/manifest.json, trial/summary.json và trial/independent.json. "
         f"Windows, Python {REG['environment']['python']}, NumPy {REG['environment']['versions']['numpy']}. "
         "Tổng tính trước khi làm tròn. Không cộng thời gian CPU vào thời gian thực.")


def review(d):
    page(d,"Đối chiếu trước khi sử dụng")
    p(d,"Có thể kiểm từ các tệp trích ngay trong kho. Muốn xác minh từng hồ sơ và lịch, "
      "cần thêm gói trial.zip đúng dấu. Hai phép kiểm trả lời các câu hỏi khác nhau.")
    sub(d,"Kiểm các con số đã trình bày")
    p(d,"Từ gốc kho, chạy lệnh dưới đây với Python 3.10 trở lên. Chương trình ghép ca theo thứ tự "
      "trong kế hoạch, kiểm dấu, tính lại điểm quy đổi, phép so, tỷ lệ và hai cận từ CSV.")
    q = p(d,"python -B -S -X utf8 -m reports.appointment.word.evidence")
    font(q.runs[0],11,color="17466A")
    tab(d,"Các dấu để nhận diện lô",
        ["Phần cần đối chiếu","Đầu dấu SHA-256","Căn cứ"],
        [[name,sha[:16],reason] for name,sha,reason in
         (("C · mã và giao thức",C,"Danh mục nguồn đã đăng ký"),
          ("H · kế hoạch",H,"Dãy hạt theo đúng thứ tự"),
          ("B · lựa chọn",B,"Toàn bộ quyết định trước chấm"))],
        [1.84,1.73,2.93],align=())
    note(d,"Bảng chỉ hiện 16 ký tự đầu để nhận diện. Dùng đủ 64 ký tự từ nhật ký công bố khi kiểm. "
         "Hướng dẫn cạnh báo cáo ghi lệnh, mã đầy đủ và dấu của gói ZIP.")
    sub(d,"Kiểm sâu trên gói hồ sơ")
    v = REVIEW["audited"]
    p(d,f"Biên bản kiểm riêng ghi {f(v['jobs'])} hồ sơ, {f(v['method_items'])} dòng chấm theo lịch "
      f"và {f(v['selections'])} lựa chọn theo ba cấu hình R. Bộ kiểm tính lại thời lượng, "
      "lịch vùng, điểm và tập hòa. Có dùng lại bộ sinh nền, nên vẫn có rủi ro lỗi chung.")
    p(d,"Kiểm khớp sổ và đạt cả hai điều kiện là hai kết luận riêng. Dấu khớp không chứng minh "
      "thời điểm công bố, nguồn ngẫu nhiên hay lịch sử chạy. Kết quả chỉ áp dụng cho điều kiện "
      "nghỉ giữa ca và cách sinh thời lượng đã thử.")
    sub(d,"Khi nào phải dừng?")
    p(d,"Không phát hành lịch nếu sai vùng, thiếu kỹ năng, vượt giờ, sửa việc đã bắt đầu hoặc "
      "không đối chiếu được quyết định. Trước bước thử có giám sát, xác định hẹn cần bảo vệ "
      "và giới hạn hủy được phép, rồi đánh giá trên dữ liệu mới.")
    p(d,("Đối chiếu nhật ký #32",LINKS["study"]),"     •     ",
      ("Xem kết quả và dấu tệp",LINKS["result"]))
    note(d,"Nguồn trial/independent.json và quality/appointment_review/README.md. "
         "Bản đồ nguồn, từng bảng và dữ liệu biểu đồ nằm trong manifest.json cạnh báo cáo.")


PAGES = (opening,scope,clocks,strategy,inference,gains,service,tradeoff,extremes,
         policies,rates,spread,resources,review)
