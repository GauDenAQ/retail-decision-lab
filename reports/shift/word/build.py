"""Build the P07 portfolio report and its evidence map from the repository root."""
import argparse
import re
from collections import Counter
from docx.shared import Pt
import json
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from openpyxl import load_workbook
from reports.dispatch.word.layout import template, paragraph as p, page, sub, table, chart, caption, clean
from fractions import Fraction
from .evidence import (HERE, ROOT, NOTICE, R, Q, D, P, H, T, N, SCENES, SEEDS, T975, findings,
                       slots_review as A, slots, expectations, correlated, spill, total, case,
                       fingerprint, need)

OUT=HERE/"Shift_Review.docx"
MAP=HERE/"manifest.json"
TITLE="Đổi lịch khi ca đang diễn ra"
SC=findings["scenarios"]
MAIN=SC["absence"]
PAIR=MAIN["paired"]
GAIN=total(T)-total(H)
DIFF=slots[T][2]-slots[H][2]
LATE=slots[T][1]-slots[H][1]
LOW,HIGH=PAIR["descriptive_ci95"]
LABELS=["Thiếu người","Ca thường","Chậm độc lập","Chậm theo vùng"]
CASE=case(19727)
TAIL=[CASE["methods"][k]["items"][26] for k in (H,T)]
RISK=findings["cluster_post_hoc"]
need([i for i,j in enumerate(zip(*(CASE["methods"][k]["items"] for k in (H,T))))
      if j[0]["net"] != j[1]["net"]] == [26], "19727")
need(TAIL[1]["reason"]=="guard" and CASE["methods"][T]["items"][29]["end"]==340, "guard")
need(PAIR["worst_seed"]==19727 and 19721 in RISK["reversals"],"cases")


def f(x,d=2,sign=False):
    v=Decimal(str(float(x) if isinstance(x,Fraction) else x)).quantize(Decimal(1).scaleb(-d),rounding=ROUND_HALF_UP)
    return ("+" if sign and v>0 else "")+format(v,f",.{d}f").translate(str.maketrans(",.-", ".,−"))


def n(x):
    return f(x,0)


def delta(x,d=2):
    return f(x,d,True)


def pct(x,d=3):
    return f(100*x,d)+"%"


def tab(d,heads,values,widths,title,right=None):
    table(d,heads,values,widths,set(range(1,len(widths))) if right is None else right,
          title,size=12,padding=98)


def figures():
    return {
      1:("Số ca thắng, hòa và thua về điểm ròng so với lịch theo hạn trong từng kịch bản",
         D+"observations.csv · candidate − reference, score",
         LABELS,["Thắng","Hòa","Thua"],
         [[SC[k]["paired"][key] for k in SCENES] for key in ("wins","ties","losses")],0,24,6,"0"),
      2:("Hẹn ban đầu chưa bắt đầu tại mốc chốt trong 30 ca thiếu người",
         Q+"appointments.json · số hẹn, ngưỡng trên 30 phút",
         ["Hủy","Trễ trên 30 phút","Tổng ảnh hưởng"],["Theo hạn","Theo thời lượng"],
         [slots[H],slots[T]],0,1000,200,"0")
    }


def opening(d):
    d.add_paragraph(TITLE,style="Title")
    p(d,"Phút 125 của ca 360 phút, mỗi vùng có một người phải nghỉ sau khi làm nốt hồ sơ hiện tại. Trưởng ca có thể chuyển người, đổi thứ tự, nhận thêm việc hoặc để hồ sơ chờ. Có nên đổi cách xếp nếu cách mới tăng điểm nhưng khiến nhiều người lỡ hẹn hơn?")
    sub(d,"Quyết định đề xuất")
    p(d,"Giữ lịch theo hạn làm phương án đối chiếu. Chỉ chạy lịch theo thời lượng song song để đánh giá. Trước khi cho phép thay lịch, cần thống nhất mức bảo vệ giờ hẹn và đo nguy cơ nhiều việc cùng kéo dài trong một vùng.")
    tab(d,["30 ca thiếu người","Theo hạn","Theo thời lượng"],[
        ["Điểm ròng bình quân (đồng/ca)",f(total(H)/N),f(total(T)/N)],
        ["Hoàn tất đúng hạn (hồ sơ)",n(total(H,"on_time")),n(total(T,"on_time"))],
        ["Hẹn bị ảnh hưởng (hậu kiểm)",n(slots[H][-1]),n(slots[T][-1])]],
        [3.22,1.61,1.67],"Kết quả phát triển khi thiếu người")
    p(d,f"Lịch theo thời lượng tăng bình quân {f(GAIN/N)} đồng/ca. Khoảng mô tả 95% từ {f(LOW)} đến {f(HIGH)} đồng/ca vẫn chứa 0. Chỉ có thêm một hồ sơ hoàn tất đúng hạn trên cả mẫu.")
    p(d,f"Khi xem lại {n(A['original_slots'])} hẹn chưa bắt đầu, số hẹn bị hủy hoặc bắt đầu trễ trên 30 phút tăng thêm {DIFF}. Ngưỡng này được đặt sau khi xem kết quả. Đơn giá, quyền đổi người và hành vi chờ đều là giả định mô phỏng.")
    sub(d,"Ba câu hỏi để thẩm định")
    p(d,"Trang 2–4   •   Trưởng ca được biết gì khi quyết định?")
    p(d,"Trang 5–8   •   Vì sao lịch có kỳ vọng tốt vẫn thua?")
    p(d,"Trang 9–12   •   Lợi thế còn bao nhiêu khi tính thêm thiệt hại lỡ hẹn hoặc khi nhiều việc trong cùng vùng cùng chậm?")
    caption(d,"P07  /  Mẫu phát triển 19701–19730. Nguồn chính gồm PROTOCOL.md, sổ điểm development/observations.csv và hậu kiểm quality/shift_review/appointments.json.")


def clock(d):
    page(d,"Phút 125 chia ca thành hai phần")
    p(d,"Mỗi ca trong mẫu chính có 144 hồ sơ, 12 nhân viên và 4 vùng. Mọi hồ sơ đều sẵn từ đầu ca. Lịch hẹn gốc phân người theo giá trị sau phí trên mỗi phút, rồi xếp theo hạn hoàn tất. Giờ hẹn là tổng thời lượng gốc của các hồ sơ đứng trước.")
    sub(d,"Chốt trước khi giao việc mới")
    tab(d,["Trạng thái","Thông tin có ở phút 125","Quyền điều chỉnh"],[
        ["Đã xong","Biết giờ vào và ra, kể cả khi kết thúc đúng phút 125.","Giữ nguyên người và giờ. Cộng điểm vào sổ cả ca."],
        ["Đang làm","Biết giờ bắt đầu và việc vẫn chưa xong. Giờ kết thúc còn ẩn.","Giữ nguyên người. Người xin nghỉ làm nốt rồi rời ca."],
        ["Chưa bắt đầu","Biết kỹ năng, vùng, giá trị, hạn và hẹn gốc nếu có.","Đổi thứ tự, đổi người đủ chuẩn trong vùng hoặc để chờ."]],
        [1.25,2.61,2.64],"Thông tin và hành động tại mốc chốt",set())
    p(d,"Trong tình huống thiếu người (absence), bốn nhân viên đa kỹ năng ngừng nhận việc. Nếu phải dừng ngay giữa hồ sơ, quy tắc trên không còn phù hợp. Cần một quy trình bàn giao riêng.")
    sub(d,"Ví dụ về việc đang làm")
    p(d,"Một việc thường mất 20 phút, bắt đầu ở phút 110. Ba khả năng kéo dài 15, 20 và 25 phút có trọng số 1, 3 và 1. Đến phút 125 việc vẫn dở, nên loại khả năng 15 phút. Người này sẽ rảnh lúc 130 hoặc 135 với xác suất tương ứng 3/4 và 1/4.")
    p(d,"Nếu người đó tiếp tục làm, lịch danh nghĩa chỉ dùng 360 − 135 − 5 = 220 phút. Khi thực hiện, nếu rảnh từ phút 130 thì có thể nhận việc ngay. Mô hình giả sử người có hẹn sẵn sàng được phục vụ sớm.")
    locked=CASE["problem"]["locked"]
    active=sum(q[-1] is None for q in locked)
    p(d,f"Trong ca 19727 thiếu người, có {len(locked)} hồ sơ đã khóa, gồm {len(locked)-active} hồ sơ đã xong và {active} đang làm. Trưởng ca còn quyền xếp {CASE['n']-len(locked)} hồ sơ. Hồ sơ 26 ở trang 8 thuộc nhóm này.")
    caption(d,"Nguồn  /  research/shift_assignment/market.py, CONTRACT.md và METHODS.md, mục 2. Thời điểm tính bằng phút kể từ đầu ca.")


def rules(d):
    page(d,"Giờ hẹn bắt đầu và hạn hoàn tất")
    p(d,"Một hồ sơ hẹn bắt đầu ở phút 230, hạn hoàn tất ở phút 480. Nếu xử lý từ phút 270 đến 290, hồ sơ vẫn đúng hạn nhưng người có hẹn đã phải đợi thêm 40 phút. Trong hai kiểu trễ, chỉ trễ hạn hoàn tất làm giảm điểm chính. Phần hậu kiểm mới tính độ trễ so với giờ hẹn.")
    sub(d,"Sổ điểm cho toàn ca")
    p(d,"Cộng giá trị của mọi hồ sơ hoàn tất rồi trừ bốn khoản dưới đây. Mỗi hồ sơ tồn có giá trị hoàn tất bằng 0. Tất cả số tiền là đồng mô phỏng, dùng để so sánh lịch, không phải khoản thu từ khách.")
    tab(d,["Khoản trừ","Khi nào tính","Mức trừ"],[
        ["Trễ hạn","Hoàn tất sau hạn nghiệp vụ.","40% giá trị, làm tròn xuống"],
        ["Bàn giao","Có chủ quan hệ cũ và người thực hiện khác chủ đó.","18.000 đồng"],
        ["Cập nhật hẹn","Đã hẹn nhưng đổi người thực hiện hoặc hủy. Tính một lần.","6.000 đồng"],
        ["Tồn cuối ca","Chưa phục vụ lúc đóng ca, kể cả khi hạn nằm sau phút 360.","8.000 đồng"]],
        [1.38,3.34,1.78],"Bốn khoản trừ trên mỗi hồ sơ",set())
    p(d,"Đổi giờ mà giữ người không phát sinh phí cập nhật. Chủ quan hệ cũ có thể khác người được hẹn, nên cùng một hồ sơ có thể chịu cả phí bàn giao và phí cập nhật hẹn.")
    sub(d,"Quy tắc an toàn khi đến lượt")
    p(d,"Gọi p là số phút gốc cộng cảnh báo chậm nếu có. Lúc rảnh t, chỉ nhận nếu t + p + 5 ≤ 360. Nếu thiếu phút, để hồ sơ đó chờ rồi xét việc tiếp. Khi lập kế hoạch chỉ chừa 5 phút cuối mỗi người, nên vẫn có thể phải bỏ qua một việc khi nhiều việc trước kéo dài.")
    p(d,"Ví dụ, nếu còn 25 phút thì một việc dự kiến 20 phút vẫn được nhận. Khi chỉ còn 20 phút, phải bỏ qua việc đó nhưng vẫn có thể nhận việc dự kiến 15 phút ngay sau nó.")
    caption(d,"Nguồn  /  PROTOCOL.md, scoring.py và docs/shift/model.js. Ví dụ 270–290 là giả định minh họa với giờ hẹn và hạn của hồ sơ 26, ca 19727 thiếu người.")


def model(d):
    page(d,"Cận trên áp dụng cho điểm nào?")
    p(d,"Hai lịch cùng tính các khoản trừ và cùng chịu giới hạn kỹ năng, vùng và quỹ phút. Cả hai chỉ được chọn lại phần chưa bắt đầu. Chênh lệch trong báo cáo luôn lấy lịch theo thời lượng trừ lịch theo hạn, trừ khi nêu rõ đối chứng khác.")
    tab(d,["Đại lượng","Thời lượng dùng để chấm","Phần được tính"],[
        ["Danh nghĩa","Số phút trung tâm, bắt đầu từ lúc rảnh muộn nhất.","Việc chưa bắt đầu"],
        ["Kỳ vọng","Xét từng giờ rảnh có thể xảy ra và xác suất hoàn tất hoặc bị chặn.","Việc chưa bắt đầu"],
        ["Điểm thực hiện","Thời lượng đã rút trong mô phỏng, chỉ mở khi thực hiện.","Cả ca, gồm việc đã khóa"]],
        [1.32,3.24,1.94],"Ba thước đo bằng đồng",set())
    sub(d,"Lịch theo hạn hẹn (reference)")
    p(d,"“Hạn” ở đây là hạn hoàn tất. Bài toán nguyên chọn người và nhóm dự kiến kịp hạn. Với mỗi người, tổng phút của nhóm kịp hạn đến mốc d không được vượt thời gian từ lúc rảnh đến d. Vì mọi việc đã sẵn sàng, xếp nhóm này theo hạn tăng dần sẽ giữ từng mốc. Nhóm còn lại xếp sau.")
    p(d,"Để tính cận, lấy B là điểm khi để toàn bộ phần dư chờ. Gán giá λ không âm cho mỗi việc. Từng người tự chọn lịch tốt nhất sau khi trừ giá, được lợi ích F so với để chờ. Tính giá và F theo phần nghìn đồng.")
    p(d,"Cận U = B + ⌊(tổng λ + tổng F) / 1.000⌋. Mỗi lịch hợp lệ trừ giá một việc tối đa một lần, nên cộng lại mọi giá sẽ bù đủ. Lấy cận thấp hơn giữa U và cận xét từng việc riêng. Chạm cận chỉ chứng nhận tối ưu danh nghĩa.")
    sub(d,"Lịch theo thời lượng (candidate)")
    p(d,"Từ xác suất rảnh tại từng phút, tính xác suất nhận, trễ hoặc bỏ qua việc tiếp theo. Chọn lịch tốt nhất theo kỳ vọng từng vùng trong ba lịch đầu vào, rồi thử đổi thứ tự, chuyển người, thêm hoặc rút việc. Chỉ nhận bước tăng kỳ vọng theo mô hình độc lập. Tối đa 4 lượt mỗi vùng, 2.000 cách mỗi lượt. Cách tìm này có thể bỏ sót lịch tốt hơn.")
    caption(d,"Nguồn  /  METHODS.md, mục 3–5. Bộ kiểm tính lại cận bằng quy hoạch động theo hạn và quỹ phút. Ba lịch đầu vào được đối chiếu tại trang 7.")


def hand(d):
    page(d,"Tự tính hai thứ tự trong ca 60 phút")
    p(d,"Bài tính tay spill có một người, hai việc và chỉ trừ 40% giá trị khi hoàn tất muộn. Bắt đầu từ phút 0. Mỗi việc độc lập ngắn hơn 5 phút, đúng dự kiến hoặc dài hơn 5 phút với xác suất 1/5, 3/5 và 1/5. Vẫn phải kiểm tra đủ phút trước khi nhận việc.")
    tab(d,["Việc","Phút dự kiến","Hạn (phút)","Giá trị (đồng)"],
        [[a,j["minutes"],j["due"],n(j["value"])] for a,j in zip("AB",spill["problem"]["jobs"])],
        [1.2,1.7,1.5,2.1],"Dữ kiện ca spill")
    sub(d,"Nếu xếp theo hạn, làm B rồi A")
    p(d,"B luôn kịp. Nếu B mất 35 phút, chỉ còn 25 phút nên không đủ 30 phút an toàn để nhận A. Nếu B mất 25 hoặc 30 phút thì A luôn kịp. Kỳ vọng bằng 50.000 + 4/5 × 100.000 = 130.000 đồng.")
    sub(d,"Nếu làm A rồi B")
    p(d,"A luôn kịp. Khi A mất 20 phút, B luôn kịp. Khi A mất 25 phút, B chỉ trễ nếu mất 35 phút, khi đó giá trị B còn 30.000 đồng. Khi A mất 30 phút, B bị chặn vì cần 35 phút an toàn.")
    p(d,"Kỳ vọng bằng 100.000 + 1/5 × 50.000 + 3/5 × (4/5 × 50.000 + 1/5 × 30.000) = 137.600 đồng. Hãy chốt thứ tự trước khi xem thời lượng đã rút.")
    tab(d,["Thứ tự","Danh nghĩa","Kỳ vọng","A mất 30, B mất 25 phút"],
        [[label,n(spill["decisions"][k]["nominal"]),n(spill["decisions"][k]["expected"]),
          n(spill["methods"][k]["score"])] for k,label in [(H,"B rồi A"),(T,"A rồi B")]],
        [1.11,1.45,1.24,2.7],"Đồng trên ca spill")
    p(d,"Ở lần rút này, B rồi A kết thúc ở phút 55. Làm A trước khiến B bị chặn. Ta mất 50.000 đồng vì chưa thể biết B sẽ chỉ mất 25 phút. Hai lịch cùng chạm cận danh nghĩa 150.000 đồng.")
    p(d,"Thứ tự A rồi B hơn 7.600 đồng về kỳ vọng vì tránh để việc giá trị lớn ở cuối hàng. Lợi ích này là bình quân có trọng số của chín cặp thời lượng, trong đó vẫn có những cặp làm phương án này thua.")
    caption(d,"Đối chiếu  /  python -B -m research.shift_assignment example spill. Bảng tính bằng đồng. Đề tay nằm ngoài 30 hạt phát triển.")


def outcomes(d):
    page(d,"Thiếu người là phép so sánh chính")
    p(d,"Mỗi hạt tạo một ca, chấm hai lịch trên cùng thời lượng ẩn của từng hồ sơ. Đo lại 30 hạt dưới bốn tình huống. Không gộp thành 120 ca độc lập. Khi có cảnh báo chậm, cộng 5 phút cho mỗi việc chưa bắt đầu trước khi áp dụng nhiễu.")
    caption(d,"Số ca theo kết quả của lịch theo thời lượng so với lịch theo hạn",lead=True,size=12)
    chart(d,figures,1,height=2.38)
    tab(d,["Tình huống","Chênh bình quân","Khoảng mô tả 95%"],
        [[label,delta(SC[k]["paired"]["mean"])," đến ".join(f(x) for x in SC[k]["paired"]["descriptive_ci95"])]
         for label,k in zip(LABELS,SCENES)],[1.77,1.77,2.96],"Chênh điểm ròng bằng đồng mỗi ca")
    p(d,f"Bảng tính bằng đồng/ca. Hai đầu mút bằng trung bình ± t × độ lệch chuẩn của hiệu theo cặp / √30. Với 29 bậc tự do, t xấp xỉ {f(T975,5)}. Phép tính dùng t = {f(T975,15)} và chỉ làm tròn kết quả cuối. Khi thiếu người, độ lệch chuẩn xấp xỉ {f(PAIR['sd'])} đồng/ca và khoảng mô tả chứa 0.")
    p(d,f"Ca tốt nhất là {PAIR['best_seed']} ({delta(PAIR['max'],0)} đồng), ca xấu nhất là {PAIR['worst_seed']} ({delta(PAIR['min'],0)} đồng). Mẫu này đã dùng để phát triển, kể cả hạt 19701 dùng thử ban đầu. Các khoảng trên chỉ mô tả độ phân tán của ước lượng, chưa xác nhận lợi thế trên mẫu mới.")
    caption(d,"Nguồn  /  development/observations.csv, đối chiếu quality/shift_review/findings.json. Hai hàng cuối giữ cùng lịch và khác cách sinh thời lượng sau phút 125.")


def money(d):
    page(d,"Phần tăng đến từ giá trị hồ sơ")
    p(d,"Cộng sổ từng hồ sơ của 30 ca thiếu người. Hai cột giữa ghi giá trị hoàn tất và các khoản phí dưới dạng số dương. Cột cuối ghi tác động lên chênh lệch ròng nên phí tăng mang dấu âm. Đơn vị là đồng trên cả mẫu.")
    rows=[("Giá trị hoàn tất","gross"),("Trễ hạn","late_fee"),("Bàn giao","owner_fee"),
          ("Cập nhật hẹn","change_fee"),("Tồn cuối ca","queue_fee"),("Điểm ròng","score")]
    tab(d,["Khoản mục","Theo hạn","Theo thời lượng","Tác động"],
        [[label,n(total(H,k)),n(total(T,k)),delta((total(T,k)-total(H,k))*(1 if k in ("score","gross") else -1),0)]
         for label,k in rows],[1.92,1.55,1.72,1.31],"Tổng sổ tiền khi thiếu người")
    p(d,f"Tổng số hoàn tất tăng từ {n(total(H,'on_time')+total(H,'late'))} lên {n(total(T,'on_time')+total(T,'late'))}. Phần tăng gồm một hồ sơ đúng hạn và hai hồ sơ trễ. Đổi người đã hẹn tăng từ {total(H,'moves')} lên {total(T,'moves')}, hủy giảm ba hẹn. Phí của bốn lượt cập nhật tăng thêm bằng đúng số tiền tiết kiệm từ việc giảm tồn.")
    sub(d,"Lợi thế thu hẹp khi đối chứng mạnh hơn")
    tab(d,["Lịch dùng làm mốc","Cách xếp phần còn lại","Tăng (đồng/ca)"],
        [[label,why,delta(MAIN["mean_minus"][k])] for label,why,k in [
         ("Vá lịch cũ","Giữ việc còn phù hợp, rồi bổ sung.","baseline"),
         ("P07 gốc","Xét giá trị và phí bàn giao trong quỹ phút.","p07"),
         ("Theo hạn","Tính hạn hoàn tất và đủ bốn khoản trừ.","reference"),
         ("Chọn theo vùng","Chọn theo kỳ vọng từ ba lịch trên, chưa thử sửa.","screen")]],
         [1.58,3.37,1.55],"Lịch theo thời lượng trừ từng mốc",{2})
    p(d,f"So với lịch theo hạn, chọn theo vùng đóng góp {delta(MAIN['from_screening'])} đồng/ca. Các bước sửa tiếp theo đóng góp {delta(MAIN['mean_minus']['screen'])} đồng/ca. Chênh lệch so với vá lịch cũ còn bao gồm lợi ích của việc phân công lại.")
    caption(d,"Nguồn  /  observations.csv, trường policy và các cột gross, late_fee, owner_fee, change_fee, queue_fee, score. Các hiệu được tính trước khi làm tròn.")


def tail(d):
    page(d,"Ca 19727 thua vì thiếu 5 phút dự phòng")
    h,t=TAIL
    a,b=[CASE["decisions"][k] for k in (H,T)]
    p(d,f"Trong ca thiếu người này, hồ sơ 26 có hẹn lúc {h['appointment']} với nhân viên {h['booked']}, người phải nghỉ. Cả hai lịch chuyển hồ sơ sang nhân viên {h['scheduled']}. Hồ sơ cần {h['minutes']} phút theo dự kiến và có hạn hoàn tất ở phút {h['due']}. Ca vẫn đóng ở phút 360.")
    tab(d,["Chỉ tiêu","Theo hạn","Theo thời lượng"],[
       ["Khoảng xử lý dự kiến",f"{h['start_planned']}–{h['end_planned']}",f"{t['start_planned']}–{t['end_planned']}"],
       ["Phút rảnh khi đến lượt",h["start"],CASE["methods"][T]["items"][29]["end"]],
       ["Phút còn đến lúc đóng ca",360-h["start"],360-CASE["methods"][T]["items"][29]["end"]],
       ["Kết quả hồ sơ 26",f"Xong lúc {h['end']}","Không thể nhận"],
       ["Điểm hồ sơ 26 (đồng)",n(h["net"]),n(t["net"])],
       ["Điểm cả ca (đồng)",n(CASE["methods"][H]["score"]),n(CASE["methods"][T]["score"])]],
       [2.88,1.75,1.87],"Hồ sơ 26 và sổ cả ca")
    p(d,"Theo thời lượng, nhân viên 11 làm xong hồ sơ 29 ở phút 340. Chỉ còn 20 phút trong khi điều kiện nhận đòi 25 phút. Không được dựa vào việc hồ sơ 26 đã làm xong trong 20 phút ở lịch kia để bỏ quy tắc an toàn.")
    sub(d,"Đối chiếu từng đồng")
    p(d,f"Theo hạn, giá trị {n(h['gross'])} trừ {n(h['change_fee'])} cập nhật hẹn còn {n(h['net'])} đồng. Theo thời lượng, trừ {n(t['change_fee'])} cập nhật hẹn và {n(t['queue_fee'])} tồn thành {n(t['net'])} đồng. Đây là hồ sơ duy nhất đổi điểm ròng. Chênh cả ca bằng {delta(t['net']-h['net'],0)} đồng.")
    sub(d,"Dự báo trước khi mở kết quả")
    p(d,f"Cả hai lịch đạt {n(a['nominal'])} đồng danh nghĩa cho phần còn lại, cách cận {n(a['ceiling'])} đồng một khoảng {n(b['gap'])} đồng. Chênh kỳ vọng chưa làm tròn từng lịch là {delta(expectations['absence'][19727])} đồng. Kỳ vọng dương vẫn cho phép một lần thực hiện bị thua.")
    p(d,f"Tính trên 30 ca thiếu người, hiệu bình quân là {delta(MAIN['nominal_delta'])} đồng danh nghĩa và {delta(MAIN['expected_delta'])} đồng kỳ vọng cho phần còn lại. Sau thực hiện, hiệu bình quân cả ca là {delta(GAIN/N)} đồng. Điểm của các việc đã khóa triệt tiêu khi lấy hiệu.")
    caption(d,"Nguồn  /  development/records.zip, small-19727-absence.json, decisions và methods.items, mã 26, 29. Dùng lệnh đối chiếu ở trang 12.")


def promises(d):
    page(d,"Hậu kiểm giờ hẹn phát hiện điều gì?")
    p(d,f"Giữ nguyên {n(A['original_slots'])} hẹn gốc chưa bắt đầu tại phút 125 trong 30 ca thiếu người. Một hẹn bị ảnh hưởng nếu cuối ca chưa được phục vụ hoặc bắt đầu muộn hơn giờ hẹn trên 30 phút. Đúng 30 phút chưa tính. Tiêu chí này được đặt sau khi xem kết quả.")
    caption(d,"Số hẹn bị ảnh hưởng trên cùng tập hẹn gốc",lead=True,size=12)
    chart(d,figures,2,height=2.43)
    p(d,f"Lịch theo thời lượng giảm {slots[H][0]-slots[T][0]} hẹn hủy nhưng tăng {LATE} hẹn có phục vụ mà bắt đầu trễ. Tỷ lệ gộp lần lượt là {pct(slots[H][2]/A['original_slots'],2)} theo hạn và {pct(slots[T][2]/A['original_slots'],2)} theo thời lượng. Tỷ lệ gộp cho mỗi hẹn trọng số bằng nhau.")
    sub(d,"Đối chiếu từng hẹn với lịch mới theo thời lượng")
    tab(d,["Lịch theo hạn","Lịch mới đạt","Lịch mới không đạt"],[
        ["Đạt",n(A["original_slots"]-A["failed_both"]-A["restored"]-A["newly_failed"]),n(A["newly_failed"])],
        ["Không đạt",n(A["restored"]),n(A["failed_both"])]],
        [2.09,2.03,2.38],"Đối chiếu từng hẹn giữa hai lịch")
    p(d,f"Hẹn đạt khi được phục vụ và bắt đầu không quá 30 phút sau giờ hẹn. Có {A['restored']} hẹn được khắc phục nhưng {A['newly_failed']} hẹn khác phát sinh vấn đề. Trong {PAIR['wins']} ca thắng về điểm, {A['wins_with_more']} ca vẫn tăng số hẹn bị ảnh hưởng. Trưởng ca cần xem cụ thể những hẹn mới gặp rủi ro trước khi đồng ý chuyển lịch.")
    caption(d,"Nguồn  /  quality/shift_review/appointments.json và sổ hồ sơ. Bảng dùng trễ hoặc hủy. Tỷ lệ trung bình từng ca trong posthoc/README.md đặt trọng số khác.")


def price(d):
    page(d,"Mức phí nào làm đảo quyết định?")
    p(d,f"Hậu kiểm trên lịch đã chốt. Tổng lợi thế của lịch theo thời lượng là {n(GAIN)} đồng. Giả sử tính thêm c đồng cho mỗi hẹn bị ảnh hưởng ở cả hai lịch. Ta chỉ trừ phần chênh số hẹn khi tính hiệu. Xét hai cách định giá riêng biệt.")
    sub(d,"Nếu tính cả hủy lẫn trễ trên 30 phút")
    p(d,f"Có thêm {DIFF} hẹn bị ảnh hưởng. Hiệu mới bằng {n(GAIN)} − {DIFF} × c đồng. Mức hòa vốn xấp xỉ {f(GAIN/DIFF)} đồng/hẹn. Nếu tính nguyên đồng, từ {n(GAIN//DIFF+1)} đồng/hẹn thì lịch theo hạn có điểm cao hơn.")
    sub(d,"Nếu chỉ tính hẹn đã phục vụ nhưng trễ trên 30 phút")
    p(d,f"Không cộng khoản mới cho hẹn hủy. Hiệu còn {n(GAIN)} − {LATE} × c đồng, hòa vốn ở khoảng {f(GAIN/LATE)} đồng/hẹn. Vì số hủy giảm, bỏ phần đó khỏi phép so sánh khiến lợi thế mất sớm hơn, từ {n(GAIN//LATE+1)} đồng/hẹn.")
    caption(d,"Đối chiếu hai số nguyên sát điểm hòa vốn",lead=True,size=12)
    tab(d,["Phạm vi tính phí","Đồng/hẹn","Số hẹn tăng","Hiệu cả mẫu (đồng)"],
        [[label,n(c),k,delta(GAIN-k*c,0)] for label,k in [("Hủy hoặc trễ",DIFF),("Chỉ trễ",LATE)]
         for c in (GAIN//k,GAIN//k+1)],[1.88,1.19,1.31,2.12],"Độ nhạy sau quan sát")
    p(d,"Không cộng hai phép thử vì hẹn đã phục vụ trễ sẽ bị tính hai lần. Cũng cần kiểm tra phần thiệt hại nào đã nằm trong phí cập nhật, tồn hoặc trễ hạn hoàn tất. Các mức trên chỉ trả lời câu hỏi về hai lịch cố định, chưa xác định đơn giá bồi hoàn hay lịch tốt nhất khi thay giá.")
    p(d,f"Nếu giả định c bằng 12.500 đồng, lịch theo thời lượng vẫn hơn {n(GAIN-12500*DIFF)} đồng khi tính cả hủy và trễ, nhưng thua {n(12500*LATE-GAIN)} đồng khi chỉ tính trễ. Cùng một đơn giá, cách quy định đối tượng được bồi hoàn có thể đảo lựa chọn.")
    caption(d,"Nguồn  /  quality/shift_review/appointments.json, score_gain và extra. Trường hợp chỉ tính trễ dùng research/shift_assignment/posthoc/README.md, mục 1.")


def dependence(d):
    page(d,"Khi nhiều hồ sơ cùng kéo dài")
    p(d,"Trong cả hai tình huống chậm, người xếp chỉ thấy cảnh báo cộng 5 phút. Mỗi việc chưa bắt đầu vẫn có cùng phân phối thời lượng. Nếu cả vùng cùng gặp nhiễu +5 phút, các lần kéo dài dồn lên cùng người. Những việc cuối hàng dễ bị chặn đồng thời.")
    sub(d,"Hậu kiểm trên cùng 30 cặp lịch đã chốt")
    tab(d,["Cách tính hiệu","Bình quân (đồng/ca)","Ca 19721 (đồng)"],[
       ["Kỳ vọng độc lập",delta(RISK["independent_mean"]),delta(expectations["cluster"][19721])],
       ["Kỳ vọng chung theo vùng",delta(RISK["common_mean"]),delta(Fraction(correlated[19721]["common"]))],
       ["Một lần rút theo vùng",delta(SC["cluster"]["paired"]["mean"]),delta(int(correlated[19721]["realized"]),0)]],
       [2.46,2.15,1.89],"Ba phép đo cho cặp chậm")
    p(d,"Hai hàng đầu thay giả định về phụ thuộc khi tính kỳ vọng. Hàng cuối dùng một lần thực hiện mỗi hạt. Ca 19721 đảo dấu ngay khi đổi giả định, trước khi biết kết quả thực hiện. Chênh giữa hai hàng cuối còn chịu biến động của lần rút cụ thể.")
    sub(d,"Ba ca đảo dấu kỳ vọng")
    tab(d,["Hạt","Độc lập (đồng)","Chung vùng (đồng)","Xác suất thua"],
        [[seed,delta(Fraction(correlated[seed]["independent"])),delta(Fraction(correlated[seed]["common"])),
          pct(Fraction(correlated[seed]["loss"]),2)] for seed in RISK["reversals"]],
        [1.05,1.71,2.05,1.69],"Xác suất thua có điều kiện dưới nhiễu chung")
    p(d,"Để tính xác suất thua, xét các giờ rảnh còn có thể của việc dở và ba mức nhiễu chung từng vùng. Chấm hai lịch trên cùng một nhánh, rồi ghép phân phối hiệu giữa các vùng độc lập. Xác suất trong bảng có điều kiện theo từng ca.")
    p(d,f"Với 19721, nếu mỗi ca chọn cơ chế chung với xác suất q, còn lại chọn độc lập, kỳ vọng hòa khi q xấp xỉ {pct(Fraction(correlated[19721]['threshold']),2)}. Đây là phép thử độ nhạy. Dữ liệu chưa cho biết q thực tế.")
    caption(d,"Nguồn  /  posthoc/correlation.csv và quality/shift_review/cluster.csv. Trộn hai cơ chế trên cả ca. q không phải hệ số tương quan.")


def audit_page(d):
    page(d,"Trước khi cho phép đổi lịch")
    p(d,"Khi đề xuất tốt hơn về điểm, trưởng ca vẫn cần biết hồ sơ nào bị đẩy xuống cuối hàng và liệu còn đủ thời gian cho việc cuối nếu cả vùng cùng chậm.")
    sub(d,"Kiểm tra không nhìn trước")
    p(d,"Bộ xếp chỉ nhận trạng thái tại mốc chốt. Thử đưa hạt, tên kịch bản hoặc thời lượng ẩn vào đầu vào phải bị từ chối. Kiểm thử còn chặn lời gọi bộ sinh và bộ chấm lúc xếp, thay giờ kết thúc chưa lộ và buộc lỗi nếu đọc thời lượng việc đã bị chặn.")
    p(d,"Có 30 cặp tình huống chậm và 2 cặp đo tải cùng trạng thái, lịch và bằng chứng cận. Hệ thống dùng lại quyết định cho tình huống theo vùng. Đây là kiểm tra cùng thông tin, không phải 32 lần giải lại độc lập.")
    tab(d,["Đối chiếu lưu trữ","Phạm vi và kết quả"],[
       ["Dữ liệu phát triển","120 lượt × 5 lịch kể cả bước chọn theo vùng, tạo 600 dòng điểm. Tách 8 lượt đo tải."],
       ["Kiểm chéo","128 bản ghi, 96 lần lập lịch. Không có vi phạm cứng hoặc phút vượt ca trong sổ."],
       ["Cận và giới hạn",f"Trong 30 ca thiếu người, chỉ ca 19730 chạm cận danh nghĩa. Lịch theo hạn và bước chọn theo vùng cho cùng một lịch, cùng đạt {n(case(19730)['diagnostics']['screen']['nominal'])} đồng. Lịch theo thời lượng không chạm cận ở ca nào."]],[1.92,4.58],"Phạm vi kiểm chứng",set())
    sub(d,"Điều kiện cho lần đánh giá kế tiếp")
    p(d,"Kiểm tra người có hẹn có thể đến sớm hay không, thời lượng có thực sự bị chặn ở mức dự kiến cộng 5 phút và khi nào bắt buộc bàn giao việc dở. Nếu thiếu một điều kiện an toàn, dừng áp dụng quy tắc hiện tại.")
    p(d,"Chốt trước giới hạn hủy, trễ và mức thiệt hại, sau đó đánh giá trên các ca mới tách theo thời gian. Báo riêng ca xấu nhất và mức đồng biến theo vùng. Không dùng cùng 30 hạt để xác nhận lại quyết định.")
    caption(d,"Kiểm tại gốc kho với Python theo requirements.lock  /  quality/shift_review/test_review.py")
    caption(d,"python -B -m quality.shift_review --check")
    caption(d,"python -B -m quality.shift_review --case 19727 absence")


PAGES=(opening,clock,rules,model,hand,outcomes,money,tail,promises,price,dependence,audit_page)


def build():
    doc=template()
    doc.styles["Normal"].font.size=Pt(12.5)
    doc.styles["Heading 2"].font.size=Pt(14)
    doc.styles["Normal"].paragraph_format.line_spacing=1.16
    doc.core_properties.title=TITLE
    doc.core_properties.subject="P07, chốt lịch trong ca, kiểm điểm ròng và độ ổn định của hẹn"
    doc.sections[0].footer.paragraphs[0].runs[0].text="Retail Decision Lab     /     P07     Đổi lịch trong ca     /     Trang "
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
                wb.active["A1"]="Tình huống" if name.endswith("1.xlsx") else "Nhóm hẹn"
                blob=BytesIO()
                wb.save(blob)
                data=clean(blob)
            dest.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED)
    return result.getvalue()



def numbers(text):
    return re.findall(r"[+−]?[0-9]+(?:[.,][0-9]+)*%?",text)


def manifest(data):
    from docx import Document
    doc=Document(BytesIO(data))
    headings=[x.text for x in doc.paragraphs if x.style.name in ("Title","Heading 1")]
    need(len(headings)==len(PAGES)==12 and len(doc.tables)==15 and len(doc.inline_shapes)==2,"Cấu trúc")
    need(doc.sections[0].header.paragraphs[0].text==NOTICE,"Thiếu nhãn")
    finding,app=Q+"findings.json",Q+"appointments.json"
    protocol,methods,contract=R+"PROTOCOL.md",R+"METHODS.md",R+"CONTRACT.md"
    obs,records=D+"observations.csv",D+"records.zip"
    spec=[
      ([protocol,obs,finding,app], "absence. Tổng điểm chia 30, cộng on_time, đếm hẹn gốc chưa bắt đầu bị ảnh hưởng. Khoảng t mô tả như trang 6.",1),
      ([protocol,contract,methods,R+"market.py",records], "small, problem.cut, horizon, staff, absent, locked. Ví dụ 20 phút từ 110 loại nhánh kết thúc đúng 125. Quỹ phút = 360 − 135 − 5.",1),
      ([protocol,R+"scoring.py","docs/shift/model.js",records], "problem.late_pct, jobs[].switch, change_fee, queue_fee. small-19727-absence, hồ sơ 26. Phút 270 và 290 chỉ minh họa.",1),
      ([methods,R+"nominal.py",R+"plan.py",R+"search.py"], "Mục 3–5. min(independent, empty + floor((sum(prices)+sum(staff))/scale)). Cận không bao gồm phần khóa.",1),
      (["docs/shift/cases.js",R+"market.py",protocol], "spill, việc A=0, B=1. Duyệt 3 × 3 nhiễu theo trọng số 1, 3, 1. So với trường hợp thực hiện A=30 B=25.",2),
      ([protocol,D+"summary.json",obs,finding,Q+"panel.py"], "Theo scenario, lấy hiệu score theo cặp. Trung bình ± t(0,975,29) × sd / √30. Tính với 2,045229642132703, hệ số 2,04523 chỉ để minh họa. Đếm dấu từng hiệu.",1),
      ([obs,records,finding], "absence, tổng gross trừ bốn phí, cộng on_time, late, moves, cancelled. Bảng sau là hiệu so từng policy chia 30. screen trừ reference đo phần chọn vùng.",2),
      ([records,contract,finding], "small-19727-absence, items[26], items[29], decisions và score. Kỳ vọng tính phân số theo routes trước khi lấy hiệu. Bình quân theo scenarios.absence.nominal_delta, expected_delta và paired.mean.",1),
      ([records,app,P+"summary.json",P+"README.md"], "absence, phase=pending có booked. Đếm start trống hoặc start > appointment + 30. Ghép cùng hạt và id. Tỷ lệ gộp tính trên tổng hẹn.",1),
      ([app,records,P+"README.md"], "score_gain − k × c. k là chênh tổng ảnh hưởng hoặc chỉ chênh trễ. Thử hai số nguyên kề điểm hòa vốn và minh họa c=12500.",1),
      ([records,Q+"cluster.csv",P+"correlation.csv",P+"README.md",finding], "cluster. Tái tính trung bình từ giờ rảnh và nhiễu từng việc so với nhiễu chung. Cột loss từ phân số hậu kiểm. threshold = independent / (independent − common).",2),
      ([Q+"test_review.py",Q+"README.md",D+"manifest.json",records,obs,finding], "Ghép slowdown và cluster theo cỡ và hạt. counts, scenarios.absence.bound_met. Lọc đủ 5 dòng mỗi ca trong absence. Hai dòng BOUND_MET ở 19730 có decisions.reference = diagnostics.screen, cùng 2.037.058 đồng danh nghĩa.",1)]
    sources=sorted({key for paths,_,_ in spec for key in paths})
    result=dict(notice=NOTICE,phase="development",docx_sha256=sha256(data).hexdigest(),
        units="đồng mô phỏng, phút từ đầu ca. Mẫu chính small, 19701–19730",
        scenario_order=list(SCENES),main_pair=[T,H],difference="candidate trừ reference khi không nêu mốc khác",
        hashes="SHA-256, văn bản chuẩn hóa CRLF thành LF, tệp ZIP giữ nguyên",
        sources={key:fingerprint(key) for key in sources},pages=[])
    texts=[]
    for para in doc.paragraphs:
        if para.style.name in ("Heading 1","Title"):
            texts.append([])
        texts[-1].append(para.text)
    idx=0
    for i,(paths,locator,count) in enumerate(spec,1):
        entry=dict(page=i,prose_numbers=numbers(" ".join(texts[i-1])),heading=headings[i-1],sources=paths,locator=locator,
            tables=[[[c.text for c in row.cells] for row in t.rows] for t in doc.tables[idx:idx+count]])
        if i in (6,9):
            title,_,names,groups,values,*_=figures()[1 if i==6 else 2]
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
                want=Counter(desc["prose_numbers"])
                for t in desc["tables"]:
                    for row in t:
                        for val in row:
                            want.update(numbers(val))
                missing=want-Counter(numbers(txt))
                need(not missing,f"Số trong trang {i} {missing}")
                for t in desc["tables"]:
                    for row in t[1:]:
                        for val in row:
                            if val and val[0] in "0123456789+−" and " " not in val:
                                need(val in txt,f"Thiếu ô trang {i} {val}")
                for values in desc.get("chart",{}).get("series",{}).values():
                    need(all(str(v) in txt.split() for v in values),f"Cột trang {i}")
        print("PDF 12 trang, tiêu đề, số trang, nhãn mô phỏng, ô số và nhãn cột khớp.")
    print("OK 128 bản ghi, 600 dòng điểm, 15 bảng, 2 biểu đồ và 2 sổ Excel.")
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
