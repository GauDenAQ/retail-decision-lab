"""Produce the P01 Word report from the checked scheduling evidence."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from docx import Document
from docx.shared import Pt
from lxml import etree
from openpyxl import load_workbook
from reports.dispatch.word.layout import (DISCLAIMER, template, paragraph as p, caption, chart,
                                          clean, font, page, sub, table, num, require)
from .evidence import examples, exchange, g, modes, panels, rows, samples, stats, titles, versions

OUT=Path(__file__).with_name("Scheduling_Review.docx")


def integer(v):
    return num(int(v),0)


def figures():
    times=stats["sensitivity"]
    return {
        1: ("Số đề đạt điểm tối ưu theo từng phiên bản",
            "quality/scheduling_release/comparison.csv, score_v0…score_v3 so với exact_score.",
            list(versions), ["Chiến dịch (30 đề)","Dựng tay (33 đề)"],
            [[panels[k]["hits"][v] for v in versions] for k in ("campaign","constructed")],
            0,40,10,"0"),
        2: ("Thời gian tạo và kiểm chứng thư theo nhóm lịch, mili giây",
            "research/certificate_engine/followup/timings.json, proof_s + verify_s, chia theo chuẩn.",
            ["4 lịch còn mở ở chuẩn","56 lịch còn lại"],["Chuẩn","Kiểm giá trước rồi tìm"],
            [[round(times[k][v+"_s"]*1000) for k in ("open","previously_closed")]
             for v in ("ordinary","screen30")],0,100000,25000,"0")}


def intro(d):
    d.add_paragraph("P01. Khi nào cần lập lại lịch liên hệ?",style="Title")
    p(d,"Một chiến dịch đã có lịch nhưng chưa liên hệ ai. Quỹ có thể giảm, một nhân viên có thể "
      "vắng hoặc một số mã khách bị chặn. Người phụ trách cần biết lịch nào còn hợp lệ, "
      "đổi lịch được thêm bao nhiêu và liệu có đáng tìm tiếp.")
    sub(d,"Khi nào nên dành thêm thời gian để tìm lịch?")
    p(d,"Trong bài đổi một lấy hai, giảm quỹ 1% khiến cặp tin nhắn tốt nhất vượt quỹ. Điểm tối ưu "
      "giảm 4.874.999 đồng. Ở một đề khác, cho phép tìm thêm 5 giây chỉ giúp xác nhận rằng "
      "lịch đang có đã tốt nhất. Điểm giữ nguyên.")
    caption(d,"Xem phép tính ở trang 3–4. Mọi điểm trong báo cáo là đồng dự báo ròng cho 30 ngày. "
            "Quỹ là hạn mức giữ chỗ. Thời gian tìm kiếm tính bằng giây.")
    p(d,"Cận trên là mức mà mọi lịch hợp lệ đều không thể vượt qua. Khi lịch tốt nhất đã tìm được "
      "chạm cận, ta có thể dừng. Nếu còn khoảng cách, cần cân nhắc mức cải thiện tối đa đó "
      "có đáng với thời gian tìm thêm hay không.")
    sub(d,"Ba hồ sơ có thể mở lại")
    table(d,["Mẫu thực hành","Mã mẫu","Điểm tốt nhất\nđã tìm được","Cận trên\nlúc chạy","Mã thoát"],
          [[title,k,integer(examples[k]["score"]),integer(examples[k]["upper"]),examples[k]["code"]]
           for k,title in titles.items()],[1.95,1.0,1.32,1.30,.93],{2,3,4},"Ba mẫu ở thời điểm lập lịch",size=11)
    caption(d,"Nguồn scheduling_app/examples, tệp summary.json của từng mẫu, mục decision. "
            "Giao diện docs/scheduling dùng lại ba mẫu này. Mã 3 ở mẫu open nghĩa là còn khoảng hở.")
    sub(d,"Có nên thay bộ lập lịch mặc định?")
    p(d,"Đề xuất giữ phiên bản gốc v0 cho luồng mô phỏng. Trên 30 đề chiến dịch, v3 chỉ hơn v0 "
      "đúng 1 đồng ở hai đề và hòa ở 28 đề. Phiên bản v2 đã đạt cả hai mức tăng này. "
      "V3 hữu ích hơn khi kiểm tra những đề cố ý tạo ra cạnh tranh về tài nguyên.")
    p(d,"Trang 5–7 tách chất lượng lịch khỏi chất lượng chứng minh và chi phí thời gian. "
      "Trang 8 có lệnh chạy thử. Các phép đo dùng dữ liệu phát triển giả lập, chưa kiểm chứng "
      "hiệu quả sau liên hệ và không thực hiện giao dịch.")
    caption(d,"Nguồn quality/scheduling_release/comparison.csv, nhóm campaign. "
            "Ba hồ sơ thực hành ở trên nằm ngoài phép so bốn phiên bản.")


def changes(d):
    page(d,"Tính phí từ lịch cũ khi ca trực thiếu người")
    x=samples["combined"]["summary"]
    ctx=x["context"]
    v=x["methods"]["v0"]
    p(d,"Mẫu combined có 80 mã khách. Một trong bốn nhân viên vắng, quỹ giảm từ 132.000 "
      "xuống 105.600 đồng. Bốn mã bị chặn, trong đó ba mã có lịch cũ. Mã thứ tư vốn ở ngoài "
      "lịch nên không có việc nào phải bỏ. Dữ liệu không cho biết nguyên nhân chặn.")
    p(d,"Mỗi khách được nhận tối đa một đề xuất. Điện thoại, tin nhắn và ứng dụng có hạn mức riêng. "
      "Mỗi cuộc gọi cần một người đúng vùng, đủ kỹ năng và còn đủ phút. Bài toán phân bổ công việc "
      "trong kỳ, chưa ấn định giờ gọi cụ thể.")
    sub(d,"Vì sao lịch tăng từ 18 lên 19 khách?")
    ch=v["changes"]
    table(d,["Nhóm khách","Lịch cũ","Lịch mới","Phí (đồng)"],[
        ["Giữ cả đề xuất và người",ch["kept"],ch["kept"],0],
        ["Đổi đề xuất",ch["changed"],ch["changed"],integer(v["penalty"])],
        ["Bị chặn trong lịch cũ",ch["withdrawn"],0,0],
        ["Bổ sung vào lịch",0,ch["added"],0],
        ["Tổng",ctx["prior_contacts"],v["contacts"],integer(v["penalty"])]],
        [3.23,1.02,1.04,1.21],{1,2,3},"Đối chiếu lịch trước và sau biến động",padding=72)
    caption(d,"Nguồn scheduling_app/examples/combined/summary.json, context và methods.v0.changes. "
            "Cột phí chỉ tính chi phí thay lịch.")
    p(d,"Với mỗi khách cũ còn đủ điều kiện, chỉ tính một khoản theo thứ tự ưu tiên "
      "hủy 600 đồng, đổi đề xuất 200 đồng, đổi người 50 đồng. Mã bị chặn phải loại và được miễn phí hủy.")
    p(d,f"Lịch mới có 6 tin nhắn và 13 lượt qua ứng dụng, không cần gọi. Tổng giữ chỗ "
      f"{integer(v['reserve'])} đồng, còn dư {ctx['budget']-v['reserve']} đồng. Giá trị ròng trước phí đổi "
      f"lịch đã trừ chi phí của từng đề xuất. Trừ tiền giữ chỗ lần nữa sẽ làm sai điểm.")
    caption(d,"Điểm sau phí = 133.579 − 2 × 200 = 133.179 đồng.",lead=True,size=12)
    sub(d,"Vì sao có thể giữ v0 dù cận của nó còn cao?")
    p(d,"Cả ba cách cùng đạt 133.179. Cận của v0 là 133.987, nhưng hai cách còn lại chứng minh "
      "được cận 133.179 trên chính đề này. Khi hòa điểm, ứng dụng ưu tiên v0, sau đó đến v3 "
      "rồi phương án kiểm giá. Chọn v0 ở đây vẫn có nghĩa là đã sửa lịch cũ.")
    p(d,"Nếu hạ quỹ xuống 0 trên cùng mẫu, không còn đề xuất nào vừa quỹ. Lịch trống vẫn chịu "
      "15 khoản hủy vì ba mã bị chặn được miễn. Điểm khi đó là −9.000 đồng.")
    caption(d,"Nguồn quality/scheduling_cli_review/evidence.json, generated.zero_cash và "
            "dispatch/CONTRACT.md, mục Tối ưu và đầu ra. Đối chiếu decision.tied và "
            "decision.bound_sources trong mẫu combined.")


def budget(d):
    page(d,"Giảm 1% quỹ khác gì giảm 1% lượt liên hệ?")
    p(d,"Ở mẫu exchange, hạt 13601, có 999 tin nhắn và một cuộc gọi riêng. Quỹ 101 triệu đồng "
      "đủ cho tối đa hai tin vì mỗi tin cần ít nhất 50 triệu. Cuộc gọi dùng 12 phút, "
      "không giữ chỗ và thêm 1 đồng dự báo. Lịch cũ trống nên không có phí đổi.")
    sub(d,"Chọn tin có điểm cao nhất trước sẽ bỏ lỡ một cặp")
    table(d,["Phương án","Giữ chỗ (đồng)","Điểm (đồng)"],[
         [name,integer(offer["reserve"]),integer(offer["gain"])] for name,offer in
         zip(("Tin A, điểm cao nhất","Tin B, tốt nhất ở mức 51 triệu","Tin C, ít giữ chỗ nhất","Cuộc gọi riêng"),
             [samples["exchange"]["problem"]["offers"][i] for i in (0,1,998,999)])],
          [3.21,1.72,1.57],{1,2},"Các lựa chọn quyết định trong exchange",padding=72)
    caption(d,"Nguồn scheduling_app/examples/exchange/result.json, payload.source.offers. "
            "A, B, C tương ứng các chỉ số 0, 1 và 998. Cuộc gọi có chỉ số 999.")
    p(d,"Chọn A còn 49 triệu, không đủ thêm tin nào. Hai tin 51 triệu cũng vượt quỹ. "
      "Mọi cặp vừa quỹ phải có C vì chỉ một tin cần 50 triệu. Trong các tin còn lại, B có điểm cao nhất "
      "mà vẫn ghép được với C. V0 chọn A và gọi, chỉ đạt 5.200.001.")
    caption(d,"Ghép B với C rồi gọi = 5.099.999 + 4.975.000 + 1 = 10.075.000 đồng.",lead=True,size=12)
    p(d,"Cả v3 và bước kiểm giá rồi tìm từ v0 đều tìm được cặp này. So với v0, lịch mới bỏ A, "
      "thêm B và C, giữ cuộc gọi. Ba khách có phương án khác, dù lịch chỉ dài thêm một dòng.")
    sub(d,"Giữ nguyên 1.000 mã, mỗi lần đổi một giới hạn")
    table(d,["Điều chỉnh","Quỹ (đồng)","Lượt gọi / tin","Lịch tốt nhất","Điểm (đồng)"],
          [[label,integer(b),f"{c} / {s}",plan,integer(value)] for (b,c,s,value),label,plan in
           zip(exchange,("Giữ nguyên","Quỹ còn 99%","Lượt còn 99%"),("B, C và gọi","A và gọi","B và C"))],
           [1.42,1.31,1.15,1.35,1.27],{1,2,4},"So quỹ và lượt trên cùng đầu vào",size=11,padding=76)
    caption(d,"Tính lại từ mẫu gốc bằng cách duyệt từng tin và từng cặp, rồi cộng cuộc gọi nếu còn lượt. "
            "Quy tắc làm tròn xuống ở scheduling_app/rules.py, hàm reconstruct.")
    p(d,"Ở mức quỹ 99%, cặp rẻ nhất vượt trần 1.010.000 đồng. Nếu chỉ giảm lượt, một suất gọi thành "
      "0 và 999 suất nhắn còn 989. Cặp tốt nhất vẫn vừa, điểm chỉ giảm 1 đồng. "
      "Đây là phản ví dụ dựng tay để thử thuật toán, không dùng để ước lượng doanh thu.")


def proof(d):
    page(d,"Thêm thời gian có làm lịch tốt hơn?")
    x=examples["open"]
    b=g["closed"]
    p(d,"Hạt 13603, kịch bản combined, có 1.000 mã khách. Sau biến động, quỹ còn 1.320.000 đồng "
      "và một người vắng. Trong 60 mã bị chặn có 24 mã từng nằm trong lịch. Hai lượt chạy dưới "
      "đây có cùng dấu đề, chỉ khác thời gian cho phép tìm tiếp sau khi kiểm giá.")
    sub(d,"Cùng điểm, khác mức chắc chắn")
    table(d,["Tìm thêm","Điểm","Cận chung","Còn cách cận","Mã thoát"],
          [[str(e["recipe"]["seconds"])+" giây",integer(e["score"]),integer(e["upper"]),
           integer(e["gap"]),e["code"]] for e in (x,b)],[1.12,1.27,1.54,1.51,1.06],{1,2,3,4},
          "Hai mức thời gian mềm trên cùng đề",size=11.5)
    caption(d,"Đơn vị tiền là đồng. Nguồn quality/scheduling_cli_review/evidence.json, "
            "examples.open và generated.closed. Cả hai lượt đều chọn v0.")
    p(d,"Đặt 0 giây vẫn chạy v0, v3 và kiểm giá. Mẫu open trả mã 3 khi khoảng còn mở từ "
      "1.400.954 đến 1.401.095. Lịch tốt hơn, nếu có, chỉ tăng được tối đa 141 đồng. "
      "Không thể tính 141 đồng là khoản đã mất.")
    p(d,"Đặt 5 giây cho phép tìm dự phòng. Lần chạy đã lưu dùng cây chứng minh để hạ cận "
      "xuống đúng điểm hiện có. Mã chuyển thành 0. Đây là thời hạn mềm của một bước, "
      "không có nghĩa chương trình đã tiêu hết 5 giây hay sẽ luôn chạy xong trong 5 giây.")
    p(d,"Kiểm điểm cũng cho thấy hai lần chạy cùng kết quả. So với lịch trước biến động, có "
      "10 khách đổi đề xuất và một lượt hủy có tính phí. Trừ 2.600 đồng khỏi 1.403.554 "
      "được 1.400.954 đồng. Các mã bị chặn không phát sinh phí.")
    caption(d,"Nguồn scheduling_app/examples/open/summary.json, methods.v0 và context. "
            "Xem generated.closed trong bảng đối chiếu ở trên để kiểm phí lần chạy thứ hai.")
    sub(d,"Có thể tăng thêm dù chỉ một đồng?")
    p(d,"Điểm nguyên nên chỉ cần loại mọi lịch đạt ít nhất 1.400.955. Bộ kiểm riêng xét "
      "lần lượt từng khách còn quyền liên hệ. Nếu hai lịch dở dang còn cùng tài nguyên ở cùng "
      "bước, chỉ cần giữ lịch có điểm cao hơn. Mọi cách nối tiếp đều có thể dùng cho cả hai.")
    q=x["posthoc"]
    p(d,f"Phép quy hoạch động này xét {integer(q['work'])} cặp trạng thái và lựa chọn, nhiều nhất "
      f"{integer(q['peak_states'])} trạng thái ở một bước. Không lịch nào qua được ngưỡng. "
      "Kết luận hậu kiểm xác nhận lịch được chọn trong hồ sơ open đã tối ưu. Mã 3 ban đầu vẫn giữ nguyên.")
    caption(d,"Nguồn quality/scheduling_cli_review/audit.py, hàm exclude_increment và "
            "evidence.json, examples.open.posthoc. Trang 6 minh họa cách tính cận bằng tay.")



def comparison(d):
    page(d,"V3 giúp ích trên loại đề nào?")
    p(d,"Năm hạt 7501–7505, ba cỡ 80, 1.000, 10.000 khách và hai thời điểm tạo 30 đề chiến dịch. "
      "Sau biến động, các cách cùng dùng lịch v0 đầu kỳ, còn 80% quỹ, vắng một người và chặn "
      "6% số mã, lấy phần nguyên. Đây là các đề liên quan với nhau, không phải 30 mẫu độc lập.")
    p(d,"Nhóm thứ hai gồm 33 đề cố ý gây khó, chẳng hạn nhiều đề xuất cùng tranh quỹ. "
      "Mỗi cột dưới đây đếm số lịch đạt mức tối ưu đã biết sau toàn bộ phép kiểm.")
    sub(d,"Số đề đạt mức tối ưu trong từng nhóm")
    chart(d,figures,1,height=2.16)
    caption(d,"Nguồn quality/scheduling_release/comparison.csv, so score_v0 đến score_v3 với exact_score. "
            "V1 được khôi phục từ hồ sơ v2 trên cùng đề. Hai nhóm có mẫu số khác nhau.")
    sub(d,"Tổng thời gian lập lịch của từng nhóm, tính bằng giây")
    table(d,["Nhóm đề","v0","v1","v2","v3"],
          [[label,*[num(panels[k]["seconds"][v],3) if v!="v1" else "Không đo riêng" for v in versions]]
           for label,k in (("Chiến dịch","campaign"),("Dựng tay","constructed"))],
           [1.8,1,1.68,1.01,1.01],{1,2,3,4},"Tổng thời gian tạo lịch",size=11,padding=70)
    caption(d,"Nguồn cùng bảng, các cột seconds_v0, seconds_v2, seconds_v3. Thời gian v3 đã gồm "
            "lần gọi v2 bên trong. Không tính sinh đề và kiểm ngoài.")
    p(d,"V0 tìm một lịch khả thi và tính cận theo giá tài nguyên. V1 gom nhóm lựa chọn. Khi chưa chứng minh được tối ưu, v2 so lại với v0 và giữ mức điểm cao hơn. "
      "V3 còn tách các nhóm không tranh nhau hạn mức. Trên 30 đề chiến dịch, v3 hòa điểm v2 "
      "và chậm hơn ở từng đề. Trên 33 đề dựng tay, v3 hơn v2 ở 21 đề, hòa 12 đề.")
    p(d,"Ở đề phone, chỉ một cuộc gọi độc lập đã khiến v2 bỏ qua cách giải chuyên cho tin nhắn. "
      "V3 tách cuộc gọi khỏi 601 tin nhắn và tìm lại cặp tốt nhất. Đề này có 602 mã, khác "
      "mẫu exchange ở trang 3 dù cùng cơ chế.")
    caption(d,"Nguồn dòng dữ liệu 32 và mô tả cách tách nhóm. "
            "Xem research/portfolio_components/README.md.")


def bounds(d):
    page(d,"Khi nào có thể tuyên bố lịch tối ưu?")
    p(d,"Điểm một lịch hợp lệ là cận dưới của mức tốt nhất. Để có cận trên, ta gán giá "
      "không âm cho từng tài nguyên, trừ giá phần dùng khi xét riêng từng khách, rồi cộng lại "
      "giá của toàn bộ hạn mức. Lịch hợp lệ dùng không quá hạn mức nên tổng này không thể "
      "thấp hơn điểm của lịch nếu mỗi khách được chọn phương án tốt nhất riêng.")
    sub(d,"Chứng minh bằng tay với một suất gọi")
    p(d,"Hai khách, một suất nhắn, một suất gọi và quỹ 5.000 đồng. Khách 0 có lịch gọi trị giá "
      "4.800. Đổi sang tin nhắn được 3.100, mất phí 200. Khách 1 có thể nhận cuộc gọi trị giá "
      "5.000. Nhắn cho khách 0 và gọi khách 1 chỉ giữ chỗ 3.700, đạt 7.900 đồng.")
    p(d,"Đặt giá một suất gọi là 1.900, các giá khác bằng 0. Với khách 0, gọi còn 2.900, "
      "nhắn sau phí cũng còn 2.900. Với khách 1, gọi còn 3.100. Cộng lại giá của một suất "
      "gọi, cận trên là 2.900 + 3.100 + 1.900 = 7.900. Lịch vừa tìm đã chạm cận.")
    caption(d,"Nguồn dispatch/ALGORITHM.md và research/certificate_engine/example/problem.json. "
            "Giá 1.900 là cách dựng cận, không phải phí thu thêm.")
    p(d,"Cận có thể lỏng nếu chọn giá khác. Đặt mọi giá bằng 0, mỗi khách đều có điểm cao nhất ở kênh gọi. Tổng "
      "điểm riêng lên tới 9.800. Đó vẫn là cận trên hợp lệ dù không thể gọi cả hai.")
    sub(d,"61 lịch đạt tối ưu nhưng chỉ 47 có chứng minh lúc đo")
    p(d,"Cả 63 lịch v3 đều mang nhãn FEASIBLE theo cận giá công khai. Cận phụ xác nhận 25 lịch "
      "nhờ v2 và 22 lịch nhờ kiểm thêm. Trong 16 lịch còn mở, hậu kiểm xác nhận 14 lịch "
      "đã đạt tối ưu và tìm cách cải thiện hai lịch sau.")
    table(d,["Hạt và thời điểm","Điểm v3","Cận v3","Tối ưu","Số khách đổi"],
          [[label,*[integer(r[k]) for k in ("score_v3","upper_v3","exact_score","changed_clients")]]
           for label,r in zip(("7502 sau biến động","7504 đầu kỳ"),(rows[23],rows[26]))],
          [1.77,1.17,1.17,1.17,1.22],{1,2,3,4},"Điểm tăng hai đồng trên mỗi đề",size=11,padding=74)
    caption(d,"Đồng dự báo. Nguồn quality/scheduling_release/comparison.csv, dòng dữ liệu 24 và 27, "
            "cùng cỡ 10.000 khách. Cột cuối so lịch tìm lại với v3.")
    p(d,"Mỗi lịch mới chỉ tăng 2 đồng. Sáu và bảy là số khách thay đổi trong lời giải đã tìm, "
      "chưa chắc là số ít nhất. Cần cân nhắc chi phí xáo trộn chưa tính trước khi đổi lịch.")


def timings(d):
    page(d,"Bốn lịch làm thay đổi kết luận về tốc độ")
    p(d,"Mỗi đề chiến dịch có hai lịch nộp, v0 và v3. Nhóm nghiên cứu đo lại bốn cách tạo và "
      "kiểm chứng thư trên cùng 60 lịch, tổng cộng 240 lượt. Phép đo này loại thời gian lập lịch. "
      "Bước kiểm giá trước được đề xuất sau khi đã biết các ca khó.")
    table(d,["Cách kiểm","Khép cận","Có lịch tốt hơn","Tổng giây"],
          [[label,str(t["certified"])+"/60",t["beaten"],num(t["total_s"],3)]
           for label,t in zip(("Chuẩn, tìm 30 giây","Chỉ kiểm trước","Kiểm trước, tìm 1 giây",
                              "Kiểm trước, tìm 30 giây"),[stats["methods"][k] for k in modes])],
          [2.75,1.08,1.4,1.27],{1,2,3},"Bốn chế độ chứng nhận",size=11,padding=65)
    caption(d,"Nguồn research/certificate_engine/followup/timings.json, tổng proof_s và verify_s. "
            "Sáu lần tìm được lịch tốt hơn ứng với bốn đề khác nhau. Mốc tìm kiếm là giới hạn mềm.")
    sub(d,"Thời gian theo nhóm lịch, tính bằng mili giây")
    chart(d,figures,2,height=2.12)
    caption(d,"Nguồn quality/certificate_review/review.json, followup.sensitivity. Hai cách cùng cho phép tìm 30 giây. Nhóm bốn lịch là v0 và v3 trên hai đề 10.000 khách đầu kỳ, hạt 7501 và 7503.")
    h=stats["sensitivity"]
    p(d,f"Trên 60 lịch, tổng thời gian giảm {num(h['all']['saved_s'],3)} giây. Riêng bốn lịch "
      f"được tách ra sau khi đo đã tiết kiệm {num(h['open']['saved_s'],3)} giây. Trên 56 lịch còn lại, "
      f"tổng thời gian tăng {num(-h['previously_closed']['saved_s'],3)} giây. Các hiệu tính trước khi làm tròn.")
    p(d,"Trên bốn lịch riêng, tổng giảm từ 77,201 còn 2,280 giây. Trên phần còn lại, tổng tăng "
      "từ 37,924 lên 38,079 giây. Việc tách nhóm giải thích số đo sau khi đã biết kết quả.")
    p(d,"Chỉ 8 trong 20 lịch cỡ lớn nhanh hơn. Để quyết định có bật kiểm trước mặc định hay không, "
      "cần chọn tiêu chí trước, rồi đo trên các đề mới. Không dùng bốn lịch đã biết để cam kết tốc độ.")


def commands(d):
    page(d,"Chạy thử và tự bảo vệ kết luận")
    p(d,"Từ thư mục gốc dự án, dùng PowerShell và Python 3.10 đã cài các gói trong requirements.lock. "
      "Mỗi lệnh run cần một thư mục đích chưa tồn tại. Đọc lệnh theo từng dòng.")
    sub(d,"Đổi quỹ rồi thử thay hạn mức kênh")
    lines=[
        "$a = '-B','-m','scheduling_app','run','--profile','small'",
        "$e = '--scenario','exchange','--seed','13601'",
        "python @a @e --out runs/ex100",
        "python @a @e --budget-pct 99 --out runs/ex99",
        "python @a @e --capacity-pct 99 --out runs/ch99"]
    code(d,lines)
    p(d,"Mở summary.json trong từng thư mục. So context.budget, context.capacity và "
      "decision.score với bảng trang 3. Trong giao diện docs/scheduling/index.html, chọn "
      "Đổi một lấy hai và so v0 với v3. Ba hồ sơ có sẵn dùng lại dữ liệu dòng lệnh.")
    sub(d,"Giữ nguyên đề, chỉ đổi thời gian tìm thêm")
    code(d,["python @a --seed 13603 --seconds 0 --out runs/t0",
            "python @a --seed 13603 --seconds 5 --out runs/t5",
            "python -B -S -m scheduling_app verify --input runs/t0/result.json --bundle"])
    p(d,"Đối chiếu problem_sha256, điểm và cận. Lệnh kiểm cuối dự kiến trả 3 trên mẫu còn mở. "
      "Mã 4 báo hồ sơ sai hoặc thiếu, phải dừng. Để kiểm thêm nguồn tạo đề, bỏ -S và thêm "
      "--rebuild. Thời hạn mềm có thể làm lần chạy mới khác hồ sơ đã lưu.")
    caption(d,"Nguồn scheduling_app/README.md, mục Mã kết thúc và Ba bài thực hành. "
            "Lệnh kiểm ba mẫu có sẵn là python -B -S -m quality.scheduling_cli_review --check")
    p(d,"Giao diện có thể hiển thị ngay ba hồ sơ đóng gói. Khi thay thông số, dùng nút Sao chép "
      "hai lệnh để tạo và kiểm hồ sơ mới bằng Python. Thay con số trên màn hình chưa tạo ra "
      "một chứng minh mới.")
    sub(d,"Hai câu hỏi khi trình bày dự án")
    p(d,"Vì sao không chọn v3 chỉ vì đạt 61/63? Hai nhóm đề có mục đích khác nhau. Hãy so "
      "điểm với v2 trên nhóm chiến dịch trước, sau đó dùng exchange để giải thích điểm yếu "
      "mà v3 khắc phục.")
    p(d,"Chứng minh được điều gì? Lịch đạt điểm tốt nhất trong mô hình khi điểm bằng cận đã "
      "kiểm. Điều đó chưa cho biết phản hồi của khách, lợi nhuận thực hay số thay đổi ít nhất.")


def code(d,lines):
    para=p(d,"\n".join(lines))
    font(para.runs[0],10.5,color="17466A")
    para.runs[0].font.name="Consolas"
    para.paragraph_format.line_spacing=1.12
    para.paragraph_format.space_after=Pt(7)


def compose():
    doc=template()
    doc.core_properties.title="P01. Khi nào cần lập lại lịch liên hệ?"
    doc.core_properties.subject="Quỹ, lịch khả thi và chứng minh giá trị tối ưu"
    doc.sections[0].footer.paragraphs[0].runs[0].text="Retail Decision Lab      /      Lập lại lịch P01      /      Trang "
    for fun in (intro,changes,budget,proof,comparison,bounds,timings,commands):
        fun(doc)
    for part in doc.part.package.parts:
        name=str(part.partname)
        if name=="/docProps/app.xml":
            root=etree.fromstring(part.blob)
            root.clear()
            etree.SubElement(root,etree.QName(etree.QName(root).namespace,"Pages")).text="8"
            part._blob=etree.tostring(root,encoding="utf-8")
        if name.startswith("/word/charts/chart"):
            root=etree.fromstring(part.blob)
            for grid in root.findall(".//{*}majorGridlines"):
                grid.getparent().remove(grid)
            part._blob=etree.tostring(root,encoding="utf-8")
        if name.startswith("/word/embeddings/"):
            book=load_workbook(BytesIO(part.blob))
            book.active["A1"].value="Bộ lập lịch" if "chart1" in name else "Nhóm lịch"
            tmp=BytesIO()
            book.save(tmp)
            part._blob=clean(tmp)
    output=BytesIO()
    doc.save(output)
    return clean(output)



def inspect_package(data):
    with ZipFile(BytesIO(data)) as z:
        require(z.testzip() is None,"ZIP")
        for path in z.namelist():
            if path.endswith((".xml",".rels")):
                payload=z.read(path)
                require(b'External"' not in payload and b"file://" not in payload and b":\\" not in payload,
                        "Local or remote path "+path)
        for j,(title,src,labels,names,vectors,*_) in figures().items():
            blob=z.read(f"word/embeddings/chart{j}.xlsx")
            chart_xml=etree.fromstring(z.read(f"word/charts/chart{j}.xml"))
            relation=etree.fromstring(z.read(f"word/charts/_rels/chart{j}.xml.rels"))
            require(relation[0].get("Target")==f"../embeddings/chart{j}.xlsx" and
                    relation[0].get("Id")==chart_xml.find("{*}externalData").get(
                        "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"),src)
            sheet=load_workbook(BytesIO(blob))["Data"]
            n=len(labels)
            require([sheet.cell(i,1).value for i in range(2,n+2)]==labels,src)
            require([sheet.cell(i,1).value for i in range(n+3,n+6)]==[title,src,DISCLAIMER],title)
            series=chart_xml.findall(".//{*}ser")
            require(len(series)==2,title)
            for i,ser in enumerate(series):
                col="BC"[i]
                paths=[x.text for x in ser.findall(".//{*}f")]
                require(paths==[f"Data!${col}$1",f"Data!$A$2:$A${n+1}",f"Data!${col}$2:${col}${n+1}"],src)
                require(sheet.cell(1,i+2).value==names[i],src)
                require([x.text for x in ser.findall(".//{*}cat//{*}pt/{*}v")]==labels,src)
                require([float(x.text) for x in ser.findall(".//{*}val//{*}pt/{*}v")]==vectors[i] and
                        [sheet.cell(k,i+2).value for k in range(2,n+2)]==vectors[i],src)
            with ZipFile(BytesIO(blob)) as inner:
                private(inner)
        private(z)
    doc=Document(BytesIO(data))
    require(len(doc.tables)==8 and doc.sections[0].header.paragraphs[0].text==DISCLAIMER, "Structure")
    require(len(doc.inline_shapes)==2 and sum(p.style.name=="Heading 1" for p in doc.paragraphs)==7,"Pages")
    text="\n".join(par.text for par in doc.paragraphs)+"\n"+"\n".join(
        c.text for t in doc.tables for row in t.rows for c in row.cells)
    for value in ("4.874.999","1.400.954","1.401.095","133.179","7.900","10.074.999","5.200.001",
                  "14.611.133","16.620.574","74,766","74,921","0,155","--budget-pct 99","--seconds 5"):
        require(value in text,value)


def private(z):
    root=etree.fromstring(z.read("docProps/core.xml"))
    require(not root.findtext("{*}creator") and not root.findtext("{*}lastModifiedBy"),"Metadata")


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true",help="Read-only comparison against the shipped package")
    args=cli.parse_args()
    raw=compose()
    require(not OUT.is_symlink(),"Output location")
    if args.check:
        with ZipFile(BytesIO(raw)) as built, ZipFile(OUT) as prev:
            for name in ("word/document.xml","word/header1.xml","word/footer1.xml",
                         "word/charts/chart1.xml","word/charts/chart2.xml"):
                require(prev.read(name)==built.read(name),name)
        raw=OUT.read_bytes()
    inspect_package(raw)
    if not args.check:
        OUT.write_bytes(raw)
    print(DISCLAIMER)
    print(OUT.name,sha256(raw).hexdigest())


if __name__=="__main__":
    main()
