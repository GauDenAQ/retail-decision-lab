"""The saved Word cells, quantities, signs, denominators and two editable exhibits."""

from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction as F
import re
from statistics import mean
from zipfile import ZipFile

from .data import A, FEES, NAMES, POLICIES, R, SCENES, SEEDS, SIGNS, require
from .office import chart, scope, text, word


def n(x, digits=0):
    value = (Decimal(x.numerator)/Decimal(x.denominator) if isinstance(x,F) else Decimal(str(x)))
    rounded = value.quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)
    return format(rounded, f",.{digits}f").translate(str.maketrans(",.", ".,"))


def sign(x, digits=0):
    return ("+" if x>0 else "")+n(x,digits)


def paired_interval(stats):
    return n(stats["low"],2)+" đến "+n(stats["high"],2)


def part(source,*fragments):
    for s in fragments:
        token = re.escape(text(str(s)))
        require(re.search(r"(?<![\d,+.−-])"+token+r"(?!\d)",source)
                if token[:1].isdigit() else token and text(str(s)) in source, "missing claim: "+str(s))


def equal_table(matrix, expected, reference):
    require(len(matrix)==len(expected), f"{reference}: row count")
    for i, (actual, target) in enumerate(zip(matrix,expected,strict=True)):
        require(len(actual)==len(target), f"{reference}: column count")
        for j,(a,b) in enumerate(zip(actual,target,strict=True)):
            require(text(a)==text(b), f"{reference} ({i+1},{j+1}) expected {b!r} found {a!r}")


def amount(book, field):
    return book["total"][A][field]-book["total"][R][field]


def extra(book):
    return amount(book,"bad"),amount(book,"delay")


def versus(book, k):
    return F(book["total"][A]["score"]-book["total"][k]["score"],len(SEEDS))


def mean_ev(book, scene):
    return mean(book["expected"][seed,scene] for seed in SEEDS)


def flips(book):
    return [seed for seed in SEEDS if book["expected"][seed,"cluster"]*book["shared"][seed][0]<0]


def cluster(book, seed):
    return [book["expected"][seed,"cluster"], book["shared"][seed][0],
            book["scenarios"]["cluster"][seed][A]["score"]-book["scenarios"]["cluster"][seed][R]["score"]]


def impacts(book, labels):
    return [[labels[0],labels[1]], *[[field,sign(s*amount(book,k))]
        for field,k,s in zip(labels[2:],FEES,SIGNS,strict=True)]]


def appointment_chart(book,ppt=False):
    names = (["Tình trạng hẹn","Theo hạn hẹn (số hẹn)","Theo thời lượng (số hẹn)"],
             ["Hủy hẹn","Bắt đầu trễ trên 30 phút","Tổng hẹn bất lợi"]) if ppt else (
                ["Nhóm hẹn","Theo hạn","Theo thời lượng"],["Hủy","Trễ trên 30 phút","Tổng ảnh hưởng"])
    return [names[0], *[[caption,*[book["total"][method][field] for method in (R,A)]]
            for caption,field in zip(names[1],("cancel","delay","bad"),strict=True)]]


def matrices(book):
    old, new = (book["total"][k] for k in (R,A))
    ap = book["compare"]
    case = book["example"]
    x, y, free = case["ref"],case["candidate"],case["free"]
    stats = book["stats"]
    gain = amount(book,"score")
    shared = cluster(book,19721)
    means = [mean(group) for group in zip(*(cluster(book,i) for i in SEEDS),strict=True)]
    yield [
        ["30 ca thiếu người","Theo hạn","Theo thời lượng"],
        ["Điểm ròng bình quân (đồng/ca)",n(F(old["score"],30),2),n(F(new["score"],30),2)],
        ["Hoàn tất đúng hạn (hồ sơ)",n(old["on_time"]),n(new["on_time"])],
        ["Hẹn bị ảnh hưởng (hậu kiểm)",n(old["bad"]),n(new["bad"])],
    ]
    yield [
        ["Trạng thái","Thông tin có ở phút 125","Quyền điều chỉnh"],
        ["Đã xong","Biết giờ vào và ra, kể cả khi kết thúc đúng phút 125.",
         "Giữ nguyên người và giờ. Cộng điểm vào sổ cả ca."],
        ["Đang làm","Biết giờ bắt đầu và việc vẫn chưa xong. Giờ kết thúc còn ẩn.",
         "Giữ nguyên người. Người xin nghỉ làm nốt rồi rời ca."],
        ["Chưa bắt đầu","Biết kỹ năng, vùng, giá trị, hạn và hẹn gốc nếu có.",
         "Đổi thứ tự, đổi người đủ chuẩn trong vùng hoặc để chờ."],
    ]
    yield [
        ["Khoản trừ","Khi nào tính","Mức trừ"],
        ["Trễ hạn","Hoàn tất sau hạn nghiệp vụ.","40% giá trị, làm tròn xuống"],
        ["Bàn giao","Có chủ quan hệ cũ và người thực hiện khác chủ đó.","18.000 đồng"],
        ["Cập nhật hẹn","Đã hẹn nhưng đổi người thực hiện hoặc hủy. Tính một lần.","6.000 đồng"],
        ["Tồn cuối ca","Chưa phục vụ lúc đóng ca, kể cả khi hạn nằm sau phút 360.","8.000 đồng"],
    ]
    yield [
        ["Đại lượng","Thời lượng dùng để chấm","Phần được tính"],
        ["Danh nghĩa","Số phút trung tâm, bắt đầu từ lúc rảnh muộn nhất.","Việc chưa bắt đầu"],
        ["Kỳ vọng","Xét từng giờ rảnh có thể xảy ra và xác suất hoàn tất hoặc bị chặn.","Việc chưa bắt đầu"],
        ["Điểm thực hiện","Thời lượng đã rút trong mô phỏng, chỉ mở khi thực hiện.","Cả ca, gồm việc đã khóa"],
    ]
    yield [
        ["Việc","Phút dự kiến","Hạn (phút)","Giá trị (đồng)"],
        ["A","25","60","100.000"], ["B","30","55","50.000"],
    ]
    yield [
        ["Thứ tự","Danh nghĩa","Kỳ vọng","A mất 30, B mất 25 phút"],
        ["B rồi A", *map(n,book["spill"][R])], ["A rồi B", *map(n,book["spill"][A])],
    ]
    yield [
        ["Tình huống","Chênh bình quân","Khoảng mô tả 95%"],
        *[[name,sign(stats[key]["mean"],2),paired_interval(stats[key])]
          for name,key in zip(NAMES,SCENES,strict=True)],
    ]
    labels = ["Giá trị hoàn tất","Trễ hạn","Bàn giao","Cập nhật hẹn","Tồn cuối ca","Điểm ròng"]
    yield [
        ["Khoản mục","Theo hạn","Theo thời lượng","Tác động"],
        *[[label,n(old[k]),n(new[k]),sign(s*amount(book,k))]
          for label,k,s in zip(labels,FEES,SIGNS,strict=True)],
    ]
    notes = [("Vá lịch cũ","Giữ việc còn phù hợp, rồi bổ sung."),
             ("P07 gốc","Xét giá trị và phí bàn giao trong quỹ phút."),
             ("Theo hạn","Tính hạn hoàn tất và đủ bốn khoản trừ."),
             ("Chọn theo vùng","Chọn theo kỳ vọng từ ba lịch trên, chưa thử sửa.")]
    yield [
        ["Lịch dùng làm mốc","Cách xếp phần còn lại","Tăng (đồng/ca)"],
        *[[key,note,sign(versus(book,k),2)] for (key,note),k in zip(notes,POLICIES[:-1],strict=True)],
    ]
    yield [
        ["Chỉ tiêu","Theo hạn","Theo thời lượng"],
        ["Khoảng xử lý dự kiến",*[f"{z['start_planned']}-{z['end_planned']}" for z in (x,y)]],
        ["Phút rảnh khi đến lượt",n(x["start"]),n(free)],
        ["Phút còn đến lúc đóng ca",n(360-x["start"]),n(360-free)],
        ["Kết quả hồ sơ 26","Xong lúc "+n(x["end"]),"Không thể nhận"],
        ["Điểm hồ sơ 26 (đồng)",n(x["net"]),n(y["net"])],
        ["Điểm cả ca (đồng)",*map(n,case["points"])],
    ]
    yield [
        ["Lịch theo hạn","Lịch mới đạt","Lịch mới không đạt"],
        ["Đạt",n(ap["good"]),n(ap["newly_failed"])],
        ["Không đạt",n(ap["restored"]),n(ap["both"])],
    ]
    yield [
        ["Phạm vi tính phí","Đồng/hẹn","Số hẹn tăng","Hiệu cả mẫu (đồng)"],
        *[[label,n(c),n(q),sign(gain-q*c)]
          for label,q in zip(("Hủy hoặc trễ","Chỉ trễ"),extra(book),strict=True)
          for c in (gain//q,gain//q+1)],
    ]
    yield [
        ["Cách tính hiệu","Bình quân (đồng/ca)","Ca 19721 (đồng)"],
        *[[label,sign(means[i],2),sign(shared[i],2 if i<2 else 0)] for i,label in enumerate(
            ("Kỳ vọng độc lập","Kỳ vọng chung theo vùng","Một lần rút theo vùng"))],
    ]
    yield [
        ["Hạt","Độc lập (đồng)","Chung vùng (đồng)","Xác suất thua"],
        *[[str(seed),sign(book["expected"][seed,"cluster"],2),sign(book["shared"][seed][0],2),
           n(book["shared"][seed][1]*100,2)+"%"] for seed in flips(book)],
    ]
    yield [
        ["Đối chiếu lưu trữ","Phạm vi và kết quả"],
        ["Dữ liệu phát triển","120 lượt × 5 lịch kể cả bước chọn theo vùng, tạo 600 dòng điểm. Tách 8 lượt đo tải."],
        ["Kiểm chéo","128 bản ghi, 96 lần lập lịch. Không có vi phạm cứng hoặc phút vượt ca trong sổ."],
        ["Cận và giới hạn","Trong 30 ca thiếu người, chỉ ca 19730 chạm cận danh nghĩa. "
         "Lịch theo hạn và bước chọn theo vùng cho cùng một lịch, cùng đạt 2.037.058 đồng. "
         "Lịch theo thời lượng không chạm cận ở ca nào."],
    ]


def prose(book, source):
    s = book["stats"]["absence"]
    old, new = (book["total"][k] for k in (R,A))
    ap = book["compare"]
    cost = amount(book,"score")
    q,h = extra(book)
    case = book["example"]
    ind, com, _ = cluster(book,19721)
    part(source,
         f"tăng bình quân {n(s['mean'],2)} đồng/ca",
         f"95% từ {paired_interval(s)} đồng/ca vẫn chứa 0",
         f"{n(ap['denominator'])} hẹn chưa bắt đầu",
         f"trễ trên 30 phút tăng thêm {q}", "sau khi xem kết quả",
         "Mẫu phát triển 19701-19730", "144 hồ sơ, 12 nhân viên và 4 vùng",
         "360 - 135 - 5 = 220 phút", "xác suất tương ứng 3/4 và 1/4",
         "lúc 130 hoặc 135", f"{case['locked']} hồ sơ đã khóa",
         f"{case['locked']-case['active']} hồ sơ đã xong và {case['active']} đang làm",
         f"xếp {case['n']-case['locked']} hồ sơ", "t + p + 5 ≤ 360",
         "Tính giá và F theo phần nghìn đồng", "Chạm cận chỉ chứng nhận tối ưu danh nghĩa",
         "tăng kỳ vọng theo mô hình độc lập", "Tối đa 4 lượt mỗi vùng, 2.000 cách mỗi lượt",
         "137.600 đồng", "hơn 7.600 đồng về kỳ vọng", "Không gộp thành 120 ca độc lập",
         "đồng/ca", "29 bậc tự do", "xấp xỉ 2,04523", "2,045229642132703",
         n(s["sd"],2)+" đồng/ca", f"Ca tốt nhất là {s['best']} ({sign(s['highest'])} đồng)",
         f"ca xấu nhất là {s['worst']} ({sign(s['lowest'])} đồng)",
         "Đơn vị là đồng trên cả mẫu",
         f"hoàn tất tăng từ {n(old['on_time']+old['late'])} lên {n(new['on_time']+new['late'])}",
         f"tăng từ {old['moves']} lên {new['moves']}", "hủy giảm ba hẹn",
         "đóng góp "+sign(versus(book,R)-versus(book,"screen"),2)+" đồng/ca",
         "đóng góp "+sign(versus(book,"screen"),2)+" đồng/ca",
         "Ca 19727 thua vì thiếu 5 phút", "hẹn lúc 230 với nhân viên 3",
         "nhân viên 11 làm xong hồ sơ 29 ở phút 340", "hạn hoàn tất ở phút 480",
         f"cách cận {n(case['upper'])} đồng một khoảng {n(case['gap'])} đồng",
         f"Chênh cả ca bằng {n(case['candidate']['net']-case['ref']['net'])} đồng",
         f"từng lịch là {sign(book['expected'][19727,'absence'],2)} đồng",
         f"là {sign(F(amount(book,'nominal'),30),2)} đồng danh nghĩa",
         f"và {sign(mean_ev(book,'absence'),2)} đồng kỳ vọng",
         f"giảm {old['cancel']-new['cancel']} hẹn hủy nhưng tăng {h} hẹn",
         f"{n(F(100*old['bad'],ap['denominator']),2)}% theo hạn và "
         f"{n(F(100*new['bad'],ap['denominator']),2)}% theo thời lượng",
         f"Trong {s['counts'][0]} ca thắng về điểm, {ap['wins_with_more']} ca vẫn tăng",
         f"{n(cost)} - {q} × c đồng", f"{n(cost)} - {h} × c đồng",
         f"{n(F(cost,q),2)} đồng/hẹn", f"{n(F(cost,h),2)} đồng/hẹn",
         f"từ {n(cost//q+1)} đồng/hẹn", f"từ {n(cost//h+1)} đồng/hẹn",
         f"c bằng 12.500 đồng", f"hơn {n(cost-q*12500)} đồng", f"thua {n(h*12500-cost)} đồng",
         "chưa xác định đơn giá bồi hoàn", "Trộn hai cơ chế trên cả ca",
         f"hòa khi q xấp xỉ {n(100*ind/(ind-com),2)}%", "q không phải hệ số tương quan",
         "30 cặp tình huống chậm và 2 cặp đo tải", "không phải 32 lần giải lại độc lập",
         "Không dùng cùng 30 hạt để xác nhận lại quyết định")


def check_word(path, book):
    with ZipFile(path) as package:
        found, source, charts = word(package)
        expected = list(matrices(book))
        require(len(found)==len(expected)==15, "Word table count")
        for i,(actual, wanted) in enumerate(zip(found,expected,strict=True),1):
            equal_table(actual,wanted,"Word table "+str(i))
        prose(book,source)
        chart1 = [["Tình huống","Thắng","Hòa","Thua"],
                  *[[name,*book["stats"][scene]["counts"]] for name,scene in zip(NAMES,SCENES,strict=True)]]
        require(len(charts)==2,"Word chart count")
        workbooks = [chart(package,charts[0],chart1),
                     chart(package,charts[1],appointment_chart(book))]
        scope(package,"word",charts,workbooks)
    return {"tables":len(found),"cells":sum(len(row) for t in found for row in t),
            "charts":len(charts),"workbooks":len(workbooks)}
