"""Build the P13 portfolio report and its evidence map from the repository root."""
import argparse
import json
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from openpyxl import load_workbook
from reports.dispatch.word.layout import template, paragraph as p, page, sub, table, chart, caption, clean
from .evidence import (HERE, ROOT, NOTICE, R,Q,E,V, S,LABEL,N, X,Y,Z,W, OLD,MENU,JOINT,
                       raw,s,diag,review,prior,ranking,top,case,machine,net,h,q,days,card,
                       passes,avg,diff,score,possible,bound,fingerprint,need)

OUT=HERE/"Refill_Review.docx"
MAP=HERE/"manifest.json"
B="reversal"
T=review["panel_totals"]
L=[(0,4),(4,7),(7,10),(10,14)]


def f(x,d=2,sign=False):
    v=Decimal(str(x)).quantize(Decimal(1).scaleb(-d),rounding=ROUND_HALF_UP)
    return ("+" if sign and v>0 else "")+format(v,f",.{d}f").translate(str.maketrans(",.-", ".,−"))


def n(x):
    return f(x,0)


def delta(x,d=2):
    return f(x,d,True)


def pct(x,d=3):
    return f(100*x,d)+"%"


def tab(d,heads,values,widths,title,right=None):
    table(d,heads,values,widths,set(range(1,len(widths))) if right is None else right,
          title,size=11.5,padding=80)


def figures():
    return {
        1:("Máy 65, số bó theo ngày trong tuần thứ hai, kỳ 1 khi cầu bật tăng",
           "quality/contingent_review/case.py, history, ngày 7–13",
           [str(r["day"]) for r in machine[7:]],["Yêu cầu","Đã giao"],
           [[r[key] for r in machine[7:]] for key in ("requested","served")],0,18,3,"0"),
        2:("Số kỳ đạt ít nhất 98% lượng yêu cầu trên toàn mạng trong 32 kỳ phát triển",
           "research/contingent_refill/summary.json, all32.scenes.*.scores.*.attained",
           list(LABEL),["Bỏ cả hai","Lịch chính"],[[passes(k,m) for k in S] for m in (X,W)],0,36,6,"0")
    }


def opening(d):
    d.add_paragraph("Tiếp quỹ ATM khi cầu đổi chiều",style="Title")
    p(d,f"Ở kỳ đầu tiên khi cầu bật tăng, mạng phục vụ {pct(net['fill_rate'])} lượng yêu cầu. "
      f"Máy {case['machine']} chỉ phục vụ {pct(case['fill'])}. Nếu chỉ nhìn tỷ lệ toàn mạng, "
      "người điều phối sẽ bỏ qua tình trạng thiếu tiền ở máy này.")
    sub(d,"Khuyến nghị giữ lịch mới ở mức diễn tập")
    p(d,"Lịch chính tính đến giá trị tiền còn lại sau bốn ngày và chuẩn bị cho hai hướng cầu vào đầu tuần sau. "
      "So với cùng cách lập lịch khi bỏ cả hai thay đổi, lịch chính giúp thêm một số kỳ đạt mục tiêu, "
      "đồng thời tăng chi phí ở cả ba hướng.")
    tab(d,["Hướng cầu","Bỏ cả hai","Lịch chính","Thêm kỳ đạt","Chi thêm"],
        [[label,f"{passes(k,X)}/{N}",f"{passes(k)}/{N}",delta(T[k]["gained"],0),delta(diff(k))]
         for k,label in zip(S,LABEL)],[1.49,1.13,1.12,1.36,1.4],"Số kỳ đạt và chi phí tăng bình quân")
    caption(d,"Nguồn quality/contingent_review/findings.json, panel_totals. Chi thêm lấy lịch chính trừ lịch bỏ cả hai. "
            "Đơn vị tiền trong báo cáo là nghìn đồng cho toàn mạng 180 máy trong 14 ngày, trừ khi ghi khác. "
            "Bảng lấy trung bình chi phí trên cả 32 kỳ, gồm cả kỳ trượt.")
    sub(d,"Ba ngưỡng trả lời ba câu hỏi khác nhau")
    p(d,"Một kỳ đạt khi mạng giao ít nhất 98% tổng số bó được yêu cầu. Muốn đi tiếp, lịch phải đạt ít nhất "
      "29/32 kỳ ở từng hướng và tuân thủ mọi ràng buộc. Không lịch nào trong 23 lịch qua ngưỡng này.")
    p(d,f"Ở hướng bật tăng, cả {passes(B)} kỳ đạt của lịch chính đều có máy dưới 90%. "
      "Ngưỡng 90% từng máy giúp phát hiện điểm yếu. Nó không quyết định kỳ đạt hay trượt.")
    p(d,"Để rà quyết định, xem sổ máy ở trang 2 và thời điểm chốt ở trang 3. Trang 4–6 tách tác động từng thay đổi. "
      "Trang 7–9 đối chiếu chi phí và rủi ro, còn trang 10–12 giải thích các ca trượt và hướng thử tiếp.")
    caption(d,"Nguồn research/contingent_refill/PILOT.md và quality/contingent_review/case.py. "
            "Mẫu phát triển đã dùng để chỉnh thiết kế. Chưa có xác nhận ngoài mẫu.")


def atm(d):
    page(d,"Máy 65 cạn tiền trong hai ngày cuối")
    p(d,f"Kỳ 1, cầu bật tăng. Mạng giao {n(net['served_bundles'])} trên {n(net['demand_bundles'])} bó. "
      f"Mức thiếu tối đa để đạt 98% là {net['demand_bundles']//50} bó, mạng thiếu "
      f"{net['demand_bundles']-net['served_bundles']} bó. Riêng máy 65 thiếu {case['requested']-case['served']} bó.")
    caption(d,"Số bó yêu cầu và số bó đã giao tại máy 65 theo ngày",lead=True,size=12)
    chart(d,figures,1,height=2.03)
    caption(d,"Nguồn quality/contingent_review/case.py, history. Một bó quy ước bằng 5 triệu đồng. "
            "Cột yêu cầu chỉ có khi chấm mô phỏng. Ngày bắt đầu từ 0.")
    tab(d,["Ngày","Tồn đầu","Nạp","Yêu cầu","Giao","Thiếu","Tồn cuối"],
        [[str(i) if j==i+1 else f"{i}–{j-1}",machine[i]["opening"],
          *[sum(x[key] for x in machine[i:j]) for key in ("loaded","requested","served","lost")],
          machine[j-1]["closing"]] for i,j in [(0,9),(9,10),(10,12),(12,13),(13,14)]],
        [.83,1,.78,1.08,.8,.89,1.12],"Sổ máy 65 theo đoạn")
    p(d,f"Đầu ngày 9 còn {machine[9]['opening']} bó. Chuyến duy nhất nâng tồn lên {machine[9]['target']} bó, "
      f"nên chỉ nạp {machine[9]['loaded']} bó. Cả kỳ giao {machine[0]['opening']} + {machine[9]['loaded']} "
      f"= {case['served']} bó trên tổng nhu cầu {case['requested']} bó, tức {pct(case['fill'])}.")
    p(d,"Tỷ lệ mạng là tổng số bó giao chia tổng số bó yêu cầu. Máy có ít yêu cầu đóng góp trọng số nhỏ. "
      "Tỷ lệ này không đo phần trăm máy đủ tiền hay phần trăm giao dịch thành công.")
    p(d,"Ngày 12, máy giao hết 2 bó. Nếu chỉ nhìn giao dịch, ta chỉ biết cầu ít nhất 2 bó. Ngày 13 không còn tiền để giao, "
      "nên số giao bằng 0 không cho biết có bao nhiêu yêu cầu.")


def timing(d):
    page(d,"Đến ngày nào mới được đổi lịch?")
    p(d,"Mỗi kỳ dùng chung hồ sơ ban đầu cho ba đường cầu. Đường gốc giữ mức 100%. Hai đường còn lại "
      "đều ở 40% trong tuần đầu. Từ ngày 7, một đường tăng lên 160%, đường kia vẫn ở 40%. "
      "Người lập lịch biết trước các khả năng này và ngày có thể đổi, nhưng chưa biết đường nào sẽ xảy ra.")
    tab(d,["Đầu ngày","Thông tin được dùng thêm","Chốt ngày","Chuyến còn","Đã đặt"],
        [[r["day"],info,f"{i}–{j-1}",r["remaining"],sum(card(1,B)["daily"]["visits"][i:j])]
         for r,(i,j),info in zip(h,L,["Lịch sử 42 ngày, tồn và sức chứa","Khả dụng và số giao ngày 0–3",
            "Thêm ngày 4–6","Thêm ngày 7–9"])],
        [1,2.36,1.05,1.29,.8],"Kỳ 1 khi cầu bật tăng",{0,3,4})
    caption(d,"Nguồn quality/contingent_review/case.py, decisions và sổ ngày kỳ 1 bật tăng. Chuyến còn là số suất "
            "trước khi chốt đoạn. Cột cuối đếm các chuyến đã chốt cho đoạn.")
    sub(d,"Một quyết định trước khi biết hướng")
    p(d,f"Kỳ 1, tín hiệu tuần đầu là {f(h[2]['signals'][0],4)}, dưới ngưỡng 0,75. Đầu ngày 7 còn "
      f"{h[2]['remaining']} suất. Cả hai hướng sau tuần thấp cùng chốt {h[2]['quota']} chuyến cho ngày 7–9, "
      "giống nhau cả máy, ngày và mức tồn đích. Không được hủy hoặc đổi chuyến giữa hai mốc.")
    p(d,f"Đầu ngày 10 còn {h[3]['remaining']} suất. Tín hiệu của ba ngày vừa qua là "
      f"{f(q[3]['signals'][-1],4)} nếu cầu vẫn thấp và {f(h[3]['signals'][-1],4)} nếu bật tăng. "
      f"Ngưỡng phân loại là 1. Hai lịch lúc này mới tách thành "
      f"{sum(card(1,'shift')['daily']['visits'][10:])} và {sum(card(1,B)['daily']['visits'][10:])} chuyến.")
    sub(d,"Đọc tín hiệu khi máy cạn tiền")
    p(d,"Tín hiệu ước lượng mức cầu so với dự báo theo thứ trong tuần từ 42 ngày lịch sử. "
      "Bỏ các ngày khuyết và tính tuần gần nhất hai lần. Giá trị dưới 1 gợi ý cầu thấp hơn dự báo.")
    p(d,"Khi máy còn tiền sau giao dịch, số giao cho biết lượng yêu cầu. Khi máy cạn, mô hình Poisson "
      "dùng xác suất cầu ít nhất bằng lượng khả dụng. Ô có khả dụng bằng 0 không giúp ước lượng cầu. "
      "Bộ chọn không nhận mã ngẫu nhiên, nhãn đường cầu hoặc số bó bị thiếu.")
    caption(d,"Nguồn METHODS.md, Dữ liệu thật sự có ở từng mốc. Kho development.json.gz, kỳ 1, "
            "traces và daily.visits của lịch chính ở hai hướng có tuần đầu thấp.")


def previous(d):
    page(d,"Vì sao phải thử lại cách lập lịch?")
    p(d,"Thí nghiệm trước giữ bốn ngày đầu của lịch tĩnh hoặc chọn lại từ 137 lịch mỗi máy. "
      "Hai cách có cùng hạn mức chuyến đầu kỳ và cùng quy tắc sửa lịch sau đó. Giá tìm là mức phạt giả định cho mỗi bó thiếu khi lập lịch. Ở đây giá tìm là 72, "
      "mức dự phòng là 150%. Chỉ thay cách mở đầu đã cho kết quả trái chiều.")
    tab(d,["Hướng cầu","Khóa đầu kỳ","Chọn lại","Hiệu phí chính","Kể cả hụt sàn"],
        [[label,f"{passes(k,OLD)}/32",f"{passes(k,MENU)}/32",
          delta(diff(k,"operating_k",MENU,OLD)),delta(diff(k,"full_k",MENU,OLD))]
         for k,label in zip(S,LABEL)],[1.5,1.3,1.01,1.36,1.33],"Thử nghiệm cũ")
    caption(d,"Nguồn quality/early_review/findings.json, across_periods. Hiệu bình quân mỗi kỳ lấy menu-72-150 "
            "trừ locked-72-150. Các cột Khóa đầu kỳ và Chọn lại đếm kỳ đạt.")
    p(d,f"Khi cầu bật tăng, chọn lại làm mất {passes(B,OLD)-passes(B,MENU)} kỳ đạt. "
      f"Chuyến đến nơi mà không nạp tăng từ {score(B,OLD)['total_empty']} lên {score(B,MENU)['total_empty']} "
      "trên cả 32 kỳ. Khoản tiết kiệm phí chính đổi thành chi thêm nếu phạt thiếu tồn cuối kỳ.")
    sub(d,"Thí nghiệm mới đổi cả cặp so sánh")
    p(d,"Cặp mới cùng dùng giá tìm 180 và trọng số bật tăng 75% sau tuần thấp. Cả hai dùng cùng cách dự báo "
      "và phân bổ chuyến. Chỉ khác ở việc định giá tồn mang sang ngày 4 và ghép hai hướng cầu khi lập lịch ngày 7.")
    caption(d,"Số kỳ đạt 98% trong 32 kỳ, cặp so sánh mới",lead=True,size=12)
    chart(d,figures,2,height=1.99)
    caption(d,"Nguồn summary.json, all32.scenes. Bỏ cả hai là p180-w75-c0-s0. Lịch chính là p180-w75-c1-s1. "
            "Khi bật tăng, cả hai đều chỉ có 5 chuyến trống. Không thể quy mức giảm từ 335 về 5 cho riêng hai thay đổi.")


def method(d):
    page(d,"Giá trị của một bó tiền để lại qua đêm")
    p(d,"Nếu chỉ tối ưu đến cuối ngày 3, tiền còn lại có vẻ chỉ gây phí giữ tồn. Nhưng sang ngày 4, "
      "một bó còn sẵn có thể tránh thiếu tiền hoặc dành được một chuyến cho máy khác.")
    sub(d,"Một máy trống, hai ngày, một chuyến")
    p(d,"Giả sử mỗi ngày cần đúng một bó. Trong ví dụ tính tay này, mỗi chuyến tốn 25, giữ một bó hết ngày "
      "tốn 1. Dùng giá 72 cho mỗi bó thiếu khi tìm lịch và 12 khi chấm. Bỏ qua phạt sàn cuối kỳ.")
    tab(d,["Quyết định hôm nay","Giá tìm hôm nay","Giá tìm hai ngày","Phí chấm hai ngày"],
        [["Không ghé cả hai ngày",72,144,24],["Nạp một bó hôm nay",25,97,37],
         ["Nạp hai bó hôm nay",26,26,26]],[2.23,1.35,1.37,1.55],"Ví dụ chi phí theo tầm nhìn")
    caption(d,"Nguồn METHODS.md, ví dụ mở đầu. Nạp một bó dùng hết suất chuyến, hôm sau thiếu một bó. "
            "Giá tìm hai ngày là 25 + 72. Khi quyết toán chỉ tính 25 + 12.")
    p(d,"Nếu chỉ nhìn hôm nay, bộ tìm chọn một bó. Tính thêm ngày mai, nó chọn hai bó. "
      "Ngay cả khi phục vụ đủ, chi phí chấm 26 vẫn cao hơn 24 của phương án không đi. "
      "Vì vậy cần theo dõi riêng chi phí và mức phục vụ.")
    sub(d,"Từ một máy sang 180 máy")
    p(d,"Bộ lập lịch ước lượng cầu từng máy bằng phân phối nhị thức âm. Nó tính lùi chi phí kỳ vọng từ "
      "từng mức tồn và dùng phụ phí để phản ánh sự khan hiếm chuyến. Trong đoạn ba hay bốn ngày, "
      "mỗi máy có 8 hay 16 mẫu ngày ghé. Hai lượt quét ngược sửa mức tồn đích theo phân phối tồn trước chuyến.")
    p(d,"Cân bằng tồn cho phép tính lượng thiếu kỳ vọng bằng cầu kỳ vọng trừ lượng khả dụng rồi cộng tồn cuối kỳ vọng. "
      "Cách tính này vẫn giữ phần cầu vượt sức chứa trong chi phí dự báo.")
    p(d,"Sau khi giữ ứng viên rẻ nhất cho từng máy và số chuyến, quy hoạch động ghép các máy dưới hạn mức "
      "nguyên của đoạn. Bước ghép tối ưu trong tập ứng viên sau làm tròn. Bộ tạo ứng viên và cách chia "
      "hạn mức vẫn là gần đúng, nên chưa thể kết luận tối ưu toàn kỳ.")
    caption(d,"Nguồn research/contingent_refill/METHODS.md, chuyển tồn, sửa lượng nạp và ghép lịch. "
            "Giá tìm cùng phụ phí chỉ phục vụ lựa chọn, không cộng vào chi phí thực chấm.")



def factorial(d):
    page(d,"Thay đổi nào giúp thêm kỳ đạt?")
    p(d,"Giữ giá tìm 180 khi cầu gốc hoặc bật tăng. Sau tuần thấp, trọng số 75% cho hướng bật tăng "
      "là giả định của người thiết kế, chưa phải xác suất đo từ thực tế. Bảng dưới thay từng quyết định "
      "trong khi giữ nguyên trần chuyến.")
    tab(d,["Thay đổi được bật","Đạt ở mức gốc","Đạt khi bật tăng","Bó thiếu","Phí khi bật tăng","Phí khi vẫn thấp"],
        [[label,passes("base",m),passes(B,m),f(avg(B,m,"shortage_bundles")),f(avg(B,m)),f(avg("shift",m))]
         for label,m in zip(("Không bật","Chỉ ghép hướng","Chỉ định giá tồn","Bật cả hai"),(X,Y,Z,W))],
        [1.61,.93,.96,.75,1.12,1.13],"Bốn tổ hợp")
    caption(d,"Nguồn summary.json, all32.scenes, scores và factorial. Số kỳ đạt trên 32. Bó thiếu tính bình quân "
            "khi bật tăng. Phí chính tính bình quân từng hướng. Cả bốn lịch đạt 32 kỳ khi cầu giảm kéo dài.")
    sub(d,"Định giá tồn qua mốc ngày 4")
    p(d,f"Ở cầu gốc, cùng hạn mức mở đầu nhưng số chuyến đã dùng bình quân tăng từ "
      f"{f(avg('base',X,'trips4'))} lên {f(avg('base',W,'trips4'))}. Cuối ngày 3, tồn bình quân tăng từ "
      f"{f(score('base',X)['stock_after_day3'])} lên {f(score('base')['stock_after_day3'])} bó. "
      "Cả hai vẫn dùng 604 chuyến mỗi kỳ. Số kỳ đạt tăng từ 20 lên 26.")
    sub(d,"Ghép hai hướng ở ngày 7")
    p(d,"Sau tuần thấp, lịch chỉ phòng bật tăng và lịch xét cả hai hướng đều phải chốt lịch cho ngày 7–9. "
      "Khi đã định giá tồn, ghép hai hướng không tăng số kỳ đạt. Kết quả thay đổi ở chi phí và số bó thiếu.")
    tab(d,["Hướng sau tuần thấp","Hiệu chi phí chính","Hiệu bó thiếu"],
        [[label,delta(diff(k,"operating_k",W,Z),3),delta(diff(k,"shortage_bundles",W,Z),3)]
         for k,label in zip(S[1:],LABEL[1:])],[2.58,2.1,1.82],"Lịch chính trừ lịch chỉ định giá tồn")
    caption(d,"Hiệu bình quân mỗi kỳ lấy c1-s1 trừ c1-s0. Khi cầu gốc, nhánh tuần thấp không kích hoạt.")
    p(d,"Khi chưa định giá tồn, ghép hướng làm mất một kỳ đạt ở đường bật tăng. Tương tác giữa hai thay đổi "
      "là 23 − 23 − 19 + 20 = 1 kỳ. Không thể cộng cơ học hai hiệu riêng.")


def economics(d):
    page(d,"Đạt thêm ba kỳ bật tăng phải chi bao nhiêu?")
    p(d,"Phí chính bằng 25 cho mỗi chuyến, cộng 1 cho mỗi bó tồn cuối mỗi ngày, 12 cho mỗi bó thiếu "
      "và 100 cho mỗi lần sửa lịch toàn mạng. Hai lịch cùng trả đủ ba lần sửa. Chuyến đến nơi dù không "
      "nạp thêm vẫn mất phí và một suất trong hạn mức 604.")
    tab(d,["Hiệu bình quân mỗi kỳ",*LABEL],
        [[label,*[delta(diff(k,key),3) for k in S]] for key,label in [
         ("transport_k","Phí chuyến"),("holding_k","Phí giữ tồn"),("shortage_cost_k","Phạt thiếu cầu"),
         ("revision_k","Phí sửa lịch"),("operating_k","Chi phí chính"),("terminal_cost_k","Phạt hụt sàn cuối kỳ"),
         ("full_k","Chi phí gồm hụt sàn")]] ,
        [2.30,1.21,1.39,1.6],"Hiệu chi phí lịch chính trừ bỏ cả hai")
    caption(d,"Nguồn observations.csv và findings.json. Lấy lịch chính trừ lịch bỏ cả hai. Cộng trên số gốc rồi "
            "làm tròn. Chỉ tiêu bổ sung tính 12 cho mỗi bó thiếu so với sàn tồn cuối ngày 13 của từng máy.")
    p(d,f"Khi bật tăng, tiết kiệm {f(-diff(B,'shortage_cost_k'),3)} tiền phạt thiếu nhưng mất thêm "
      f"{f(diff(B,'holding_k'),3)} tiền giữ tồn. Hiệu phí chính là {delta(diff(B),0)} nghìn đồng mỗi kỳ. "
      f"Có {T[B]['count_better_service_higher_cost']}/32 kỳ vừa phục vụ nhiều hơn vừa tốn thêm tiền.")
    sub(d,"Khi nào phần chi thêm được bù đắp?")
    tab(d,["Hướng cầu","Bó thiếu tránh được","Giá hòa vốn mỗi bó","Chi thêm mỗi kỳ cứu được"],
        [[label,f(-diff(k,"shortage_bundles"),4),
          f((diff(k)-diff(k,"shortage_cost_k"))/-diff(k,"shortage_bundles")),
          f(diff(k)*N/T[k]["gained"]) if T[k]["gained"] else "Không thêm kỳ đạt"]
         for label,k in zip(LABEL,S)],[1.4,1.52,1.55,2.03],"Mức hòa vốn giả định")
    p(d,"Giữ nguyên hai lịch, lấy phần tăng chi phí trước phạt thiếu chia cho số bó thiếu tránh được. "
      "Khi bật tăng, giá hòa vốn khoảng 213,20 nghìn đồng mỗi bó, cao hơn mức chấm 12.")
    caption(d,"Cột cuối giữ giá 12 rồi lấy tổng chi thêm chia số kỳ chuyển từ trượt sang đạt. Đây là hai cách "
            "định giá riêng. Chưa có dữ liệu để quy thành thiệt hại thực của một lần trượt.")


def ledger(d):
    page(d,"Chi phí phát sinh vào những ngày nào?")
    p(d,"Khi bật tăng, hai lịch dùng cùng tổng số chuyến cả kỳ. Lịch chính dồn thêm chuyến về bốn ngày đầu. "
      "Để kiểm tra chi phí, cần cộng tồn cuối từng ngày vì một bó được giữ nhiều ngày sẽ bị tính phí nhiều lần.")
    keys=("visits","closing","lost","operating_k")
    def row(i,j,label):
        return [label,*[delta(sum(r[k] for r in days[B][i:j]),0) for k in keys]]
    tab(d,["Ngày","Chuyến","Tồn, bó-ngày","Bó thiếu","Phí chính"],
        [row(i,j,f"{i}–{j-1}") for i,j in L]+[row(0,14,"Cả kỳ")],
        [1.03,1.13,1.65,1.19,1.5],"Tổng hiệu khi cầu bật tăng")
    caption(d,"Nguồn quality/contingent_review/days.csv, reversal. Bảng cộng chênh lệch trên 32 kỳ, "
            "lịch chính trừ lịch bỏ cả hai. Phí chính là nghìn đồng trên cả 32 kỳ.")
    p(d,"Ở ngày 7–9, số chuyến giảm cùng lúc với số bó thiếu. Phần tồn mang từ tuần trước giúp đáp ứng nhu cầu. "
      "Tuy nhiên, tổng phí giảm trong ba ngày này vẫn chưa bù được phần tăng ở hai đoạn đầu.")
    sub(d,"Kiểm tay ngày 3")
    r=days[B][3]
    p(d,f"Ngày 3 có thêm {n(r['visits'])} chuyến, thêm {n(r['closing'])} bó tồn cuối ngày và bớt "
      f"{-r['lost']} bó thiếu. Phí sửa lịch không đổi. Tổng phí tăng "
      f"25 × {n(r['visits'])} + {n(r['closing'])} − 12 × {-r['lost']} = {n(r['operating_k'])} nghìn đồng.")
    p(d,f"Cộng cả kỳ, mức tăng là {n(T[B]['cost_delta_k'])} nghìn đồng. Chia đều cho 32 kỳ được {n(diff(B))}. "
      f"Nếu chỉ tính phần chi tăng trên mỗi kỳ được cứu, lấy {n(T[B]['cost_delta_k'])} chia "
      f"{T[B]['gained']}, được {f(T[B]['cost_delta_k']/T[B]['gained'])} nghìn đồng.")
    sub(d,"Đối soát riêng kỳ 1 của lịch chính")
    p(d,f"Mạng đã dùng đủ 604 chuyến. Phí chính bằng {n(net['transport_k'])} tiền chuyến + "
      f"{n(net['holding_k'])} giữ tồn + {n(net['shortage_cost_k'])} do thiếu + {n(net['revision_k'])} sửa lịch "
      f"= {n(net['operating_k'])}. Cộng thêm {n(net['terminal_cost_k'])} hụt sàn, tổng là {n(net['full_k'])}.")
    caption(d,"Nguồn case.py, network. Đây là mức chi của một lịch trong một kỳ. Hiệu theo ngày ở bảng trên "
            "phụ thuộc tồn chuyển tiếp, nên không thể suy ra tác động của việc bỏ riêng một chuyến.")


def rivals(d):
    page(d,"Có lịch nào khác đáng chọn hơn?")
    p(d,"Có 14 đối chứng lấy từ kho cũ và 9 lịch mới. Mỗi ô ghi số kỳ đạt trên 32 kỳ và chi phí chính "
      "bình quân làm tròn đến nghìn đồng. Mọi lịch đều được chấm trên cùng ba đường của từng kỳ.")
    tab(d,["Lịch","Gốc","Bật tăng","Giảm kéo dài"],
        [[label,*[f"{passes(k,m)} / {n(avg(k,m))}" for k in S]]
         for label,m in (("Premium cũ","premium"),("Lập chung 14 ngày",JOINT),
          ("Bỏ cả hai",X),("Lịch chính",W),("Đứng đầu lưới",top))],
        [2.05,1.42,1.48,1.55],"So với những lịch mạnh")
    caption(d,"Nguồn summary.json, all32.ranking và scenes. Lập chung 14 ngày là joint-180-150. "
            "Lịch đứng đầu là p360-w50-c1-s1. Dấu gạch phân tách số kỳ và chi phí.")
    p(d,f"Khi cầu gốc, lịch lập chung 14 ngày đạt thêm {passes('base',JOINT)-passes('base')} kỳ và rẻ hơn "
      f"{f(diff('base','operating_k',W,JOINT))}. Khi cầu bật tăng, lịch chính lại đạt thêm "
      f"{passes(B)-passes(B,JOINT)} kỳ và rẻ hơn {f(-diff(B,'operating_k',W,JOINT))}. "
      f"Nếu cầu luôn thấp, Premium cũ đạt đủ 32 kỳ và rẻ hơn lịch chính {f(diff('shift','operating_k',W,'premium'))}.")
    p(d,"Quy tắc xếp hạng ưu tiên lịch có nhiều kỳ đạt hơn ở hướng yếu hơn giữa gốc và bật tăng, rồi tỷ lệ phục vụ trung bình "
      "ở hai hướng này, sau đó mới xét chi phí. Lịch chính đứng thứ ba. Không thể biết trước hướng cầu "
      "để chọn lịch tốt nhất cho từng cột.")
    p(d,f"Hai lịch đứng đầu và thứ ba có cùng số kỳ đạt. Lịch đứng đầu có tỷ lệ trung bình "
      f"{pct(s['all32']['ordering'][top]['service'])} so với {pct(s['all32']['ordering'][W]['service'])} của lịch chính. "
      f"Nếu cân đều ba hướng, lịch đứng đầu đắt hơn {f(s['all32']['ordering'][top]['charge_k']-s['all32']['ordering'][W]['charge_k'])} mỗi kỳ.")
    sub(d,"Kỳ đạt vẫn có máy bị thiếu")
    tab(d,["Hướng cầu","Máy dưới 90%","Kỳ đạt có máy dưới 90%","Thiếu từ 3 ngày"],
        [[label,f(avg(k,W,"below90")),f"{T[k]['pass_with_weak_machines']}/{passes(k)}",
          f"{T[k]['pass_with_repeated_shortages']}/{passes(k)}"] for label,k in zip(LABEL,S)],
        [1.42,1.48,1.75,1.85],"Máy yếu trong những kỳ đạt")
    caption(d,"Nguồn findings.json, panel_totals và summary.json, below90. Cột số máy lấy trung bình trên 32 kỳ "
            "của lịch chính. Hai cột cuối chỉ xét kỳ đạt. Cột cuối đếm kỳ có ít nhất một máy thiếu từ ba ngày, không nhất thiết liên tiếp.")


def oracle(d):
    page(d,"Nếu biết trước nhu cầu từ ngày 10 thì sao?")
    p(d,"Giữ nguyên các chuyến đã thực hiện. Từ mốc đang xét, giả sử biết trước mọi yêu cầu còn lại. "
      "Với mục tiêu duy nhất là giảm số bó thiếu, có thể nạp đầy mỗi lần ghé. Quy hoạch động tìm số bó thiếu "
      "ít nhất từng máy rồi ghép theo số chuyến còn lại.")
    tab(d,["Hướng cầu","Ngày 0","Ngày 4","Ngày 7","Ngày 10","Đã đạt"],
        [[label,*possible(k)] for label,k in zip(LABEL,S)],[1.62,.93,.93,.93,1.13,.96],
        "Số kỳ còn có lịch đạt nếu biết trước cầu")
    caption(d,"Nguồn diagnostics.json, counts, remaining_possible của lịch chính. Mỗi mốc tính trên 32 kỳ, "
            "vẫn giữ trần 604 chuyến. Cột cuối là số kỳ thực hiện đạt, không cho xem trước.")
    p(d,f"Khi bật tăng, đầu ngày 10 có {possible(B)[3]} kỳ còn lịch đạt với thông tin hoàn hảo. "
      f"Cuối kỳ chỉ {passes(B)} kỳ đạt. Trong {N-passes(B)} kỳ trượt, {possible(B)[3]-passes(B)} kỳ "
      "vẫn còn một cách đạt ở mốc cuối nếu biết trước. Không có bằng chứng người điều phối có thể cứu đủ tám kỳ.")
    sub(d,"Hai thời điểm mất khả năng đạt")
    tab(d,["Kỳ bật tăng","Cho phép thiếu","Ít nhất sau 4 ngày","Ít nhất sau 10 ngày","Thực hiện"],
        [[idx,bound(idx)["required_loss_at_most"],*[bound(idx)["minimum_lost"][j] for j in (1,3,4)]]
         for idx in [23,5]],[1.1,1.27,1.42,1.54,1.17],"Thiếu toàn kỳ tính bằng bó",{0,1,2,3,4})
    caption(d,"Mỗi số là lượng thiếu cho cả 14 ngày, kể cả phần đã mất trước mốc. Nguồn diagnostics.json, "
            "records, vị trí 23 và 5, reversal.")
    r=bound(23)
    p(d,f"Kỳ 23 có {n(card(23,B)['demand_bundles'])} bó yêu cầu. Sau bốn ngày, đã dùng {r['spent'][1]} chuyến "
      f"và hụt {card(23,B)['lost4']} bó. Giữ đoạn đầu thì cần ít nhất {r['least_total_visits'][1]} chuyến cả kỳ "
      f"để đạt, vượt trần {r['least_total_visits'][1]-604} chuyến. Nếu biết trước từ đầu thì chỉ cần "
      f"{r['least_total_visits'][0]} chuyến.")
    p(d,f"Kỳ 5 vẫn còn cách đạt ở ngày 10. Mức thiếu thực hiện cao hơn cận {bound(5)['minimum_lost'][-1]-bound(5)['minimum_lost'][3]} bó. "
      "Khoảng cách này gồm cả bất định về cầu lẫn hạn chế dự báo và thuật toán. Cận hậu kiểm không chỉ ra "
      "từng phần đóng góp bao nhiêu.")



def review_page(d):
    page(d,"Kiểm chéo 3.456 đoạn xác minh được điều gì?")
    p(d,"Nhóm kiểm chéo nội bộ viết lại phép tính, tách khỏi bộ tối ưu của tác giả. Hai bên dùng cùng "
      "hồ sơ phát triển. Kiểm sổ tiền và giải lại lịch trả lời hai câu hỏi khác nhau.")
    tab(d,["Phạm vi","Số lượng","Đã kiểm"],
        [["Lượt chấm toàn kỳ",n(review["schedules"]),"32 kỳ × 3 hướng × 23 lịch, gồm 14 lịch cũ được chấm lại."],
         ["Ngày trên từng máy",n(review["schedules"]*14*180),"Tồn đầu + nạp = giao + tồn cuối. Kiểm cả chuyến trống."],
         ["Mốc quyết định",n(review["schedules"]*4),"Đối chiếu dấu chốt và thông tin có trước từng mốc."],
         ["Đoạn giải lại",n(N*3*4*len(raw["rules"])),"32 kỳ × 3 hướng × 9 lịch mới × 4 đoạn. So máy, ngày, đích và hạn mức."]],
        [1.74,1.08,3.68],"Phạm vi kiểm chéo",{1})
    caption(d,"Nguồn quality/contingent_review/README.md, mục Kết quả chạy và điểm đã sửa, cùng findings.json. "
            "Các đoạn trùng bài toán dùng lại kết quả. Có 1.984 bài phân biệt. Không giải mới 14 đối chứng cũ.")
    sub(d,"Cùng lịch chưa đủ để kết luận hiệu quả")
    p(d,"Bộ kiểm khớp cả 3.456 đoạn của lịch mới. Nó kiểm lại từng đề xuất trên những đường cầu đã lưu. "
      "Việc hai bộ tính cho cùng quyết định chưa chứng minh mô hình cầu sát thực tế hay lịch tối ưu toàn mạng.")
    p(d,"Ví dụ, một tổng phí đúng chưa bảo đảm lịch được lập đúng lúc. Bộ kiểm còn so quyết định giữa hai đường "
      "có cùng tuần đầu thấp. Chỉ khác kết quả rút từ ngày 7 thì vẫn phải giữ nguyên mọi chuyến đã chốt tới hết ngày 9.")
    p(d,"Bốn kỳ đầu được dùng để điều chỉnh tham số. Lịch chính và lịch bỏ cả hai đều đạt "
      "4/4 trên từng hướng ở phần này. Tách 28 kỳ còn lại cho thấy phần chênh lệch nằm ở đâu.")
    tab(d,["Hướng cầu","Bỏ cả hai","Lịch chính","Chênh số kỳ"],
        [[label,f"{passes(k,X,'rest28')}/28",f"{passes(k,W,'rest28')}/28",
          delta(passes(k,W,"rest28")-passes(k,X,"rest28"),0)] for label,k in zip(LABEL,S)],
        [1.95,1.41,1.44,1.70],"Phần mẫu sau bốn kỳ đầu")
    caption(d,"Nguồn GRID.md và summary.json, first4 và rest28. Cùng 32 kỳ đã dùng từ nghiên cứu trước. "
            "Ba đường cầu ghép cặp không tạo thành 96 kỳ độc lập. Phần 28 kỳ vẫn là dữ liệu phát triển.")


def next_steps(d):
    page(d,"Cần đo gì trước khi thử rộng hơn?")
    p(d,"Giữ lịch mới để nghiên cứu. Ưu tiên kiểm cách phân bổ chuyến trong bốn ngày cuối khi cầu bật tăng, "
      "đồng thời đặt giới hạn cho thiếu hụt cục bộ. Phải thống nhất trước mức đánh đổi giữa phí giữ tiền "
      "và số bó không phục vụ được.")
    tab(d,["Câu hỏi vận hành","Thiết kế đề nghị cho lần thử tiếp theo"],
        [["Máy nào thiếu lặp lại?","Chốt cách tính tỷ lệ theo máy có cầu. Báo thêm số ngày thiếu và nhóm 10% máy phục vụ thấp nhất. Đặt ngưỡng dừng cục bộ trước khi đo."],
         ["Tín hiệu có đến quá muộn?","Thử ngày đổi cầu khác ngày 7, mức tăng khác 160% và các nhóm máy đổi khác lúc. So với dự báo đơn giản dùng cùng quan sát."],
         ["Nếu không còn tiền, biết cầu bằng cách nào?","Phân biệt yêu cầu thất bại do hết tiền với lỗi kỹ thuật. Xác minh độ phủ của nhật ký tổng hợp được phép dùng, kể cả lúc máy ngừng phục vụ."],
         ["Lịch có đi được không?","Bổ sung thời gian tuyến, ca làm, cơ cấu mệnh giá, sức chở và kiểm soát an toàn. Định phí theo nguồn đã kiểm trước khi chấm."],
         ["Khi nào được cân nhắc tiếp?","Khóa lịch, đối chứng, thước đo và quy tắc dừng trước khi mở mẫu mới độc lập. Đánh giá đồng thời dịch vụ, chi phí và độ bất định."]],
        [2.13,4.37],"Thiết kế tương lai",set())
    sub(d,"Câu hỏi khi bảo vệ dự án")
    p(d,"Nếu mạng đã đạt 98%, vì sao chưa đề xuất áp dụng? Hãy bắt đầu từ máy 65, tính lại tỷ lệ phục vụ, "
      "sau đó chỉ ra số kỳ trượt và chi phí tăng. Kết thúc bằng phần dữ liệu chưa có ở thời điểm chốt lịch.")
    p(d,"Nếu được cấp thêm chuyến thì sao? Kỳ 23 cho biết mức tối thiểu trong điều kiện biết trước. "
      "Muốn ước lượng lợi ích của một suất tăng thêm, cần chạy lại hai ngân sách với cùng thông tin được phép dùng.")
    p(d,"Để tự kiểm từ gốc kho, chạy python -m quality.contingent_review.case rồi đối chiếu các trường network "
      "và history với trang 2. Tệp manifest.json đi kèm chỉ vị trí dữ liệu cho từng trang.")
    caption(d,"Đây là đề xuất nghiên cứu tiếp theo. Các kết quả trong báo cáo chỉ mô tả mô phỏng, "
            "không xác nhận thành tích cá nhân hoặc hiệu quả của một mạng ATM thực.")


PAGES=(opening,atm,timing,previous,method,factorial,economics,ledger,rivals,oracle,review_page,next_steps)


def build():
    doc=template()
    doc.core_properties.title="Tiếp quỹ ATM khi cầu đổi chiều"
    doc.core_properties.subject="P13, kiểm tra dịch vụ từng máy, chi phí và giới hạn lịch"
    doc.sections[0].footer.paragraphs[0].runs[0].text="Retail Decision Lab     /     P13     Tiếp quỹ ATM     /     Trang "
    for fn in PAGES:
        fn(doc)
    stream=BytesIO()
    doc.save(stream)
    result=BytesIO()
    with ZipFile(BytesIO(clean(stream))) as src, ZipFile(result,"w") as dest:
        for name in sorted(src.namelist()):
            data=src.read(name)
            if name.startswith("word/embeddings/") and name.endswith(".xlsx"):
                wb=load_workbook(BytesIO(data))
                wb.active["A1"]="Ngày" if name.endswith("1.xlsx") else "Hướng cầu"
                blob=BytesIO()
                wb.save(blob)
                data=clean(blob)
            dest.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED)
    return result.getvalue()



def manifest(data):
    from docx import Document
    doc=Document(BytesIO(data))
    headings=[x.text for x in doc.paragraphs if x.style.name in ("Title","Heading 1")]
    need(len(headings)==len(PAGES)==12 and len(doc.tables)==17 and len(doc.inline_shapes)==2,"Cấu trúc")
    need(doc.sections[0].header.paragraphs[0].text==NOTICE,"Thiếu nhãn")
    ref=Q+"findings.json"
    summ=R+"summary.json"
    book=R+"development.json.gz"
    obs=R+"observations.csv"
    pilot=R+"PILOT.md"
    methods=R+"METHODS.md"
    cc=Q+"case.py"
    spec=[
        ([cc,pilot,ref], "network.fill_rate, fill, panel_totals.*.prior_passed, passed, gained, cost_delta_k / 32. Ngưỡng ≥ 29 trên mỗi hướng.",1),
        ([cc,book], "position=1, reversal, history[0:14]. Cộng loaded, requested, served và lost. Tồn đầu và cuối lấy theo biên từng đoạn. fill = served/requested.",1),
        ([cc,methods,book], "position=1, reversal và shift. Dùng trace theo panels[method][scene].trace. Cộng daily.visits theo [0,4), [4,7), [7,10), [10,14). Tín hiệu cuối từ signals[-1].",1),
        ([E+"README.md",E+"summary.json",V+"findings.json",R+"GRID.md",summ],
         "across_periods.*.achieved, no_load, cost_mean_k, cost_with_terminal_mean_k. Bảng dùng cặp cũ. Đồ thị dùng cặp mới, trường attained.",1),
        ([methods], "Ví dụ minh họa. Với một bó mỗi ngày và một suất ghé, chi phí bằng 25 × số chuyến + tồn cộng dồn + giá × số bó thiếu. Dùng 72 khi tìm, 12 khi chấm.",1),
        ([summ,obs,R+"GRID.md"], "all32.scenes.*.scores, attained, metrics.[trips4,shortage_bundles,operating_k], stock_after_day3. Hiệu bảng sau lấy c1-s1 trừ c1-s0.",2),
        ([pilot,summ,obs,ref], "Hiệu metrics giữa hai lịch mới. Giá hòa vốn = (Δoperating_k − Δshortage_cost_k) / (−Δshortage_bundles). Chi mỗi kỳ cứu được = cost_delta_k / gained nếu gained > 0.",2),
        ([Q+"days.csv",ref,cc], "reversal. Cộng visits, closing, lost, operating_k theo ngày trên 32 kỳ. Ngày 3 tính 25 × visits + closing + 12 × lost. Đối soát riêng network của kỳ 1.",1),
        ([summ,ref,pilot], "all32.scenes.*.scores, attained và metrics.operating_k, below90. all32.ordering, service và charge_k. panel_totals, pass_with_weak_machines và pass_with_repeated_shortages chia passed.",2),
        ([R+"diagnostics.json",R+"limits.py",E+"oracle.py",obs], "counts.*.remaining_possible. records[position−1].observations.reversal, required_loss_at_most, minimum_lost, spent, least_total_visits. 8 = 31 − 23, 9 = 32 − 23.",2),
        ([Q+"README.md",ref,summ,R+"GRID.md"], "32 × 3 × 23 lượt. Bốn mốc mỗi lượt. Chỉ 9 lịch mới tái giải, tổng 3.456 đoạn. Số bài khác nhau từ biên bản --solve. first4 và rest28 không độc lập.",2),
        ([pilot,methods,R+"README.md",cc,R+"diagnostics.json"], "Đề xuất đo tiếp, chưa thử trên dữ liệu khác. Ví dụ đối chiếu lại trang 2 và 10.",1)]
    sources=sorted({key for paths,_,_ in spec for key in paths})
    result=dict(notice=NOTICE,phase="development",docx_sha256=sha256(data).hexdigest(),
        units="bó giả định 5 triệu đồng, chi phí nghìn đồng toàn mạng 14 ngày, trung bình 32 kỳ trừ khi ghi khác",
        scene_order=list(S),old_pair=[MENU,OLD],main_pair=[W,X],difference="phương án thứ nhất trừ phương án thứ hai",
        hashes="SHA-256 sau giải nén .gz, tệp văn bản chuẩn hóa CRLF thành LF",
        sources={key:fingerprint(key) for key in sources},pages=[])
    idx=0
    for i,(paths,locator,count) in enumerate(spec,1):
        entry=dict(page=i,heading=headings[i-1],sources=paths,locator=locator,
            tables=[[[c.text for c in row.cells] for row in t.rows] for t in doc.tables[idx:idx+count]])
        if i in (2,4):
            title,_,names,groups,values,*_=figures()[1 if i==2 else 2]
            entry["chart"]=dict(title=title,categories=names,series=dict(zip(groups,values)))
        result["pages"].append(entry)
        idx+=count
    need(idx==len(doc.tables),"Số bảng")
    return (json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode("utf-8")


def check(data, pdf=None):
    from xml.etree.ElementTree import fromstring
    reference=json.loads(manifest(data))
    need(json.loads(MAP.read_bytes())==reference,"Ánh xạ tệp hoặc nguồn thay đổi")
    with ZipFile(BytesIO(data)) as actual,ZipFile(BytesIO(build())) as rebuilt:
        need(actual.testzip() is None,"Lỗi ZIP")
        for name in rebuilt.namelist():
            if name.startswith("word/") and name.endswith((".xml",".rels")):
                need(actual.read(name)==rebuilt.read(name),name)
        for i,(_,_,labels,groups,values,*_) in figures().items():
            ws=load_workbook(BytesIO(actual.read(f"word/embeddings/chart{i}.xlsx"))).active
            ser=fromstring(actual.read(f"word/charts/chart{i}.xml")).findall(".//{*}ser")
            need(len(ser)==len(groups) and ws.cell(len(labels)+5,1).value==NOTICE,"Sổ")
            for j,column in enumerate(ser):
                def cache(tag):
                    return [x.text for x in column.findall(f"./{{*}}{tag}//{{*}}pt/{{*}}v")]
                need(cache("cat")==labels==[ws.cell(r+2,1).value for r in range(len(labels))],"Tên nhóm")
                need(cache("tx")==[groups[j]]==[ws.cell(1,j+2).value],"Chuỗi")
                need(list(map(int,cache("val")))==values[j]==[
                     ws.cell(r+2,j+2).value for r in range(len(labels))],"Dữ liệu")
    if pdf:
        import pdfplumber
        with pdfplumber.open(pdf) as book:
            need(len(book.pages)==12,"Số trang in")
            for i,(pg,desc) in enumerate(zip(book.pages,reference["pages"],strict=True),1):
                txt=pg.extract_text()
                need(txt.startswith(NOTICE+"\n"+desc["heading"]) and txt.endswith(f"Trang {i} / 12"),f"Trang {i}")
                for t in desc["tables"]:
                    for row in t[1:]:
                        for val in row:
                            if val and val[0] in "0123456789+−" and " " not in val:
                                need(val in txt,f"Thiếu ô trang {i} {val}")
                for values in desc.get("chart",{}).get("series",{}).values():
                    need(all(str(v) in txt.split() for v in values),f"Cột trang {i}")
        print("PDF 12 trang, tiêu đề, số trang, nhãn mô phỏng, ô số và nhãn cột khớp.")
    print("OK 2.208 lượt, 42 dòng theo ngày, 17 bảng, 2 biểu đồ và 2 sổ Excel.")
    print(reference["docx_sha256"])


def main():
    parser=argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--check",action="store_true",help="Đọc ngược, không tạo tệp")
    parser.add_argument("--pdf",type=Path,help="PDF xuất từ Word dùng để kiểm trang")
    args=parser.parse_args()
    print(NOTICE)
    if not args.check:
        if args.pdf:
            parser.error("--pdf cần --check")
        data=build()
        maps=manifest(data)
        OUT.write_bytes(data)
        MAP.write_bytes(maps)
    check(OUT.read_bytes(),args.pdf)


if __name__=="__main__":
    main()
