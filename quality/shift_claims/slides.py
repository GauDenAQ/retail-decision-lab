"""Read the slide deck and speaker notes independently of their construction."""

from fractions import Fraction as F
from zipfile import ZipFile

from .data import A, R, NOTICE, POLICIES, SCENES, require
from .office import chart, scope, slides
from .words import (amount, appointment_chart, cluster, equal_table, extra,
                    flips, impacts, mean_ev, n, part, sign, versus)


def slide_tables(book):
    case = book["example"]
    x, y = case["ref"],case["candidate"]
    fee = amount(book,"score")
    old,new = book["repeats"]
    names = ("Nghỉ đột xuất","Thông thường","Chậm độc lập theo việc","Chậm chung theo vùng")
    stats = book["stats"]
    yield 3, [
        ["Tình trạng khi chốt","Trưởng ca xử lý thế nào?"],
        ["Đã xong, kể cả đúng phút 125","Giữ nguyên người và giờ thực hiện."],
        ["Đang làm từ trước phút 125","Để người cũ làm nốt. Người xin nghỉ sẽ dừng sau đó."],
        ["Chưa bắt đầu","Đổi thứ tự, giao người cùng vùng đủ kỹ năng hoặc để chờ."],
    ]
    yield 4, [
        ["Cách xếp","Theo hạn hẹn","Theo thời lượng"],
        ["Thời gian xử lý","Dùng số phút dự kiến cho mỗi việc.",
         "Xét lệch -5, 0 hoặc +5 phút với xác suất lần lượt 20%, 60% và 20%."],
        ["Cách chọn","Tìm người và thứ tự để tăng điểm theo số phút dự kiến.",
         "Ghép lịch theo vùng, rồi thử đổi người hoặc thứ tự để tăng kỳ vọng."],
        ["Điều phải kiểm","Khi đến lượt, phải còn đủ phút cho trường hợp dài nhất.",
         "Cùng điều kiện nhận việc và cùng mức phí."],
    ]
    yield 6, [
        ["Phép đo","Phạm vi tính","Bình quân (đồng/ca)"],
        ["Điểm danh nghĩa","Việc chưa bắt đầu, mỗi việc mất đúng số phút dự kiến.",
         sign(F(amount(book,"nominal"),30),2)],
        ["Kỳ vọng mô hình","Việc chưa bắt đầu, lấy trung bình theo xác suất thời lượng độc lập.",
         sign(mean_ev(book,"absence"),2)],
        ["Điểm sau thực hiện","Toàn ca, kể cả việc đã khóa và hồ sơ tồn.",sign(versus(book,R),2)],
    ]
    yield 7, impacts(book,["Khoản thay đổi","Tác động (đồng)","Giá trị hồ sơ đã hoàn tất",
        "Phạt hoàn tất trễ hạn","Phí đổi chủ quan hệ","Phí đổi hoặc hủy hẹn","Chi phí hồ sơ tồn",
        "Chênh lệch ròng"])
    yield 9, [
        ["Hồ sơ 26","Theo hạn hẹn","Theo thời lượng"],
        ["Dự kiến xử lý",*[f"Phút {z['start_planned']}-{z['end_planned']}" for z in (x,y)]],
        ["Khi đến lượt",f"Làm từ phút {x['start']} đến {x['end']}.",
         f"Phút {case['free']} mới rảnh. Còn {360-case['free']} phút, cần ít nhất {y['minutes']+5} phút."],
        ["Kết quả","Hoàn tất đúng hạn","Để lại hàng chờ"],
        ["Ròng của hồ sơ",sign(x["net"])+" đồng",sign(y["net"])+" đồng"],
    ]
    yield 11, [
        ["Những hẹn nhận bù","Tăng thêm","Mức hòa (đồng/hẹn)","Bắt đầu thua (đồng/hẹn)"],
        *[[label,n(q)+" hẹn",n(F(fee,q),2),n(fee//q+1)] for label,q in zip(
           ("Hủy hoặc trễ trên 30 phút","Đã phục vụ nhưng bắt đầu trễ trên 30 phút"),extra(book),strict=True)],
    ]
    yield 12, [
        ["Tình huống","Chênh (đồng/ca)","Khoảng t 95% (đồng/ca)","Thắng / hòa / thua"],
        *[[name,sign(stats[k]["mean"],2),sign(stats[k]["low"])+" đến "+sign(stats[k]["high"]),
           " / ".join(map(str,stats[k]["counts"]))] for name,k in zip(names,SCENES,strict=True)],
    ]
    yield 13, [
        ["Thước đo ở ca 19721","Chênh lệch (đồng)"],
        *[[label,sign(v,2 if i<2 else 0)] for i,(label,v) in enumerate(zip(
            ("Kỳ vọng khi từng việc biến động độc lập","Kỳ vọng khi cả vùng cùng biến động",
             "Một lần thực hiện đã lưu với nhiễu vùng"),cluster(book,19721),strict=True))],
    ]
    yield 15, [
        ["Điểm toàn ca (đồng)","Sổ gốc","Lần giải thứ tư","Thay đổi"],
        *[[label,n(before),n(after),sign(after-before)]
          for label,before,after in zip(("Theo hạn hẹn","Theo thời lượng","Chênh giữa hai lịch"),
            [*old, old[1]-old[0]],[*new,new[1]-new[0]],strict=True)],
    ]


def slide_charts(book):
    yield 5, [
        ["Phép đo","B trước, theo hạn hẹn (nghìn đồng)","A trước, theo thời lượng (nghìn đồng)"],
        *[[label,*[book["spill"][k][i]/1000 for k in (R,A)]]
          for i,label in enumerate(("Kỳ vọng","Khi A mất 30 phút, B mất 25 phút"),1)],
    ]
    yield 8, [
        ["Đối chứng","Điểm tăng so với từng lịch (đồng/ca)"],
        *[[label,round(versus(book,k))] for label,k in zip(
            ("Vá lịch cũ","P07 gốc","Theo hạn hẹn","Chỉ ghép vùng"),POLICIES[:-1],strict=True)],
    ]
    yield 10, appointment_chart(book,ppt=True)


def narratives(book):
    stats = book["stats"]["absence"]
    old,new = (book["total"][k] for k in (R,A))
    gross = amount(book,"score")
    win,tie,loss = stats["counts"]
    q,h = extra(book)
    ap,case = book["compare"],book["example"]
    before,after = book["repeats"]
    dr,da = [a-b for b,a in zip(before,after,strict=True)]
    names = flips(book)
    require(len(names)==3 and [k for k,s in book["stats"].items()
                              if s["low"]<=0<=s["high"]]==["absence"], "deck interval or reversal")
    require(amount(book,"on_time")==1 and amount(book,"queued")==-3 and
            amount(book,"change_fee")==4*6000 and amount(book,"cancel")==-3, "deck prose quantities")
    reversal = f"{names[0]}, {names[1]} và {names[2]}"
    # Each pair refers to slide text and its actual notes, excluding the source list.
    yield 1, ["phút 125","cả ca 360 phút"], ["một hồ sơ đang xử lý"]
    yield 2, [
        "Chưa đủ căn cứ",f"thêm {q} hẹn",f"{sign(stats['mean'],2)} đ/ca",
        f"t 95% mô tả chênh lệch từ {sign(stats['low'],2)} đến {sign(stats['high'],2)} đồng/ca",
        "chứa 0",f"{win} thắng, {tie} hòa, {loss} thua","30 ca có người nghỉ",
        "144 hồ sơ và 12 chuyên viên ở 4 vùng",
    ], ["mỗi vùng có một người nghỉ","một hồ sơ hoàn tất đúng hạn","sau khi đã xem kết quả"]
    yield 3, ["Phút 125","360 phút","Nhân viên 3 nhận hồ sơ 122 từ phút 115"], [
        "Mở ca 19727","chưa biết giờ kết thúc","20 và 25 phút là 3/4 và 1/4"]
    yield 4, ["20 phút chỉ được bắt đầu khi còn ít nhất 25 phút"], [
        "“Theo hạn hẹn” là reference","“Theo thời lượng” là candidate","bốn lượt",
        "mỗi lượt thử tối đa 2.000 cách","Không có chứng minh tối ưu kỳ vọng toàn cục"]
    yield 5, ["ca 60 phút","A dự kiến 25 phút, hạn 60","B dự kiến 30 phút, hạn 55",
              "biểu đồ là nghìn đồng","B cần dự phòng 35 phút","B xong ở phút 25",
              "xong ở phút 55"], [
        "100 nghìn và B 50 nghìn","phạt trễ 40%","xác suất 1/5, 3/5 và 1/5",
        f"150 - 100/5 = {n(book['spill'][R][1]/1000)} nghìn",
        f"150 - 50/5 - 20 × 3/25 = {n(book['spill'][A][1]/1000,1)} nghìn"]
    yield 6, ["Cận danh nghĩa chỉ áp dụng cho việc chưa bắt đầu",
              "điểm lịch theo thời lượng trừ điểm lịch theo hạn hẹn"], [
        "phần nghìn đồng","B + floor((Σ pᵢ + Σ Vⱼ) / 1.000)","B tính bằng đồng",
        "hai dòng reference và screen ở ca 19730 cùng chạm cận 2.037.058 đồng",
        "một lịch trùng nhau, kể cả thứ tự và hàng chờ","Lịch theo thời lượng không chạm cận ở ca nào",
        "20 phút, hạn 15, giá 100.000 đồng, ca 25 phút",
        "tối đa 60.000 đồng","1/5 xong đúng hạn nên kỳ vọng 68.000 đồng"]
    yield 7, [f"Khoản tăng {n(gross)} đồng",f"{n(gross)} đồng chia cho 30 ca",
              f"mức tăng {n(versus(book,R),2)} đồng/ca"], [
        "40% giá trị hồ sơ, làm tròn xuống đồng","tốn 18.000 đồng",
        "hủy hoặc đổi người tốn 6.000 đồng một lần","hồ sơ tồn tốn 8.000 đồng",
        "bốn lần cập nhật hẹn và giảm ba hồ sơ tồn"]
    yield 8, ["bình quân 30 ca có người nghỉ (đồng/ca)",f"đạt {n(F(new['score'],30))} đồng/ca",
              f"mức tăng là {n(versus(book,'baseline'))} đồng/ca",
              f"mức tăng còn {n(versus(book,R),2)} đồng/ca"], [
        "đối chứng chính đã chọn trước",
        f"ghép vùng tăng {n(versus(book,R)-versus(book,'screen'),2)} đồng/ca",
        f"tiếp tăng thêm {n(versus(book,'screen'),2)} đồng/ca"]
    yield 9, [f"khoản thua {n(case['points'][0]-case['points'][1])} đồng","Ca 19727",
              "hồ sơ 26 từ nhân viên 3 sang nhân viên 11"], [
        "hẹn ở phút 230",f"phần còn lại {n(case['nominal'])} đồng",
        f"hơn {n(book['expected'][19727,'absence'],2)} đồng về kỳ vọng trước khi làm tròn",
        "Hồ sơ 29 của nhân viên 11 dự kiến xong ở phút 335 nhưng thực tế xong ở phút 340",
        f"thu {n(case['ref']['gross'])} đồng rồi trừ 6.000 đồng", "phí tồn 8.000 đồng",
        f"So {case['n']-1} hồ sơ còn lại cho thấy ròng từng hồ sơ đều bằng nhau"]
    yield 10, [f"Trong {n(ap['denominator'])} hẹn, số hẹn bất lợi tăng từ {old['bad']} lên {new['bad']}",
               "muộn quá 30 phút",f"Thêm {q} hẹn bất lợi",
               f"giảm {old['cancel']-new['cancel']} hẹn hủy nhưng tăng {h} hẹn"], [
        "Nếu trễ đúng 30 phút thì chưa tính",f"Cùng {ap['both']} hẹn bất lợi",
        f"khắc phục {ap['restored']} hẹn nhưng phát sinh {ap['newly_failed']} hẹn",
        f"Chênh {q} trên mẫu gộp {n(ap['denominator'])} hẹn là {n(F(100*q,ap['denominator']),2)} điểm phần trăm",
        f"Trong {win} ca thắng về tiền có {ap['wins_with_more']} ca tăng số hẹn bất lợi",
        "Không coi từng hẹn là một phép thử độc lập"]
    yield 11, ["Hậu kiểm trên lịch giữ nguyên","chưa có dữ liệu để định giá"], [
        f"còn {n(gross)} - {q}c đồng",f"còn {n(gross)} - {h}c đồng",
        f"Với 13.000 đồng mỗi hẹn bất lợi, tổng chênh lệch âm {n(13000*q-gross)} đồng",
        "Không cộng hai mức bù này"]
    yield 12, ["30 ca phát triển","Khoảng t 95% dùng hệ số xấp xỉ 2,04523",
               "Chỉ khoảng của ca nghỉ đột xuất chứa 0"], [
        "30 hạt từ 19701 đến 19730","Không gộp thành 120 ca độc lập",
        "29 bậc tự do, hệ số t xấp xỉ 2,04523","Khi tính dùng đủ 2,045229642132703",
        "chưa hiệu chỉnh nhiều phép so sánh","không xác nhận lợi ích ngoài mẫu",
        "thêm 5 phút dự kiến","Các quyết định giống nhau giữa hai dòng"]
    yield 13, ["Hậu kiểm ca 19721","Trong 30 ca",reversal], [
        "1/5, 3/5, 1/5 cho sai lệch -5, 0, +5 phút",
        f"thua ở ca 19721 bằng {n(book['shared'][19721][1]*100,5)}%",reversal,
        "Không suy ra xác suất thua của ca mới"]
    yield 14, ["phút 15","phút 20 hoặc 25","32 cặp có cùng đầu vào","128 bản ghi",
               "600 dòng kết quả chính"], [
        "Bộ kiểm phải từ chối","30 ca chính và hai ca đo cỡ",
        "128 bản ghi, trong đó 96 lần lập lịch và 32 lượt dùng lại",
        "600 dòng của năm phương pháp trên 120 tình huống chính","dùng chung bộ sinh dữ liệu"]
    yield 15, [f"mức thua tăng thêm {n(dr-da)} đồng","ca 19701 có 288 hồ sơ khi chậm độc lập",
               "77 và 252 đổi chỗ giữa nhân viên 3 và 11"], [
        "năm lần cho mỗi ca","lần thứ tư đổi hồ sơ 77 từ người 11 sang 3",
        "hồ sơ 252 theo chiều ngược lại trong cả hai lịch","10.038.402 đồng",
        "9.918.559 và 9.879.942 đồng","Chưa tách được tác động của thời gian dừng",
        f"tăng {n(dr)} đồng còn lịch theo thời lượng tăng {n(da)} đồng",
        f"{n(da)} - {n(dr)} = {sign(da-dr)} đồng","chênh vẫn là +134.657 đồng"]
    yield 16, ["kết quả phát triển trên dữ liệu giả lập","Hạt 19701 đã xuất hiện",
               "Giữ lịch theo hạn hẹn làm đối chứng"], [
        "một tập ca mới","docs/shift/index.html","quality.shift_review --case 19727 absence",
        "research.shift_assignment.reliability.study","Không tự động điều phối hồ sơ thật"]


def check_slides(path, book):
    with ZipFile(path) as package:
        data = slides(package)
        require(len(data)==16, "slide count")
        matrices = dict(slide_tables(book))
        diagrams = dict(slide_charts(book))
        claims = {i:(body,notes) for i,body,notes in narratives(book)}
        require(len(claims)==16, "narrative coverage")
        names, books = [],[]
        cells = 0
        for i,(tables,body,notes,parts) in data.items():
            label = "slide "+str(i)
            require(len(tables)==int(i in matrices) and len(parts)==int(i in diagrams),
                    label+" exhibit count")
            require(NOTICE in body and notes.startswith("Notes ") and " Sources " in notes,
                    label+" missing notice, notes or sources")
            part(body,*claims[i][0])
            part(notes.split(" Sources ",1)[0],*claims[i][1])
            if tables:
                equal_table(tables[0],matrices[i],label)
                cells += sum(map(len,tables[0]))
            if parts:
                names.append(parts[0])
                books.append(chart(package,parts[0],diagrams[i]))
        scope(package,"ppt",names,books)
    return {"slides":len(data),"notes":len(claims),"tables":len(matrices),"cells":cells,
            "charts":len(names),"workbooks":len(books)}
