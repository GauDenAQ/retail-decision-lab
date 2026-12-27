"""Editorial sections and native Word exhibits for the P01 load study."""

from decimal import Decimal, ROUND_HALF_UP

from reports.dispatch.word.layout import (caption, chart, font, page, paragraph as p, sub, table)
from .evidence import (ARCHIVE, CAMPAIGN, COUNT, DELIVERED, FIRST, LABELS, LAST,
                       LINUX, MAIN, PLANS, STAGES, STATS, TOY, p_value, require)

TITLE = "Phân bổ quỹ cho 10 triệu khách giả lập"
DATA = STATS["stages"]
CASE = {r["position"]: r for r in MAIN}
T = FIRST["total"]
D = FIRST["distribution"]


def f(x, places=0, sign=False):
    z = Decimal(str(x)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return ("+" if sign and z>0 else "") + format(z, f",.{places}f").translate(
        str.maketrans(",.-", ".,−"))


def pct(x, places=4):
    return f(x,places)+"%"


def tab(d, title, cols, rows, widths, right=None, pad=78):
    right = set(range(1,len(cols))) if right is None else set(right)
    table(d,cols,rows,widths,right,title,size=11.5,padding=pad)


def note(d, s):
    caption(d, s, size=10.5)


def figures():
    examples = [12,18,24]
    return {
        1: ("Khoảng cách giữa hai cận trước dự phòng, tính bằng đồng trên từng ca",
            "extended_cases.csv, 100k, ca 12, 18 và 24, G0_vnd và G1_vnd",
            [f"Ca {i}" for i in examples],["Lịch gốc (đồng)","Lịch mới (đồng)"],
            [[CASE[i][k] for i in examples] for k in ("G0_vnd","G1_vnd")],
            0,15000,3000,"0"),
        2: ("Ba câu hỏi về cấp quỹ, số ca trên 30 ca chính",
            "extended_cases.csv, 100k, free_over_blocks, final_choice, cost_of_prefix_low_vnd",
            ["Vượt quỹ tạm thời","Chọn lịch free","Chứng minh có tổn thất"],
            ["Số ca"], [[FIRST["free_over_any"],FIRST["final_winners"]["free"],
                          FIRST["positive_cost_of_prefix_proved"]]],0,35,5,"0"),
    }


def opening(d):
    d.add_paragraph(TITLE,style="Title")
    p(d,"Đề xuất giữ trần quỹ sau mỗi khối và thử tiếp cách phân bổ chung cho cả chiến dịch. "
      f"Trên 30 ca chính, mỗi ca 100.000 khách, khoảng cách giữa hai cận thu hẹp trung bình "
      f"{pct(D['gap_reduction_pct']['mean'])}. Giá trị lịch khả thi, đo bằng cận dưới, "
      f"chỉ tăng {pct(D['lower_gain_pct']['mean'],7)}. "
      "Hai tỷ lệ trả lời hai câu hỏi khác nhau.")
    sub(d,"Điều đã đo được")
    p(d,"Một lịch tiếp thị chọn khách, sản phẩm, ngày và kênh liên hệ. Mỗi khách nhận tối đa một đề xuất. "
      "Cận dưới ghi nhận giá trị dự báo của một lịch khả thi sau khi làm tròn xuống. "
      "Cận trên giới hạn mức tốt nhất có thể đạt trong mô hình.")
    tab(d,"Tách lần xác nhận và thử tải",
        ["Khách mỗi ca","Số ca","Thu hẹp khoảng cận","Tăng cận dưới","Vai trò"],
        [[label,f(COUNT[key]),pct(DATA[key]["distribution"]["gap_reduction_pct"]["mean"]),
          pct(DATA[key]["distribution"]["lower_gain_pct"]["mean"],7),purpose]
         for label,key,purpose in zip(LABELS,STAGES,("Kiểm chính","Thử tải","Thử tải"))],
        [1.23,.64,1.79,1.39,1.45],right=(1,2,3))
    note(d,"Nguồn P01, extended_claims.json, mục stages. Mỗi tỷ lệ là trung bình các tỷ lệ từng ca trước "
         "khi dùng lịch hoặc cận dự phòng. Hai cỡ lớn dùng lại các vị trí đầu của mẫu chính.")
    sub(d,"Các ca thử tải cho thấy giới hạn nào?")
    mid = DATA["1m"]["distribution"]
    p(d,f"Trong ba ca một triệu khách, cận dưới tăng từ {f(mid['lower_gain_vnd']['low'])} đến "
      f"{f(mid['lower_gain_vnd']['high'])} đồng. Ca thứ ba có tỷ lệ thu hẹp thấp nhất trong nhóm, "
      f"đạt {pct(mid['gap_reduction_pct']['low'])}.")
    p(d,f"Ở mốc 10 triệu khách, xử lý {f(LAST['edges'])} đề xuất đã lọc mất {f(LAST['seconds_charged'],3)} giây "
      f"tính vào hạn ca, gồm cả kiểm lại. Đỉnh bộ nhớ ghi nhận là {f(LAST['peak_mib'],3)} MiB. "
      "Đây là một phép đo ngoại tuyến trên một luồng, chưa đủ để cam kết thời gian phục vụ.")
    p(d,f"Ở cỡ này, lịch chỉ giữ trần cuối kỳ vượt quỹ tạm thời tại {LAST['free_over_blocks']} "
      f"trong 1.000 mốc. Để áp dụng lịch đó, cần thỏa thuận cấp vốn sớm hơn. "
      "Chưa có bằng chứng cần nới trần để tăng mức tối ưu trong ca này.")
    sub(d,"Quyết định tiếp theo")
    p(d,"Ưu tiên kiểm chi phí vận hành và sự đồng ý của khách trước khi thử trên dữ liệu nghiệp vụ. "
      "Điểm trong báo cáo là đồng mô phỏng. Thí nghiệm chưa đo phản hồi ẩn, doanh thu hay lợi nhuận thực.")
    note(d,"Tra cứu theo trang. Quy tắc và ví dụ ở trang 2–4. Kiểm định và các ca khó ở trang 5–8. "
         "Sổ 10 triệu, thời gian, khả năng tái lập và lệnh kiểm ở trang 9–12.")


def limits(d):
    page(d,"Khi nào được dùng quỹ của khối sau?")
    p(d,"Một đợt tiếp thị có danh mục 50 sản phẩm thuộc sáu nhóm. Từ thông tin chi tiêu, "
      "mỗi khách chỉ được xét một bậc trong từng nhóm đủ điều kiện. Bộ sinh loại người không đồng ý "
      "hoặc đã chạm ngưỡng liên hệ rồi ghép sản phẩm với kênh và ngày phù hợp.")
    sub(d,"Giá trị dự báo và số tiền phải giữ")
    p(d,"Giá trị ròng bắt đầu từ xác suất mua tăng thêm nhân biên lợi ích. Mô hình trừ phí liên hệ, "
      "chi phí quà tặng theo xác suất phản hồi, rủi ro và phần doanh số có thể chuyển từ sản phẩm khác. "
      "Khi giữ quỹ, lịch phải dành đủ phí và toàn bộ quà tặng cho từng đề xuất được chọn.")
    p(d,"Mỗi khối gồm 10.000 vị trí khách. Sau khối thứ b, ngân sách lũy kế là b nhân 25 triệu đồng. "
      "Ba hạn mức kênh cũng tăng theo số khối đã xử lý.")
    tab(d,"Trần lũy kế theo ranh giới khối",
        ["Cuối khối","Cuộc gọi","Tin nhắn","Ứng dụng","Quỹ (đồng)"],
        [[f(b),*[f(b*k) for k in (600,1500,2200,25_000_000)]] for b in (1,2,10,100,1000)],
        [1.05,1.08,1.12,1.22,2.03])
    note(d,"Nguồn projects/P01/stream.py, build_block và _limits. Hạn mức cho ba kênh lần lượt bằng "
         "6%, 15% và 22% số vị trí. Quỹ bằng 2.500 đồng mỗi vị trí. Hạn mức chỉ kiểm tại cuối khối.")
    sub(d,"Hai hợp đồng dẫn tới hai bài toán")
    p(d,"Nếu cấp quỹ theo tiến độ, lịch P phải đáp ứng cả bốn trần sau từng khối. "
      "Tiền dư chuyển sang khối sau. Dùng trước tiền của khối chưa đến hạn là vi phạm, "
      "ngay cả khi cả chiến dịch kết thúc dưới trần.")
    p(d,"Nếu có toàn bộ nguồn lực từ đầu, bài F chỉ giữ bốn trần cuối kỳ. "
      "Mọi lịch hợp lệ cho P đều dùng được cho F. Vì thế giá trị tối ưu của F không thấp hơn của P.")
    p(d,"Cả hai bài đều biết trước dữ liệu quan sát của tất cả khối. Thứ tự cấp quỹ là ràng buộc "
      "nghiệp vụ giả định. Không có thử nghiệm ra quyết định trước dòng khách chưa biết.")
    note(d,"Nguồn research/stream_bound/PROTOCOL.md, phạm vi và các bước 1–4. "
         "Các trường tiền có hậu tố vnd trong sổ bằng đồng.")


def manual(d):
    page(d,"Tính tay với bốn khách và hai lần cấp quỹ")
    p(d,"Giả sử mỗi đề xuất cần giữ 10 nghìn đồng. Khối đầu được cấp 10 nghìn, khối sau thêm 10 nghìn. "
      "Có đủ suất liên hệ. Bốn đề xuất thuộc bốn khách khác nhau. Bảng dùng nghìn đồng để dễ tính.")
    tab(d,"Bốn đề xuất trong ví dụ minh họa",
        ["Khách","Khối","Cần giữ","Giá trị ròng","Chọn theo P","Chọn theo F"],
        [[name,str(i),str(c),str(v),*[("Có" if name in TOY[k]["chosen"] else "Không") for k in ("P","F")]]
         for name,i,c,v in (("A",1,10,14),("B",1,10,13),("C",2,10,5),("D",2,10,4))],
        [.87,.66,.94,1.29,1.37,1.37],right=(1,2,3))
    note(d,"Ví dụ tự tạo. Hàm example trong evidence.py duyệt cả 16 tập con. Không đưa ví dụ vào mẫu kiểm định.")
    sub(d,"Giữ lịch cấp quỹ hay xin ứng trước?")
    p(d,"Theo P, chỉ một khách ở khối đầu có thể nhận đề xuất. Chọn A rồi C cho giá trị 14 + 5 = 19. "
      "Theo F, dành cả hai suất cho A và B cho giá trị 14 + 13 = 27. "
      "Để có thêm 8 nghìn đồng giá trị mô hình, phải được dùng sớm 10 nghìn đồng ngân sách.")
    sub(d,"Tự chứng minh không còn cách chọn tốt hơn")
    p(d,"Gắn một mức giá cho mỗi suất 10 nghìn. Với từng khách, chỉ giữ phần giá trị vượt mức giá "
      "của khối đó, hoặc 0 nếu thấp hơn. Cộng các phần dư rồi cộng tiền định giá hai suất.")
    tab(d,"Cận trên khớp lịch khả thi trong ví dụ",
        ["Bài","Giá hai suất","Phần dư A, B, C, D","Tổng giá","Cận trên"],
        [[k," và ".join(map(str,v["prices"])),", ".join(map(str,v["residual"])),
          str(sum(v["prices"])),str(v["score"])] for k,v in TOY.items()],
        [.65,1.49,2.24,1.06,1.06],right=(3,4))
    p(d,"Trong P, nếu dời một suất sang khối sau, giá của suất ấy giảm từ 13 xuống 4. "
      "Tổng giá hai suất dùng thực tế vì thế không vượt 17. Cộng phần dư 2 được cận 19. "
      "Trong F, dùng giá 5 cho cả hai suất cho cận 10 + 17 = 27.")
    p(d,"Nếu lấy cận 19 để chặn bài F, chính lịch A và B đạt 27 đã bác bỏ cận đó. "
      "Đây là lý do phải ghi rõ ràng buộc đi kèm mỗi cận.")


def method(d):
    page(d,"Từ hai lượt đọc đến lịch có thể kiểm lại")
    p(d,"Giải từng khối giúp giới hạn bộ nhớ nhưng cũng có thể chi hết tiền trước khi gặp nhóm "
      "có giá trị cao hơn. Lượt đầu giữ lịch gốc và tóm tắt các khả năng sử dụng quỹ. "
      "Lượt sau lập lịch mới theo phân bổ đã tính cho toàn chiến dịch.")
    tab(d,"Phạm vi ba lịch nguyên",["Lịch","Cách phân bổ","Trần bắt buộc"],
        [["v0","Giải từng khối bằng phần còn lại sau khối trước.","Mọi mốc của P"],
         ["pooled","Phối hợp các khối, dành nguồn lực cho khối sau.","Mọi mốc của P"],
         ["free","Phối hợp các khối với quyền dùng quỹ sớm.","Mốc cuối của F"]],
        [1.00,3.85,1.65],right=())
    sub(d,"Chọn lịch")
    p(d,"Mỗi phương án của một khối được rút thành một cột ghi giá trị, quỹ và mức dùng ba kênh. "
      "Hai bài quy hoạch tuyến tính trộn các cột theo hai hợp đồng. Kết quả cung cấp giá tài nguyên "
      "và mức phân bổ. Giá trị bài toán trên số cột hữu hạn chưa phải cận trên của toàn bộ lựa chọn.")
    p(d,"Lượt hai giải lại từng khối với mức phân bổ mới. Quy hoạch động thử điều chỉnh tối đa "
      "32 khách sát ranh giới chọn và loại, giữ nguyên những người khác. Nếu vượt trần kênh, bỏ điều chỉnh.")
    p(d,"Để dự phòng, chọn lịch có tổng điểm cao nhất trong các lịch đủ điều kiện trước khi làm tròn "
      "về đồng. So sánh cả lịch vì ghép khối tốt nhất của từng lịch có thể gây vượt quỹ. "
      "Nếu hòa điểm, ưu tiên lần lượt v0, pooled, free.")
    sub(d,"Chặn mức tốt nhất còn có thể đạt")
    p(d,"L là tổng giá trị của lịch khả thi sau làm tròn xuống. Để tính U, với từng khách lấy phần dư "
      "lớn nhất của mọi đề xuất sau khi trừ giá nguồn lực, thấp nhất bằng 0. Cộng các phần dư với "
      "giá trị phần nguồn lực được cấp rồi làm tròn lên.")
    p(d,"Giá chung của khối đầu và giá chung từ bài F đều tạo cận cho cả hai hợp đồng. "
      "Giá theo khối của bài P phải không âm và không tăng theo từng nguồn lực. "
      "Như ví dụ trang 3, chuyển phần dư sang khối sau không làm tăng tổng giá.")
    p(d,"Khi báo lịch cuối, lấy cận trên nhỏ nhất hợp lệ cho từng bài. Khi kiểm giả thuyết đã đăng ký, "
      "phải dùng đúng cặp lịch và giá quy định trước, kể cả khi một cận mới kém hơn.")
    note(d,"Nguồn research/stream_bound/PROTOCOL.md, bước 1–5 và research/scale_trial/PROTOCOL.md, "
         "mục 2–4. Dữ liệu ẩn không được dùng để chọn hoặc chấm lịch.")


def inference(d):
    page(d,"Phép kiểm chính chỉ dùng 30 ca")
    p(d,"Mỗi ca chính ghép hai phương án trên cùng 100.000 vị trí khách. Mốc một triệu dùng lại "
      "ba vị trí rút đầu tiên. Mốc 10 triệu tiếp tục mở rộng vị trí thứ nhất. "
      "Khi quy mô thay đổi, cùng một khối đầu vào vẫn có thể nhận lịch khác.")
    tab(d,"Số khối đã xử lý và phần lặp giữa các cỡ",["Khách/ca","Ca","Khối","Khối lặp","Đề xuất sau lọc"],
        [[label,str(COUNT[k]),f(g["total"]["blocks"]),f(g["total"]["repeated_blocks"]),
          f(g["total"]["edges"])] for label,k,g in [(v,s,DATA[s]) for v,s in zip(LABELS,STAGES)]],
        [1.32,.6,1.04,1.14,2.40])
    note(d,"Nguồn extended_claims.json, campaign và stages. Vị trí trong bảng ca đếm từ 1. "
         "Một khối được nhận diện theo vị trí rút và thứ tự khối trong ca.")
    p(d,f"Cả 34 lượt xử lý {f(CAMPAIGN['positions'])} vị trí kể cả lặp. "
      f"Bỏ phần lặp còn {f(CAMPAIGN['distinct_positions'])} vị trí và "
      f"{f(CAMPAIGN['distinct_edges'])} đề xuất. Đây đều là số lượng giả lập.")
    sub(d,"Thế nào là một ca đạt?")
    p(d,"G₀ là cận trên theo giá khối đầu trừ cận dưới của v0. G₁ là cận trên theo giá từng khối "
      "trừ cận dưới của pooled. Trước dự phòng, cần G₀ > 0, 5G₁ ≤ 4G₀ và cận dưới của pooled "
      "không thấp hơn v0. Nghĩa là phải thu hẹp ít nhất 20%. G₀ bằng 0 tính trượt.")
    sub(d,"Vì sao ngưỡng là 20 trên 30?")
    p(d,"Giả thuyết gốc cho rằng tối đa một nửa trong 2⁶² hạt có thể đạt. Nếu rút đều 30 hạt "
      "không hoàn lại và kết quả từng hạt cố định, xác suất đạt ít nhất k ca lớn nhất khi đúng "
      "một nửa miền đạt. Dùng đuôi phân phối siêu bội tại biên này.")
    tab(d,"Kiểm định một phía ở mức 5%",["Số ca đạt k","Xác suất từ k ca đạt trở lên","So với ngưỡng 5%"],
        [["19",f(p_value(19),7),"Cao hơn"],["20",f(p_value(20),7),"Thấp hơn"],
         ["30 đã quan sát",f(p_value(30)*10**10,5)+" × 10⁻¹⁰","Thấp hơn"]],
        [1.60,2.87,2.03],right=(1,))
    p(d,"Cả 30 ca đều đạt, không có ca G₀ bằng 0. Với các giả định trên, bác bỏ giả thuyết gốc ở mức 5%. "
      "Dấu băm xác định tệp đã dùng nhưng không chứng minh cách rút ngẫu nhiên. "
      "Phép kiểm không ước lượng xác suất sinh lợi.")
    note(d,"Nguồn research/scale_trial/PROTOCOL.md, mục 1–3. Tử và mẫu nguyên tại extended_claims.json, "
         "primary. Hàm tail trong evidence.py tính lại ba xác suất.")


def headline(d):
    page(d,"Khoảng cận hẹp hơn, giá trị lịch tăng bao nhiêu?")
    p(d,f"Trong mẫu chính, khoảng cận giảm bình quân từ {f(D['G0_vnd']['mean'],2)} xuống "
      f"{f(D['G1_vnd']['mean'],2)} đồng mỗi ca. Lịch mới đóng góp "
      f"{f(D['lower_gain_vnd']['mean'],2)} đồng vào mức giảm. Phần còn lại đến từ cận trên.")
    sub(d,"Khoảng cận của ba ca trong mẫu chính, đơn vị đồng")
    chart(d,figures,1,height=2.16)
    note(d,"Nguồn extended_cases.csv, 100k, G0_vnd và G1_vnd. Chọn ba ca sau khi xem kết quả để "
         "giải thích ba điểm khác nhau ở trang 7. Cả ba cặp dùng cận trước dự phòng.")
    sub(d,"Tách phần tăng giá trị khỏi phần hạ cận trên")
    tab(d,"Phân rã tổng chênh lệch khoảng cận",
        ["Thành phần trong 30 ca","Tổng (đồng)","Tỷ trọng"],
        [[s,f(T[k]),pct(100*T[k]/T["gap_reduction_vnd"],2)] for s,k in
         (("Tăng cận dưới của lịch","lower_gain_vnd"),("Hạ cận trên","upper_drop_vnd"),
          ("Tổng thu hẹp","gap_reduction_vnd"))],
        [3.48,1.73,1.29])
    p(d,f"Lấy mức thu hẹp chia G₀ của từng ca rồi tính trung bình cho "
      f"{pct(D['gap_reduction_pct']['mean'])}. Nếu chia tổng thu hẹp cho tổng G₀ "
      f"là {f(T['G0_vnd'])} đồng, tỷ lệ thành {pct(FIRST['weighted']['gap_reduction_pct'])}. "
      "Cách thứ hai cho ca có khoảng ban đầu lớn trọng số cao hơn.")
    p(d,f"Muốn đo lịch mới tốt hơn bao nhiêu, mẫu số phải là cận dưới của v0. "
      f"Trung bình tỷ lệ tăng theo ca chỉ là {pct(D['lower_gain_pct']['mean'],7)}. "
      "Mức tăng này chưa trừ chi phí tính toán và chi phí thay đổi quy trình.")
    note(d,"Nguồn extended_claims.json, stages.100k, các trường total, distribution và weighted. "
         "Ở mỗi ca, G₀ − G₁ bằng phần hạ cận trên cộng phần tăng cận dưới.")


def exceptions(d):
    page(d,"Ba ca làm thay đổi cách đọc kết quả")
    p(d,"Các ca dưới đây thuộc nhóm 100.000. Trong bảng, L₀ và U₀ dùng cách cũ. "
      "L₁ là cận dưới của pooled. U₁ dùng giá theo khối của cách mới. Đơn vị là đồng.")
    tab(d,"Cận trước dự phòng cho ba trường hợp",
        ["Ca","L₀","U₀","L₁","U₁"],
        [[str(i),*[f(CASE[i][k]) for k in ("L0_vnd","U0_vnd","Lpooled_vnd","Unested_vnd")]]
         for i in (12,18,24)],[.54,1.49,1.49,1.49,1.49])
    r,s,x = (CASE[i] for i in (12,18,24))
    require(D["gap_reduction_pct"]["low_positions"]==[12] and D["upper_drop_vnd"]["low_positions"]==[18]
            and D["lower_gain_vnd"]["low_positions"]==[24] and D["G1_vnd"]["high_positions"]==[20],
            "cực trị nhóm chính")
    sub(d,"Ca 12 có tỷ lệ thu hẹp thấp nhất")
    p(d,f"Khoảng cận từ {f(r['G0_vnd'])} xuống {f(r['G1_vnd'])} đồng, giảm "
      f"{pct(r['gap_reduction_pct'])}. Ca còn khoảng lớn nhất sau thay đổi lại là ca 20, "
      f"với {f(CASE[20]['G1_vnd'])} đồng. Hai cách xếp theo tỷ lệ và số đồng cho kết quả khác nhau.")
    sub(d,f"Ca 18 có cận trên mới cao hơn {f(-s['upper_drop_vnd'])} đồng")
    p(d,f"Cận trên cao hơn khiến chứng nhận kém chặt. Tuy vậy, cận dưới tăng "
      f"{f(s['lower_gain_vnd'])} đồng. Khoảng giảm ròng {f(s['gap_reduction_vnd'])} đồng, "
      f"từ {f(s['G0_vnd'])} xuống {f(s['G1_vnd'])} đồng.")
    p(d,f"Sau kiểm định, nếu ghép cận trên cũ với lịch mới thì còn "
      f"{f(s['prefix_U_vnd'])} − {f(s['prefix_L_vnd'])} = {f(s['prefix_gap_vnd'])} đồng. "
      f"Thay {f(s['G1_vnd'])} bằng {f(s['prefix_gap_vnd'])} trong phép kiểm chính sẽ dùng "
      "một tiêu chí thuận lợi hơn tiêu chí đã chốt.")
    sub(d,"Ca 24 tăng giá trị ít nhất")
    p(d,f"Hiệu hai cận dưới là {f(x['lower_gain_vnd'])} đồng. Mức tăng của tổng điểm mô hình trước "
      f"khi làm tròn từng đề xuất nằm trong khoảng từ {f(x['model_delta_low_ticks']/10**6,6)} đến "
      f"{f(x['model_delta_high_ticks']/10**6,6)} đồng. Vì lấy sàn từng lịch riêng rồi mới trừ, "
      "hiệu hai cận nguyên có thể nằm ngoài khoảng đó.")
    p(d,"Cách kiểm là chia mỗi đồng thành một triệu đơn vị nhỏ. Mỗi lựa chọn mất dưới một đơn vị "
      "khi lấy sàn. Lấy hiệu hai tổng đã làm tròn rồi trừ số lượt cũ để chặn dưới, cộng số lượt "
      "mới để chặn trên. Sau đó quy đổi về đồng.")
    w = FIRST["weighted"]
    p(d,f"Áp dụng cùng cách chặn cho tổng của 30 ca, tỷ lệ tăng trước khi làm tròn nằm từ "
      f"{pct(w['model_delta_low_pct'],9)} đến {pct(w['model_delta_high_pct'],9)}. "
      "Mẫu số là tổng điểm cũ trước khi làm tròn. Tỷ lệ này cũng phụ thuộc vào độ chính xác "
      "của các giá trị do bộ sinh cung cấp.")
    note(d,"Nguồn extended_claims.json, weighted và extended_cases.csv, vị trí 12, 18, 20 và 24. Ca 24 có "
         f"{f(x['v0_contacts'])} và {f(x['pooled_contacts'])} lượt. Cả 30 ca vẫn tăng giá trị "
         "khi xét sai số lấy sàn. Các cực trị là mô tả sau quan sát.")


def negotiation(d):
    page(d,"Có đáng xin cấp quỹ sớm hơn?")
    p(d,"Cần tách ba việc. Một lịch có dùng quá quỹ đã cấp? Nếu chỉ giữ trần cuối thì lịch nào tốt nhất "
      "trong số đã thử? Các cận có đủ chặt để chứng minh chính quy tắc cấp quỹ làm mất giá trị?")
    sub(d,"Số ca trong 30 ca chính, các nhóm có thể trùng nhau")
    chart(d,figures,2,height=2.02)
    note(d,"Nguồn extended_cases.csv, 100k. Cột trái đếm lịch free vượt quỹ tại ít nhất một mốc. "
         "Cột giữa đếm lần free thắng khi áp trần cuối. Cột phải đếm lần cận dưới tổn thất dương.")
    sub(d,"Đo phần lợi ích có thể bị bỏ lỡ")
    p(d,"Lấy giá trị tối ưu của F trừ giá trị tối ưu của P. Cận dưới của hiệu bằng số lớn hơn giữa "
      "0 và cận dưới F trừ cận trên P. Cận trên của hiệu bằng cận trên F trừ cận dưới P. "
      "Ở đây được phép chọn cận tốt nhất hợp lệ cho từng bài.")
    r = CASE[24]
    tab(d,"Hai hồ sơ thương lượng, số tiền bằng đồng",
        ["Ca","Mốc vượt quỹ","Vượt nhiều nhất","Tổn thất tối ưu có thể có"],
        [[label,f"{f(x['free_over_blocks'])}/{f(x['blocks'])}",f(x["free_max_cash_vnd"]),
          f"{f(x['cost_of_prefix_low_vnd'])} đến {f(x['cost_of_prefix_high_vnd'])}"]
         for label,x in (("Ca 24",r),("10 triệu",LAST))], [1.02,1.3,1.62,2.56])
    p(d,f"Muốn thực hiện nguyên lịch free của ca 24, cần được phép ứng trước tới "
      f"{f(r['free_max_cash_vnd'])} đồng. Đây là nhu cầu quỹ tạm thời của một lịch cụ thể, "
      "không phải phí ứng vốn hay số tiền tối thiểu cho mọi lịch.")
    p(d,f"Nếu riêng phí thay đổi đã vượt {f(r['cost_of_prefix_high_vnd'])} đồng thì ngay cả mức tăng "
      "tốt nhất còn phù hợp với cận cũng không đủ bù phí ở ca 24. Với 10 triệu khách, cận dưới "
      "bằng 0 nên chưa chứng minh được lợi ích của việc nới trần.")
    note(d,"Nguồn extended_cases.csv, 100k vị trí 24 và 10m vị trí 1. Các ca này chỉ vượt trần tiền. "
         "Thay hợp đồng cấp quỹ vẫn phải giữ tổng ngân sách và suất kênh cuối kỳ.")


def ten_million(d):
    page(d,"Sổ phân bổ của ca 10 triệu khách")
    x = LAST
    m = next(c["metrics"] for c in DELIVERED["cases"] if c["stage"]=="10m")
    p(d,f"Lịch pooled giữ đủ quỹ cho {f(x['pooled_contacts'])} liên hệ. "
      f"So với v0, lịch này chọn ít hơn {f(x['v0_contacts']-x['pooled_contacts'])} liên hệ, "
      f"nhưng cận dưới tăng {f(x['lower_gain_vnd'])} đồng. Tối đa hóa số người được liên hệ "
      "sẽ đặt ra một mục tiêu khác.")
    tab(d,"Quỹ và giá trị của ba lịch, đơn vị đồng",
        ["Lịch","Liên hệ","Tiền cam kết","Cận dưới","Đạt P"],
        [[k,f(x[k+"_contacts"]),f(x[k+"_cash_vnd"]),f(m["lower"][k]),
          "Có" if x[k+"_min_cash_margin_vnd"]>=0 else "Không"] for k in PLANS],
        [.83,1.23,1.81,1.83,.80],right=(1,2,3))
    note(d,"Nguồn extended_cases.csv, 10m vị trí 1. Cả ba lịch tôn trọng bốn trần cuối. "
         "Cột cuối xét cả các mốc trước khi kết thúc chiến dịch.")
    sub(d,"Kênh nào còn dư?")
    used = [c-s for c,s in zip((600000,1500000,2200000),m["slack"]["pooled"][:3])]
    require(sum(used)==x["pooled_contacts"],"tổng số liên hệ")
    tab(d,"Tải kênh của pooled",["Kênh","Trần cuối","Đã dùng","Còn dư"],
        [[label,f(used[i]+m["slack"]["pooled"][i]),f(used[i]),f(m["slack"]["pooled"][i])]
         for i,label in enumerate(("Gọi","Tin nhắn","Ứng dụng"))],[1.64,1.62,1.62,1.62])
    p(d,"Khi kết thúc, cả ba kênh vẫn còn suất nhưng pooled đã dùng hết quỹ cam kết. "
      "Nếu chỉ tăng số suất mà giữ nguyên quỹ, chưa có căn cứ để hứa tăng giá trị.")
    sub(d,"Cận trên nào còn dùng được?")
    p(d,f"Cận trên gốc là {f(x['U0_vnd'])} đồng. Với P, giá theo khối cho cận "
      f"{f(x['Unested_vnd'])} đồng. Khoảng còn {f(x['G1_vnd'])} đồng, tương đương "
      f"{pct(x['prefix_gap_pct'],8)} cận dưới. So với khoảng gốc "
      f"{f(x['G0_vnd'])} đồng, mức thu hẹp là {pct(x['gap_reduction_pct'])}.")
    p(d,f"Trước khi làm tròn, mức tăng từ v0 sang pooled nằm trong khoảng "
      f"{f(x['model_delta_low_ticks']/10**6,6)} đến {f(x['model_delta_high_ticks']/10**6,6)} đồng. "
      "Đây là mức tăng dự báo nếu thực hiện lịch mới thay lịch gốc trong cùng mô hình.")
    p(d,f"Với F, dùng giá chung cho cận {f(x['Ushared_vnd'])} đồng. "
      f"Lịch free có cận dưới cao hơn pooled {f(x['Lfree_vnd']-x['Lpooled_vnd'])} đồng. "
      "Chênh hai lịch tìm được chưa đo chính xác chênh hai tối ưu vì khoảng cận còn giao nhau.")
    note(d,"Nguồn scale-10m.json, cases, stage 10m, metrics.slack, lower, upper, prefix và final. "
         "Mỗi kênh đếm số liên hệ. Phép đo 10 triệu chỉ có một ca.")


def runtime(d):
    page(d,"Thời gian và bộ nhớ có đủ cho một lượt?")
    x = LAST
    p(d,f"Ca 10 triệu mất {f(x['seconds_charged']/60,2)} phút tính vào hạn 120 phút. "
      f"Trong đó {f(x['seconds_recheck']/60,2)} phút dành cho lượt kiểm lại cuối mốc, gồm cả phát lại. "
      "Không dùng con số này để ước lượng thời gian chờ của một khách.")
    tab(d,"Tổng giây theo từng mốc",["Khách/ca","Ca","Đến DONE","Kiểm lại","Tính vào hạn","Giây/khối"],
        [[label,str(COUNT[k]),*[f(DATA[k]["total"][v],3) for v in
          ("seconds_done","seconds_recheck","seconds_charged")],
          f(DATA[k]["total"]["seconds_charged"]/DATA[k]["total"]["blocks"],3)]
         for k,label in zip(STAGES,LABELS)],[1.08,.46,1.20,1.08,1.51,1.17])
    note(d,"Nguồn extended_claims.json, stages, total. Cột tính vào hạn đã gồm hai cột trước. "
         "Giây/khối bằng tổng thời gian chia tổng khối. Tổng dùng số trước khi làm tròn.")
    sub(d,"Chi phí nào đã nằm trong đồng hồ?")
    p(d,f"Ở lượt 10 triệu, {f(x['seconds_done'],3)} giây đến khi ghi xong hồ sơ gồm "
      f"{f(x['seconds_v0'],3)} giây đo v0 riêng, {f(x['seconds_last_build'],3)} giây lập hồ sơ mới "
      f"và {f(x['seconds_check'],3)} giây kiểm ban đầu, cùng chi phí ghi sổ và chuẩn bị. "
      "Các bước có phạm vi khác nhau nên chưa thể lấy thương để kết luận thuật toán nào nhanh hơn.")
    p(d,f"Tổng thời gian CPU ghi nhận của ca này là {f(x['cpu_s'],3)} giây. Không cộng CPU vào "
      "thời gian thực đã trôi qua. Khởi động chung, chờ duyệt, đóng gói và kiểm ngoài sổ có thể "
      "kéo dài thời gian bàn giao.")
    sub(d,"Đỉnh từng ca so với hạn mức")
    tab(d,"Tài nguyên lớn nhất và trần áp dụng cho từng ca",
        ["Khách/ca","Giây / hạn","RAM / hạn (MiB)","Tệp / hạn (MiB)"],
        [[label,*[f(DATA[k]["distribution"][meter]["high"]/scale,3)+" / "+f(DATA[k]["config"][limit])
         for meter,scale,limit in (("seconds_charged",1,"seconds"),("peak_mib",1,"memory_mib"),
                                   ("disk_bytes",2**20,"disk_mib"))]]
         for k,label in zip(STAGES,LABELS)],[1.09,1.84,1.89,1.68])
    p(d,"Đỉnh bộ nhớ tiến trình có thể gồm phần đã dùng ở ca trước. Dung lượng tệp tính theo "
      "byte logic của sổ ca và tệp v0 tạm. Sổ chung và phần đệm hệ điều hành nằm ngoài hạn này.")
    note(d,"Nguồn scale-10m.json, resources và stages. Không có lần mất tiến trình ghi nhận. "
         "Đo ở ranh giới thao tác, chưa kiểm khả năng ngắt tức thời.")


def reproducibility(d):
    page(d,"Cùng quyết định có thể khác dấu tệp")
    p(d,"Khi chuyển máy, lịch và các cận nguyên có giữ nguyên không? Các số thực trung gian và hồ sơ "
      "có trùng hoàn toàn không? Thử nghiệm này dùng ba hạt phát triển ở năm cỡ lồng nhau, từ "
      "1.000 đến 50.000 khách, tách khỏi mẫu 30 ca và các lượt thử tải.")
    sub(d,"Đối chiếu Windows và Ubuntu")
    tab(d,"So sánh 15 hồ sơ phát triển",["Phép đối chiếu","Kết quả","Ý nghĩa"],
        [["Hồ sơ khớp nguyên bản",f"{LINUX['exact_records']}/15","Có sai khác khi phát lại."],
         ["Dấu khối đầu vào khớp",f"{LINUX['exact_blocks']}/{LINUX['total_blocks']}",
          "Một sai khác nhỏ cũng đổi dấu."],
         ["Dấu kiểm số nguyên khớp","15/15","Lịch và cận nguyên đều khớp."]],
        [2.34,1.02,3.14],right=(1,))
    p(d,f"Có {len(LINUX['over64'])} hệ số giá tiền lệch quá ngưỡng 64 đơn vị ở chữ số nhị phân cuối "
      f"của số thực. Trường hợp lớn nhất lệch {f(max(x[1] for x in LINUX['over64']))} đơn vị. "
      "Sau khi làm tròn lên theo thang giá nguyên, cả bốn cặp vẫn rơi vào cùng mức giá.")
    p(d,"Bốn hồ sơ không qua điều kiện về sai số. Trạng thái chung vẫn là DIFFERENT. "
      "Chưa có phép đo nào ở đây chứng minh "
      "có thể tái lập nguyên vẹn ca 10 triệu trên Linux. Nếu thấy sai khác mới, cần lưu hai bản "
      "và xác định trường lệch trước khi công nhận lần chạy.")
    note(d,"Nguồn quality/scale_portability/linux-cases.json và quality/scale_equivalence/windows-report.json. "
         "Các khối phát triển có thể lặp giữa nhiều cỡ. So sánh nền tảng được thực hiện sau quan sát.")
    sub(d,"Có lần tìm giá dừng bất thường")
    tab(d,"Số lần tìm giá trả mã 2",["Khách/ca","v0","pooled","free","Khối đã xử lý"],
        [[label,*[f(DATA[k]["total"][m+"_code2"]) for m in PLANS],f(DATA[k]["total"]["blocks"])]
         for k,label in zip(STAGES,LABELS)],[1.39,1.04,1.21,1.03,1.83])
    p(d,"Mã 2 của bộ tìm giá L-BFGS-B không chứng minh hội tụ. Giá hợp lệ vẫn có thể chặn trên "
      "khi đã kiểm điều kiện không âm, thứ tự giá và phần dư trên toàn bộ đề xuất. "
      "Giá kém có thể làm cận rộng hơn. Không có lần trả mã 1 trong ba nhóm.")
    note(d,"Nguồn extended_claims.json, total, các trường code2. Các hàng là ba mốc P01 của báo cáo, "
         "tách khỏi 15 hồ sơ phát triển dùng so sánh nền tảng.")


def review(d):
    page(d,"Cách kiểm lại trước khi trình bày")
    p(d,"Từ gốc kho mã, mở reports/scale_study/scale-10m.json để xem từng ca. "
      "Bảng đọc nhanh nằm ở quality/scale_claims/extended_cases.csv. "
      "Tìm theo cột stage và position. Vị trí 1 trong CSV ứng với index 0 trong JSON.")
    sub(d,"Đối chiếu sổ gốc với hai bảng công bố")
    p(d,"Đặt tệp scale-10m.zip tải riêng ở gốc kho. Dùng Python 3.10 trở lên. "
      "Trong PowerShell, lưu dấu SHA-256 của ZIP vào biến rồi chạy lệnh dưới đây. "
      "Dấu này chỉ dành cho gói đủ cả ba mốc.")
    for line in (f"$h = '{ARCHIVE}'",
                 "python -B -S -X utf8 -m quality.scale_claims --archive scale-10m.zip "
                 "--compare reports/scale_study/scale-10m.json --extended-sha256 $h --check"):
        q = p(d,line)
        font(q.runs[0],10,color="17466A")
    p(d,f"Lệnh phải trả mã 0, xác nhận cả hai bảng khớp và đếm đúng {f(CAMPAIGN['members'])} tệp, "
      f"{f(CAMPAIGN['records'])} bản ghi và 30 ca đạt chỉ tiêu chính. "
      "Bộ kiểm chỉ đọc sổ, không chạy lại bộ giải.")
    sub(d,"Những gì cần có để kết luận mạnh hơn")
    tab(d,"Giới hạn của hồ sơ và cách xử lý",["Câu hỏi","Cần thêm gì?"],
        [["Mỗi khách có thật sự đủ điều kiện?",
          "Tái tạo đề xuất để đối chiếu mã khách, sự đồng ý, kênh và chi phí từng lựa chọn."],
         ["Có đáng đổi quy tắc phân bổ?",
          "Ước lượng chi phí tính toán, chi phí ứng vốn và lợi ích tăng thêm sau khi thực hiện."],
         ["Có thể cam kết giờ hoàn tất?",
          "Đo lặp toàn quy trình trên máy đích, gồm cả phục hồi, kiểm độc lập và bàn giao."]],
        [2.36,4.14],right=())
    p(d,"Gói ZIP lưu chỉ số đề xuất và sổ tổng hợp. Hai chỉ số khác nhau vẫn có thể thuộc cùng một "
      "khách. Muốn kiểm điểm này độc lập, cần tái tạo quan hệ giữa khách và từng đề xuất.")
    p(d,"Dừng phát hành lịch nếu sai mã hồ sơ, trùng khách, vượt một trần bắt buộc hoặc chứng thư "
      "không đối chiếu được. Nếu lịch mới không qua kiểm, chỉ xem xét lịch gốc khi chính lịch đó "
      "đã qua đủ kiểm tra cho cùng hợp đồng.")
    note(d,"Nguồn quality/scale_claims và reports/scale_study, hai biên bản 10m-status.json, "
         "10m-independent.json. Bản đồ nguồn theo trang, phép tính và hướng dẫn dựng lại nằm cạnh báo cáo.")


PAGES = (opening,limits,manual,method,inference,headline,exceptions,negotiation,
         ten_million,runtime,reproducibility,review)
