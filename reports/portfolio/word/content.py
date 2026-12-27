"""Decision memo. Content is separate from DOCX styling and rendering."""
from .evidence import DATA

TITLE = "Đề xuất thử nghiệm công cụ hỗ trợ quyết định"
REPO = "https://github.com/GauDenAQ/retail-decision-lab/blob/main/"
SITE = "https://gaudenaq.github.io/retail-decision-lab/"


def link(text, key):
    return (text, REPO+DATA[key])


def demo(text, path):
    return (text, SITE+path)


def n(x, digits=0, signed=False):
    prefix = "+" if x>0 and signed else ""
    return prefix+f"{x:,.{digits}f}".translate(str.maketrans(",.-", ".,−"))


def charts(facts):
    totals = facts["portfolio"]["tally"]
    atm = facts["refill"]
    return {
        1: ("Số bài theo dấu chênh lệch trung bình, cùng 16 bài",
            "Sổ nghiệm thu, reports/evaluation.json và reports/extended/P13.json đến P16.json",
            ["Quy tắc gốc", "Cố định theo bài", "Tốt nhất từng lượt"],
            ["Cao hơn", "Bằng nhau", "Thấp hơn"], [list(v) for v in zip(*totals)], 0, 18, 3, "0"),
        2: ("Số kỳ toàn mạng đạt mức phục vụ 98% trong 32 kỳ phát triển",
            "quality/contingent_review/findings.json, panel_totals, prior_passed và passed",
            ["Cầu gốc", "Giảm rồi tăng", "Giảm kéo dài"],
            ["Chưa thêm hai quy tắc", "Áp dụng cả hai quy tắc"], [atm["prior"],atm["passes"]], 0, 36, 6, "0"),
    }


def pages(f):
    shifts, scale = f["shifts"],f["scale"]
    p, atm, capital = f["portfolio"],f["refill"],f["reserve"]
    result = []

    def start(title):
        nonlocal blocks
        blocks = []
        result.append((title,blocks))

    def paragraph(*pieces):
        blocks.append(("p",pieces))

    def heading(text):
        blocks.append(("h",text))

    def caption(*pieces):
        blocks.append(("cap",pieces))

    def table(label, headers, rows, widths, numeric=(), pad=82, size=11.5):
        blocks.append(("table",(label,headers,rows,widths,numeric,pad,size)))

    def figure(index,height):
        blocks.append(("chart",(index,height)))

    blocks = []
    start(TITLE)
    paragraph("Đề nghị trưởng nhóm phê duyệt một buổi diễn tập P07 khi có chuyên viên nghỉ đột xuất. "
              "Người phụ trách ca sẽ so hai lịch trên cùng hồ sơ giả lập và ghi lý do giữ hay đổi lịch. "
              "Nhóm chưa có căn cứ để thay lịch làm việc thật, "
              "liên hệ khách hàng hay thay đổi hạn mức vốn.")
    heading("Vì sao ưu tiên đổi lịch")
    paragraph("Trong ",link("1.024 ca kiểm tra mới","shift_guide"),", quy tắc R30 giúp giảm tổng cộng "
              "221 hẹn bị hủy hoặc trễ quá 30 phút so với lịch theo hạn. Tuy vậy, 54 ca tăng cả điểm lẫn số hẹn lỡ. "
              "Buổi thử cần kiểm tra xem trưởng ca có thể nhận ra và xử lý những tình huống này hay không.")
    heading("Phạm vi đề nghị phê duyệt")
    table("Phạm vi ba bài trình diễn",["Bài thực hành","Việc trưởng nhóm cần xem","Quyết định đề xuất"],[
        ["P07\nĐổi lịch tại quầy","So lịch theo hạn với lịch R30, xem riêng số hẹn bị ảnh hưởng.",
         "Thử có giám sát trên ca giả lập."],
        ["P01\nLịch liên hệ","Đối chiếu phần giá trị dự báo tăng thêm với phần thu hẹp khoảng cận.",
         "Chỉ kiểm kỹ thuật và quỹ theo khối."],
        ["P13\nTiếp quỹ ATM","Xem riêng máy 65 dù tỷ lệ phục vụ của toàn mạng đã đạt ngưỡng.",
         "Dừng ở diễn tập. Chưa cam kết dịch vụ."],
    ],[1.51,3.03,1.96],pad=102)
    heading("Chưa thay cách dự phòng vốn")
    paragraph("Với P04, chưa thay cách dự phòng vốn bằng phương án theo vùng. ",
              link("Phép thử dự phòng","reserve")," cho điểm bình quân cao hơn nhưng mức thiếu vốn "
              "trong các tình huống nặng nhất cũng tăng. Cần so lại khi hai phương án chịu cùng giới hạn thiệt hại.")
    paragraph("Trong 16 bài đạt yêu cầu kỹ thuật, 11 bài có điểm trung bình cao hơn đối chứng mạnh nhất "
              "tính trên toàn mẫu của từng bài. Mỗi bài có đơn vị riêng. Không thể cộng các mức tăng thành "
              "một ước tính doanh thu. Chưa có thí điểm với khách hàng.")
    caption("Đọc nhanh trang 2 để chọn đối chứng, trang 3–7 để xem bằng chứng và trang 8 để diễn thử.")

    start("Chọn đối chứng trước khi kết luận")
    paragraph("Cả 16 bài đều đủ hồ sơ nghiệm thu kỹ thuật. Trong ",link("100 lượt so sánh ghép cặp","portfolio"),
              ", mỗi phương án và đối chứng cùng giải một đề. Bốn bài đầu có 10 lượt mỗi bài, "
              "12 bài còn lại có 5 lượt mỗi bài. Mỗi bài chỉ đóng góp một lần vào từng nhóm cột dưới đây.")
    heading("Bao nhiêu bài có điểm trung bình cao hơn?")
    figure(1,2.34)
    caption("Nguồn tính lại từ ",link("12 bài gốc","core")," và bốn bài mở rộng. Chênh lệch có trị tuyệt đối "
            "không quá 10⁻⁸ được coi là hòa. Không cộng điểm giữa các đơn vị khác nhau.")
    paragraph("So với quy tắc gốc, 15 bài cao hơn. Nếu chọn đối chứng có trung bình cao nhất ở mỗi bài "
              "rồi giữ cố định, còn 11 bài cao hơn, 2 hòa và 3 thấp hơn là P08, P09, P13. "
              "Khi chọn đối chứng tốt nhất sau từng lượt, chỉ còn 10 bài cao hơn. Cách cuối dùng kết quả "
              "đã biết nên chỉ giúp kiểm tra độ nhạy của kết luận.")
    heading("P13 đổi từ thắng cả 5 lượt sang thua cả 5 lượt")
    costs = p["costs"]
    table("P13, hạt 9001, chi phí nghìn đồng mỗi kỳ",["Lịch nạp","Chi phí một kỳ","Đề xuất tiết kiệm được"],[
        ["Định kỳ",n(costs[0]),n(costs[0]-costs[1],signed=True)],
        ["Đề xuất",n(costs[1]),"Mốc so sánh"],
        ["Có dự phòng",n(costs[2]),n(costs[2]-costs[1])],
    ],[2.02,1.85,2.63],(1,2),pad=66)
    caption("Đơn vị nghìn đồng trong 14 ngày. ",link("Hạt 9001, sổ P13","P13"),". Số âm nghĩa là tốn thêm.")
    paragraph("Điểm là số đối của chi phí. Trung bình năm lượt, đề xuất tiết kiệm 4.383,4 nghìn đồng "
              "so với lịch định kỳ nhưng tốn thêm 1.822,8 nghìn đồng so với lịch có dự phòng.")

    start("P07. Đổi lịch giữa ca khi thiếu người")
    paragraph("Ở phút 125, bốn chuyên viên báo nghỉ, mỗi vùng một người. Họ hoàn tất việc đang làm rồi rời ca. "
              "Mỗi ca có 144 hồ sơ và 12 chuyên viên. Trưởng ca giữ nguyên việc đã làm và đang làm, "
              "rồi phân công lại phần còn lại trước khi biết thời lượng thực hiện.")
    heading("Giữ quyền chọn lịch theo hạn")
    paragraph("Quy tắc ",link("R30","rule")," so bốn lịch theo hai giả định. Công việc có thể chậm độc lập "
              "hoặc cùng chậm trong một vùng. Với mỗi lịch, lấy mức tăng điểm kỳ vọng thấp hơn trong hai "
              "giả định so với lịch theo hạn. Chọn lịch có mức này cao nhất. Khi hòa, ưu tiên lịch theo hạn.")
    paragraph("Một hẹn chưa bắt đầu tại thời điểm chốt được tính là lỡ nếu bị hủy hoặc bắt đầu trễ "
              "hơn 30 phút so với giờ hẹn gốc. R30 trừ thêm 14.000 đồng mô phỏng cho mỗi hẹn lỡ. "
              "Đây là trọng số giả định. Điểm ban đầu đã trừ 6.000 đồng khi đổi người hoặc hủy hẹn, "
              "nên hai khoản có thể phản ánh trùng một phần bất lợi.")
    heading("Cả hai điều kiện về trung bình đều đạt")
    table("Chênh lệch R30 trừ lịch theo hạn",["Chỉ tiêu mỗi ca","Hiệu trung bình","Cận một phía 95%","Yêu cầu"],[
        ["Điểm quy đổi (đồng)",n(shifts["utility"],2,True),n(shifts["low"],2,True),"Cận dưới > 0"],
        ["Số hẹn lỡ",n(shifts["bad"],5),n(shifts["high"],6),"Cận trên ≤ 0"],
    ],[1.82,1.45,1.77,1.46],(1,2),pad=92)
    caption("Nguồn ",link("tổng hợp 1.024 ca","shifts"),". Hiệu lấy trên cùng ca, kể cả khi giữ nguyên lịch. "
            "Mỗi cận dùng xấp xỉ t riêng. Hai cận không có bảo đảm bao phủ đồng thời 95%.")
    paragraph("R30 giữ lịch theo hạn ở 521 ca. Các lần chấm đều giả định thời lượng độc lập. "
              "Cần thử riêng tình huống chậm đồng loạt trước khi suy rộng.")
    heading("Đợt nào được tính?")
    paragraph(link("Đợt đăng ký số 31","incident")," dừng sau 330 lịch vì lỗi bộ giải, chưa chấm ca nào. "
              "Chưa xác định được nguyên nhân cụ thể. Nhóm loại toàn bộ 1.024 hạt của đợt đó. "
              "Ở đợt mới, nhóm chốt tất cả lịch trước khi chấm. ",
              link("Kiểm tra độc lập trong dự án","shift_review")," giữ lại ca 528 có một vùng chạm giới hạn "
              "vì nghiệm qua kiểm ràng buộc. Chạm giới hạn chưa chứng minh tối ưu.")

    start("P07. Điểm tăng vẫn có thể kèm thêm hẹn lỡ")
    t = shifts["total"]
    paragraph(f"Tính trên 1.024 ca, có {n(shifts['cohort'])} hẹn chưa bắt đầu khi đổi lịch. Số hẹn lỡ giảm từ "
              f"{n(t['ref_bad'])} xuống {n(t['bad'])}. Chênh lệch gồm 68 hẹn hủy và 153 hẹn trễ ít hơn. "
              "Nếu chỉ nhìn tổng, trưởng ca sẽ bỏ qua 155 ca có nhiều hẹn lỡ hơn lịch theo hạn.")
    heading("Hai kết quả trên cùng một ca")
    cross = shifts["table"]
    table("Phân loại ca theo điểm và số hẹn lỡ",["Điểm quy đổi","Ít hẹn lỡ hơn","Bằng nhau","Nhiều hơn","Tổng ca"],
          [[label,*row,sum(row)] for label,row in zip(("Tăng","Không đổi","Giảm"),cross)]
          + [["Tổng ca",*[sum(col) for col in zip(*cross)],"1.024"]],
          [1.60,1.46,1.23,1.26,.95],(1,2,3,4),pad=78)
    caption("Nguồn ",link("bảng kết quả từng ca","appointments"),", lọc policy = R30. Đọc cột theo số hẹn lỡ "
            "và hàng theo điểm. Mỗi ca chỉ nằm ở một ô trong chín ô kết quả.")
    paragraph("Trong 313 ca tăng điểm, có 218 ca giảm số hẹn lỡ, 41 ca giữ nguyên và 54 ca tăng số hẹn lỡ. "
              "Nhóm 54 ca này cần được xem lại trước khi cân nhắc tự động hóa.")
    heading("Ca 824 có thêm bốn hẹn trễ")
    ex = shifts["example"]
    table("Ca 824, lịch theo hạn và R30",["Khoản mục","Theo hạn","R30","Chênh lệch"],
          [[label,n(ex["ref_"+key]),n(ex[key]),n(ex[key]-ex["ref_"+key],signed=True)]
           for label,key in (("Hẹn hủy","cancelled"),("Hẹn trễ quá 30 phút","delayed"),
                             ("Điểm trước quy đổi (đồng)","score"),("Điểm sau quy đổi (đồng)","utility"))],
          [2.48,1.42,1.28,1.32],(1,2,3),pad=76)
    paragraph("Bốn lần trễ tăng thêm làm mất 4 × 14.000 = 56.000 đồng. Điểm của R30 vẫn cao hơn "
              "46.153 đồng. Trưởng ca cần đánh giá riêng hậu quả của bốn lần trễ này.")
    paragraph("Khi diễn thử, yêu cầu trưởng ca ghi lý do đổi lịch trước khi xem kết quả. "
              "Chỉ dùng phần chấm sau ca để đánh giá quyết định đã ghi.")

    start("P01. Giá trị lịch tăng bao nhiêu?")
    paragraph("Trong một ca 10 triệu hồ sơ với 50 sản phẩm, lịch hai lượt tăng ",
              f"{n(scale['gain'])} đồng giá trị dự báo, tương đương {n(scale['pct'],7)}%. "
              f"Con số {n(scale['gap_pct'],4)}% đo mức thu hẹp khoảng cận. "
              "Nghiên cứu chưa đo phản ứng của người nhận liên hệ hay doanh thu.")
    heading("So sánh hai lịch theo cùng trần lũy kế")
    paragraph("Lượt đầu giữ lịch gốc và ghi lại các cách phân bổ quỹ. Lượt thứ hai phân bổ lại quỹ "
              "rồi giải từng khối. Mỗi lịch chọn khách, sản phẩm, ngày và kênh liên hệ.")
    table("Cận P01 ở 10 triệu hồ sơ",["Đại lượng (đồng)","Lịch gốc","Lịch hai lượt","Thay đổi"],[
        ["Giá trị lịch khả thi",n(scale["initial"]),n(scale["plan"]),n(scale["gain"],signed=True)],
        ["Cận trên",n(scale["upper_old"]),n(scale["upper"]),n(-scale["drop"])],
        ["Khoảng cận",n(scale["initial_gap"]),n(scale["gap"]),n(-scale["saved"])],
    ],[1.77,1.74,1.74,1.25],(1,2,3),pad=98)
    caption("Nguồn ", link("bảng 34 ca","scale"),", dòng 10m. Các mức tiền là giá trị dự báo theo quy ước "
            "làm tròn xuống của mô hình, tính bằng đồng mô phỏng cho toàn ca.")
    paragraph("Giá trị lịch khả thi là cận dưới. Cận trên giới hạn giá trị tốt nhất có thể đạt. "
              "Khoảng giữa hai cận giảm 930.942 đồng vì lịch tăng 905.026 đồng và cận trên giảm 25.916 đồng. "
              "Khoảng còn lại 58.577 đồng cho thấy chưa chứng minh tối ưu toàn cục.")
    heading("Vì sao loại lịch cao hơn 9.346 đồng?")
    paragraph("Mỗi hồ sơ nhận tối đa một đề xuất. Sau mỗi khối 10.000 hồ sơ, lịch phải giữ tổng chi "
              "trong quỹ đã cấp đến thời điểm đó. Lịch chỉ xét quỹ cuối kỳ có điểm cao hơn, nhưng ",
              link("vượt trần tại 392 trong 1.000 khối","campaign"),", nhiều nhất 6.624.350 đồng. "
              "Lịch hai lượt giữ đúng trần ở mọi khối.")
    heading("Phạm vi phép thử")
    paragraph("Phép thử chính có 30 ca, mỗi ca 100.000 hồ sơ. Cả 30 đạt điều kiện giảm ít nhất 20% "
              "khoảng cận dương ban đầu và giữ cận dưới không giảm. ",link("Ba ca một triệu và một ca mười triệu",
              "scale_guide")," dùng lại các vị trí đầu của mẫu để kiểm tải.")
    paragraph(f"Lần chạy ngoại tuyến trên một luồng mất {n(scale['seconds'],2)} giây tính cả kiểm cuối, "
              f"đỉnh bộ nhớ tiến trình {n(scale['memory'],3)} MiB. Một lần đo trên máy tham chiếu "
              "chưa đủ để cam kết thời gian xử lý.")

    start("P13. Toàn mạng đạt, máy 65 vẫn cạn")
    paragraph("Trong một kỳ giả lập 14 ngày, mạng 180 máy đã giao 11.453 trong 11.683 bó tiền, đạt "
              f"{n(atm['network'],3)}%. Riêng ",link("máy 65","atm")," giao 57 trong 77 bó, "
              f"chỉ đạt {n(atm['local'],3)}%. Đây là nghiên cứu trên 32 kỳ phát triển riêng, "
              "tách khỏi năm lượt nghiệm thu ở trang 2.")
    heading("Hai ngày cuối thiếu 20 bó")
    table("Kỳ 1 khi cầu bật tăng, máy 65",["Ngày","Tồn đầu","Nạp","Yêu cầu","Đã giao","Thiếu","Tồn cuối"],
          atm["days"],[.68,1.03,.70,1.08,1.01,.85,1.15],(0,1,2,3,4,5,6),pad=58)
    caption("Ngày đánh số từ 0. Đơn vị là bó giả lập. Bên chấm biết lượng yêu cầu. Khi máy cạn, "
            "lượng đã giao chỉ cho người lập lịch biết một mức tối thiểu của nhu cầu.")
    heading("Bao nhiêu kỳ đạt tỷ lệ giao toàn mạng từ 98%?")
    figure(2,1.96)
    caption("Nguồn ",link("bảng tổng hợp diễn tập","network"),". Mỗi đường cầu có 32 kỳ. Hai thay đổi gồm "
            "tính giá trị tồn chuyển tiếp và xét cả hai hướng cầu khi tuần đầu thấp.")
    paragraph("Khi cầu giảm rồi tăng, số kỳ đạt tăng từ 20 lên 23. Chi phí bình quân tăng 2.647 nghìn đồng "
              "mỗi kỳ, chưa tính phạt thiếu tồn cuối kỳ. Cả 23 kỳ đạt vẫn có máy phục vụ dưới 90%. "
              "Cần lập danh sách rà soát riêng cho các máy này.")
    paragraph("Dừng ở diễn tập theo ",link("tiêu chí đã đặt","policy"),". Trong 23 phương án, chưa có phương án "
              "đạt ít nhất 29 trong 32 kỳ ở cả ba đường cầu.")

    start("P04. Chưa thay quy tắc dự phòng vốn")
    paragraph(f"Trong bài ban đầu, {p['capital'][0]} trên 10 lượt vượt trần vốn khi chấm mức sử dụng "
              f"chưa biết trước. Mức vượt lớn nhất là {n(p['capital'][1],2)} nghìn đồng. "
              "Kiểm tra ràng buộc bằng dự báo ở thời điểm quyết định chưa đủ để bảo đảm vốn thực dùng.")
    heading("Tần suất vượt trần và mức thiếu trong các tình huống xấu")
    paragraph("Thí nghiệm riêng dùng ",link("1.000 danh mục ghép cặp","capital"),
              ", mỗi danh mục 3.000 hồ sơ giả lập trong 12 tháng. Một cách giảm đều trần vốn. "
              "Cách kia dự phòng theo sức ép ở từng vùng. Mỗi bên được phép có tối đa 38 danh mục "
              "vượt trần tổng hoặc trần vùng trong phép kiểm chính.")
    paragraph("Chỉ so điểm khi cả hai cách đều đạt ngưỡng rủi ro trên. Điểm bằng thu ròng sau tổn thất "
              "kỳ vọng, trừ chi phí giữ vốn dự phòng và mức thiếu khi chấm.")
    a,b = capital["stats"]
    table("Hiệu quả và rủi ro dự phòng",["Chỉ tiêu","Đệm đều","Theo vùng"],[
        ["Danh mục vượt trần", n(a[0]),n(b[0])],
        ["Cận trên xác suất vượt, một phía 95%", n(a[1],2)+"%",n(b[1],2)+"%"],
        ["Điểm bình quân",n(a[2],2),n(b[2],2)],
        ["Mức thiếu bình quân ở đuôi 5%",n(a[3],2),n(b[3],2)],
    ],[3.66,1.38,1.46],(1,2),pad=85)
    caption("Nguồn ",link("hai phép kiểm đã đăng ký","risk"),". Hai dòng cuối tính bằng nghìn đồng mô phỏng "
            "mỗi danh mục. Dòng cuối dùng 5% lượt thiếu nặng nhất trong 2.048 lượt phụ của từng danh mục.")
    paragraph(f"Cả hai cách đều đạt ngưỡng tần suất. Cách theo vùng hơn {n(capital['delta'],2)} nghìn đồng "
              f"về điểm trung bình, với cận dưới t một phía 95% xấp xỉ {n(capital['lower'],2)} nghìn đồng. "
              f"Đồng thời, mức thiếu ở đuôi tăng {n(capital['extra'],2)} nghìn đồng. "
              "Trong 679 danh mục tăng điểm có 619 danh mục tăng cả mức thiếu ở đuôi.")
    heading("Điều kiện để xem xét lại")
    paragraph("Nếu trừ thêm 0,30 đồng cho mỗi đồng thiếu ở đuôi, hiệu điểm trung bình còn "
              f"{n(capital['sensitivity'],2)} nghìn đồng. Đây là ",link("phân tích độ nhạy sau thử nghiệm",
              "sensitivity"),". Mức 0,30 chỉ là một giả định để thử.")
    paragraph("Giữ cách đệm đều làm mốc. Chỉ xem xét lại phương án theo vùng sau khi nhóm rủi ro "
              "ấn định trần thiệt hại cho cả hai cách và so điểm trên một mẫu mới.")

    start("Cách tổ chức buổi thử có giới hạn")
    paragraph("Đề nghị trưởng nhóm chỉ phê duyệt buổi diễn tập nội bộ. Dùng dữ liệu đi kèm, "
              "ghi lựa chọn và lý do trước khi mở kết quả. Với mỗi bài, người kiểm tra cần chỉ ra "
              "một tình huống trong đó phương án có điểm cao hơn phải được xem lại.")
    heading("Ba thao tác nên diễn thử")
    paragraph(demo("P07. Chọn lịch khi thiếu người","appointments/"),". Mở ca phát triển 19710, "
              "ngưỡng trễ 30 phút. Đổi trọng số từ 4.548 lên 4.549 đồng và quan sát lịch chuyển "
              "sang ưu tiên hạn. ",link("Ví dụ đổi lịch","demo")," nằm ngoài 1.024 ca kiểm tra mới. "
              "Không dùng kết quả sau ca để đặt lại trọng số.")
    paragraph(demo("P01. Kiểm quỹ theo khối","scale/"),". Chọn quy mô 10 triệu. Yêu cầu người trình bày "
              "tính lại hai tỷ lệ ở trang 5, rồi giải thích vì sao phải loại lịch xét quỹ cuối kỳ. "
              "Nếu không kiểm được quỹ từng khối, giữ lịch gốc.")
    paragraph(demo("P13. Truy nguyên máy thiếu tiền","refill/"),". Chọn máy 65, xem ngày 12 và 13. "
              "Tự cộng tồn đầu, tiền nạp, tiền giao và lượng thiếu. Kiểm tra vì sao tổng số giao "
              "trên mạng vẫn đạt ngưỡng dù máy hết tiền.")
    heading("Đối chiếu từ thư mục gốc của kho mã")
    paragraph("Giao một người khác kiểm các con số. Với mỗi lệnh, ghi lại mã thoát và nội dung cảnh báo. "
              "Mã 0 chỉ xác nhận phạm vi mà lệnh đó đã kiểm.")
    table("Lệnh đối chiếu chỉ đọc",["Hồ sơ","Lệnh Python 3.10, không giải lại"],[
        ["16 bài nghiệm thu","python -B -S -X utf8 -m quality.acceptance"],
        ["P07 đổi lịch","python -B -S -X utf8 -m quality.appointment_delivery --check"],
        ["P01 kiểm tải","python -B -S -X utf8 -m reports.scale_study.check"],
        ["P13 tiếp quỹ","python -B -S -X utf8 -m quality.refill_claims --check"],
        ["P04 dự phòng","python -B -S -X utf8 -m quality.reserve_results --check"],
    ],[1.54,4.96],size=11,pad=81)
    caption("Các lệnh đọc sổ và tài liệu công khai. Muốn kiểm lại từng quyết định cần thêm gói dữ liệu tương ứng. "
            "Các kiểm tra trong dự án chưa thay thế thẩm định độc lập bên ngoài.")
    paragraph("Dừng buổi thử nếu thiếu sổ, có lỗi kiểm tra hoặc xuất hiện dữ liệu thật. "
              "Trước khi mở rộng, gửi lại trưởng nhóm danh sách ngoại lệ, phương án giữ nguyên và lý do đề nghị đổi.")
    return result
