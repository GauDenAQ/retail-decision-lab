"""Build five printable decision notes. python-docx 1.2.0."""
import json
import csv
from pathlib import Path
from statistics import mean
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT as Cell
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

BASE = Path(__file__).resolve().parents[2]
LINK = "https://github.com/GauDenAQ/retail-decision-lab/blob/main/improvements/"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
FILE = Path(__file__).with_name("Decision_Review.docx")
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Inches(1)
sec.header_distance = sec.footer_distance = Inches(.48)
font = "Times New Roman"
black = RGBColor.from_string("141D23")
for s, sz in (("Normal",12),("Title",19),("Heading 1",16),("Heading 2",14),
              ("Header",10),("Footer",10)):
    style = doc.styles[s]
    style.font.name = font
    style.font.size = Pt(sz)
    style.font.color.rgb = black
    style.font.bold = s.startswith("Heading") or s == "Title"
    style.paragraph_format.space_before = Pt(9 if s.startswith("Heading") else 0)
    style.paragraph_format.space_after = Pt(6)
    style.paragraph_format.line_spacing = 1.1
    for x in style.element.xpath("./w:rPr/w:rFonts"):
        for a in list(x.attrib):
            if "theme" in a.lower():
                del x.attrib[a]
    for b in style.element.xpath("./w:pPr/w:pBdr"):
        b.getparent().remove(b)
doc.core_properties.author = "Retail Decision Lab"
doc.core_properties.last_modified_by = "Retail Decision Lab"
doc.core_properties.title = "Bốn quyết định vận hành trong ngân hàng bán lẻ"
doc.core_properties.comments = ""
h = sec.header.paragraphs[0]
h.add_run("Retail Decision Lab").bold = True
h.add_run("     Báo cáo kiểm thử thuật toán, tháng 12 năm 2026")
f = sec.footer.paragraphs[0]
f.add_run(NOTICE).font.size = Pt(9.5)
f.add_run("\t\t")
page = OxmlElement("w:fldSimple")
page.set(qn("w:instr"), "PAGE")
f._p.append(page)


def read(x):
    return json.loads((BASE/x).read_bytes())


def rows(x):
    with (BASE/x).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(x, n=2):
    return f"{x:,.{n}f}".translate(str.maketrans(",.", ".,"))


def start(text, first=False):
    p = doc.add_paragraph(text,style="Title" if first else "Heading 1")
    p.paragraph_format.page_break_before = not first
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.keep_with_next = True
    for r in p.runs:
        r.font.size = Pt(18)


def link(p, name, where):
    hyperlink = OxmlElement("w:hyperlink")
    rel = p.part.relate_to(LINK+where, RT.HYPERLINK, is_external=True)
    hyperlink.set(qn("r:id"), rel)
    r = p.add_run(name)
    r.font.color.rgb = RGBColor.from_string("005E58")
    r.font.underline = True
    hyperlink.append(r._r)
    p._p.append(hyperlink)


def lead(text, label, path):
    p = doc.add_paragraph()
    p.add_run(text+" ").bold = True
    link(p, label, path)


def sub(t):
    doc.add_paragraph(t,style="Heading 2")


def note(text):
    doc.add_paragraph(text)


def table(widths, data):
    t = doc.add_table(rows=0, cols=len(widths))
    t.autofit = False
    for col, w in zip(t.columns, widths):
        col.width = Inches(w)
    borders = OxmlElement("w:tblBorders")
    for a in ("top","bottom","left","right","insideH","insideV"):
        e = OxmlElement("w:"+a)
        for k,v in dict(val="single",sz="4",color="D9D9D9").items():
            e.set(qn("w:"+k),v)
        borders.append(e)
    t._tbl.tblPr.append(borders)
    for i, values in enumerate(data):
        row = t.add_row()
        tr = row._tr.get_or_add_trPr()
        tr.append(OxmlElement("w:cantSplit"))
        if not i:
            tr.append(OxmlElement("w:tblHeader"))
        for j, (cell,w,v) in enumerate(zip(row.cells, widths, values)):
            cell.width = Inches(w)
            cell.vertical_alignment = Cell.CENTER
            bg = OxmlElement("w:shd")
            bg.set(qn("w:fill"),"DCE7F0" if not i else ("F6F8FA" if i%2==0 else "FFFFFF"))
            cell._tc.get_or_add_tcPr().append(bg)
            p = cell.paragraphs[0]
            p.alignment = Align.RIGHT if j else Align.LEFT
            p.paragraph_format.space_after = p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.keep_with_next = not i
            p.paragraph_format.line_spacing = 1.0
            run = p.add_run(str(v))
            run.font.size = Pt(11)
            run.bold = not i


def source(label, path, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    link(p, label, path)
    p.add_run("  "+text)
    for r in p._p.xpath(".//w:r/w:rPr"):
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"),"21")
        r.append(sz)


def receipts():
    x = read("receipts/evidence/summary.json")["results"]
    start("Bốn quyết định vận hành trong ngân hàng bán lẻ", True)
    lead("Chỉ chuyển sang cách ghép mới khi đã xác minh nguồn tiền.",
         "Kết quả đối soát","receipts/README.md")
    note("Ba đơn cùng giá xuất hiện lúc 10h09, 10h11 và 10h14. Hai khoản thu lúc 10h12 phải thuộc hai đơn đầu. Nếu mỗi đơn nhận đúng một khoản trong vòng 15 phút, khoản cuối lúc 10h22 buộc phải thuộc đơn thứ ba. Hai cặp còn lại cần người kiểm.")
    sub("Phút công trên 1.000 đơn, kể cả hoàn tiền và sửa sai")
    modes = ("regular","peak","lag")
    data = [["Phương án","Bình thường","Đông khách","Kênh chậm"]]
    for k,label in (("ref","Chỉ dùng tham chiếu"),("near","Gần nhất hai phía"),
                    ("cost","Chi phí ước lượng"),("single","Duy nhất hai phía"),("forced","Cặp bắt buộc")):
        data.append([label]+[num(x[m][k]["rates"]["20"]["minutes"]) for m in modes])
    table([2.45,1.35,1.35,1.35],data)
    source("Sổ 1.800 tuần","receipts/evidence/weeks.csv","Có 600 tuần mỗi chế độ và 1.400 đơn mỗi tuần. Một gợi ý cần 0,25 phút kiểm, một lỗi thêm 20 phút sửa, xử lý tay mất 2 phút.")
    sub("Kết luận thay đổi khi đổi mốc so sánh")
    note("Khi đông khách, ghép bắt buộc giảm 50,44% công so với chỉ dùng tham chiếu. Cận dưới một phía 99,5% là 50,28% khi lấy mẫu lại theo tuần. Nếu đã dùng luật duy nhất hai phía, lợi ích thêm chỉ còn 1,17%, tương đương 4,78 phút trên 1.000 đơn.")
    note("Cách gần nhất sai 1.097 cặp trong 496 tuần đông khách. Cách ghép bắt buộc không ghi nhận cặp sai. Ngay cả 0 trên 600 tuần vẫn cho cận trên một phía 99,5% xấp xỉ 0,879% về xác suất một tuần có lỗi trong mô hình.")
    sub("Điều kiện dừng")
    note("Một khoản ngoài sổ có thể trùng tiền và giờ với đơn chưa trả. Dữ liệu ấy không đủ phân biệt hai trường hợp. Khi chưa xác minh được phạm vi, chuyển người kiểm. Mô phỏng giả định bản ghi đến trễ tối đa 45 phút và người kiểm sửa được mọi lỗi.")
    sub("Một phép thử có thể làm tại chỗ")
    note("Trong trang đối soát, chọn tình huống đến muộn. Lúc 10h15 chỉ thấy một cặp. Đến 11h15 đã có hai cách ghép hợp lệ. Tắt xác minh phạm vi để thử trường hợp có khoản lạ. Liên kết ở đầu trang dẫn tới cả ví dụ và dữ liệu để kiểm lại.")


def service():
    data = read("service/evidence/arrival/summary.json")["groups"]["exact"]
    start("Lịch hẹn khi khách chưa có mặt tại quầy")
    lead("Chỉ xếp thêm việc vào chỗ trống khi đủ thời gian và không làm khách khác phải đợi lâu hơn.",
         "Bài P07","service/README.md")
    note("Tại phút 125, giữ nguyên việc đang làm. Một hẹn còn chờ được coi là bất lợi nếu bị hủy hoặc bắt đầu muộn hơn 30 phút. Mỗi hẹn như vậy bị trừ 14.000 đồng mô phỏng. Các phương án dùng cùng thời lượng và giờ đến trong mỗi ca.")
    sub("Khi biết trước khách sẽ đến đúng hẹn")
    note("Chấm 256 ca mới với 16.713 hẹn. So với lịch cũ R30, phương án lấp chỗ trống giảm 357 lượt hủy và phục vụ thêm 364 việc. Trong đó có 7 việc chưa đặt hẹn. Chênh lệch điểm sau phí có khoảng tin cậy 95% từ 122.676 đến 156.864 đồng mô phỏng mỗi ca.")
    tab=[["Phương án","Tăng điểm mỗi ca","Hẹn được cứu","Hẹn xấu mới"]]
    for k,name in (("by_arrival","Xếp theo giờ đến"),("aligned","Giữ độ lệch giờ hẹn"),
                   ("idle","Lấp chỗ trống"),("robust","Dự phòng lệch giờ")):
        m=data["methods"][k]
        tab.append([name,num(m["net"]["mean"],0),num(m["rescued"],0),num(m["new_bad"],0)])
    table([2.15,1.65,1.35,1.35],tab)
    source("Sổ 256 ca","service/evidence/arrival/summary.json","Nhóm exact. Hẹn được cứu là hẹn bất lợi theo lịch cũ và không còn bất lợi khi đổi lịch. Cột cuối đếm chiều ngược lại.")
    sub("Vì sao phải loại phương án tăng điểm nhiều nhất?")
    note("Ở ca 71844701, việc 63 hẹn phút 230, bắt đầu đúng giờ theo R30. Xếp theo giờ đến đẩy việc ấy sang phút 270 dù điểm cả ca tăng 421.288. Đếm từng người phát hiện thiệt hại mà điểm trung bình che mất.")
    sub("Thử lại khi nhân viên chỉ biết ai đang có mặt")
    note("Bản chấm đầu tiên cho phép bỏ qua từ phút 305 một khách mà mãi đến phút 325 mới biết có tới kịp hay không. Bản kiểm lại chỉ hỏi khách đã có mặt và việc đang làm đã xong chưa. Các kết quả khi biết trước giờ đến không được dùng thay cho phép kiểm này.")
    results = read("service/evidence/causal/summary.json")["groups"]["mixed"]["methods"]
    assert (results["idle"]["new_bad"],results["idle"]["lost"],results["idle"]["wait_longer"]) == (5,7,61)
    assert results["causal"]["new_bad"] == results["causal"]["lost"] == results["causal"]["wait_longer"] == 0
    note("Khi giờ đến lệch ngẫu nhiên trong ±15 phút theo bước 5 phút, lấp chỗ trống tạo 5 hẹn xấu mới, mất 7 lượt phục vụ và làm 61 lượt chờ lâu hơn. Bản dự phòng cả bảy mốc không ghi nhận ba loại thiệt hại này. Khách vắng mặt nằm ngoài mô hình.")
    source("Phép kiểm theo thời điểm","service/evidence/causal/summary.json","Dùng lại 256 ca, không tăng cỡ mẫu. Xem nhóm mixed, cột idle và causal.")


def roster():
    start("Ưu tiên hồ sơ sửa trước giờ đóng cửa")
    lead("Giữ cách điều phối mới nếu mục tiêu là điểm tổng ở mức phí đã chốt.",
         "Bài P09","roster/README.md")
    note("Mỗi ngày có 68 nhân viên và 750 hồ sơ. Quy tắc mới đợi đến phút 90 để đối chiếu hai khoảng nhận hồ sơ. Nếu cả hai đều đủ đông, điều 24 người vào làm từ phút 120. Hồ sơ chỉ lộ yêu cầu sửa khi xong lượt đầu, sau đó cần 12 phút chuẩn bị.")
    sub("Vượt 11 đối chứng về điểm, vẫn tăng việc sửa còn tồn")
    note("Vòng chính dùng 80 hạt, mỗi hạt sinh ba tình huống liên quan. So theo trung bình của ba tình huống trong cùng hạt. Điểm mỗi ngày tăng 2,66 so với đối chứng mạnh nhất. Khoảng tin cậy đồng thời 95% từ 1,47 đến 3,85 đã tính việc so 11 đối chứng.")
    def grid(file, variants):
        data = rows("roster/"+file+".csv")
        t = [["Phương án","Điểm mỗi ngày","Đúng hạn","Tồn sửa"]]
        for k,label in variants:
            z = [r for r in data if r["method"] == k]
            t.append([label]+[num(mean(float(r[col]) for r in z),3) for col in ("score","on_time","repeat_pending")])
        table([2.5,1.55,1.25,1.2],t)
    grid("confirmation",[("guard110","Đối chứng guard110"),("proposed","Điều phối mới")])
    source("Vòng chính","roster/confirmation.csv","Bình quân hồ sơ trên ngày. Điểm tổng đã trừ phí điều động, chờ lâu, tồn và sửa. Tồn sửa tăng khoảng 0,49 hồ sơ mỗi ngày.")
    sub("Đổi cách ưu tiên trên 60 hạt khác")
    note("Nếu nhận ngay có thể xong trong ba phút cuối, đẩy lượt sửa lên trước bằng cách giảm thời gian dùng để xếp ưu tiên đi 120 hoặc 240 phút. Thời gian làm việc thực tế giữ nguyên. Đối chiếu từng cách với dòng đầu trong cùng bảng.")
    grid("repair_confirmation",[("proposed","Điều phối mới"),("repair120","Ưu tiên 120 phút"),("repair240","Ưu tiên 240 phút")])
    source("Vòng bổ sung","roster/repair_confirmation.csv","Hai cách đều giảm tồn sửa nhưng làm giảm số hồ sơ đúng hạn. Không so chéo mức điểm giữa hai bảng.")
    sub("Khi nào nên đổi cách xếp việc?")
    note("Giữ nguyên sáu lịch của vòng bổ sung và chỉ định giá lại một lượt sửa còn tồn. Ở phí 0,50 điểm, điều phối mới dẫn đầu. Trên khoảng 0,704 điểm, ưu tiên 120 phút dẫn đầu. Vượt khoảng 0,784 điểm, ưu tiên 240 phút dẫn đầu. Đây là ngưỡng trong mô phỏng.")


def atm():
    start("Tiếp quỹ khi nhu cầu đổi sau lúc khóa lịch")
    lead("Dùng thêm một lần cập nhật tồn để nghiên cứu, giữ dự phòng 10% và theo dõi riêng nhóm máy phục vụ kém.",
         "Bài P13","atm/OBSERVATION.md")
    note("Một kỳ gồm 14 ngày đánh số từ 0 đến 13, với 180 máy và tối đa 604 lượt ghé, kể cả chuyến không nạp. Mục tiêu toàn mạng là giao đủ ít nhất 98% số bó khách muốn rút. Mỗi hướng cần tối thiểu 29 trong 32 kỳ đạt mục tiêu.")
    sub("Đừng suy ra ngày mai chỉ từ tín hiệu hôm nay")
    note("Khi cú sốc xuất hiện ngay sau lần quan sát cuối, cả cách dùng một ngưỡng và hai ngưỡng để đoán hướng cầu đều trượt 32 kỳ trong vòng thử thời điểm. Thay vì đoán, lịch tiếp theo giữ cả hai khả năng và chỉ cập nhật số tiền còn lại ở đầu ngày 11.")
    sub("Kiểm tra trên 32 kỳ mới sau khi chốt quy tắc")
    q=read("atm/reserve_stock.json")["summary"]
    data=[["Diễn biến nhu cầu","Khóa cũ","Giữ 10%","Giữ 7,5%","Tiết kiệm"]]
    for k,name in (("shift","Thấp kéo dài"),("late","Tăng từ ngày 10"),
                   ("ramp","Tăng theo nấc"),("unseen","Tăng sau quan sát")):
        savings=q["guarded"][k]["means"]["revised_k"]-q["stock_100"][k]["means"]["revised_k"]
        data.append([name]+[q[m][k]["passed"] for m in ("guarded","stock_100","stock_75")]+[num(savings)])
    table([1.95,1.02,1.02,1.13,1.38],data)
    source("Sổ kiểm tra cuối","atm/reserve_stock.json","Ba cột giữa đếm số kỳ đạt trên 32. Cột cuối là số nghìn đồng mô phỏng tiết kiệm bình quân mỗi kỳ khi chuyển từ khóa bốn ngày sang giữ 10%, đã trừ 100 nghìn cho lần sửa thêm.")
    sub("Vì sao không giảm dự phòng xuống 7,5%?")
    note("Chi phí giảm thêm từ 405 đến 564 nghìn đồng mô phỏng mỗi kỳ nhưng lịch mất hai kỳ đạt khi cầu tăng từ ngày 10. Với đường tăng theo nấc, tỷ lệ phục vụ của nhóm 10% máy yếu nhất giảm 1,058 điểm phần trăm, vượt mức cho phép là 1 điểm.")
    sub("Đạt mục tiêu mạng chưa đủ để áp dụng")
    note("Khi cầu tăng sau quan sát, trong 31 kỳ đạt với dự phòng 10%, có 23 kỳ vẫn có máy phục vụ dưới 90%. Trọng số 10% là lựa chọn trong hàm tối ưu, không phải xác suất dự báo hoặc tỷ lệ tiền phải giữ. Chưa tính đủ điều kiện vận hành thực tế.")


def update():
    start("Hai phép kiểm trên mẫu mới")
    lead("Giữ kết quả hai đợt bổ sung tách khỏi các vòng trước. Cả hai dùng quy tắc chốt trước khi chấm.",
         "Hồ sơ lịch hẹn mới","arrival_check/README.md")
    sub("Lịch hẹn khi chỉ biết khách đã có mặt hay chưa")
    q=read("arrival_check/evidence/summary.json")
    assert q["count"] == 256 and q["accepted"]
    note("Dùng 256 ca mới có 16.576 hẹn. Lập lịch với bảy mốc từ sớm 15 đến muộn 15 phút, kiểm tra hiện diện trước khi bắt đầu hoặc hủy. Giữ cả 9 ca chưa chứng minh tối ưu. Hai kịch bản dùng lại cùng các ca nên không tăng số quan sát độc lập.")
    data=[["Giờ đến","Tăng điểm mỗi ca","Giảm hẹn xấu","Giảm hủy","Thêm việc"]]
    for key,name in [("mixed","Ngẫu nhiên"),("late15","Cùng trễ 15 phút")]:
        r=q["results"][key]
        t=r["totals"]
        assert all(t[m]==0 for m in ("lost","new_bad","wait_longer"))
        data.append([name,num(r["net"]["mean"]),t["rescued"],-t["cancel_delta"],t["added"]])
    table([1.6,1.6,1.3,1,1],data)
    source("Kết quả ngoài mẫu","arrival_check/evidence/summary.json","So với R30 trên cùng giờ đến. Khoảng 95% cho mức tăng sau phí là 33.424 đến 49.256 khi đến ngẫu nhiên và 34.831 đến 50.449 khi cùng trễ.")
    note("Không ghi nhận hẹn xấu mới, mất lượt hoặc tăng chờ ở cả hai kịch bản. Khi khách đến ngẫu nhiên, hai lượt lại bắt đầu xa giờ hẹn hơn. Phục vụ ngay khi khách đến sớm có thể giúp giảm chờ nhưng làm tăng độ lệch so với giờ dự kiến.")
    sub("Đổi cách nạp cho nhóm máy yếu, giữ nguyên số chuyến")
    note("Trên 32 kỳ mới, tăng mức phạt thiếu tiền tại từng máy khi chọn lịch. So với lịch giữ 10% ở trang trước trên cùng bộ dữ liệu mới, phí tăng 0,258–0,311%. Bảng đo tỷ lệ giao đủ trong nhóm 10% máy có tỷ lệ phục vụ thấp nhất mỗi kỳ.")
    info=read("atm/fairness_fair.json")["summary"]
    data=[["Nhu cầu","Cơ sở","Ưu tiên máy yếu","Tăng phí","Kỳ kém hơn"]]
    for k,n in (("shift","Thấp kéo dài"),("late","Tăng từ ngày 10"),("ramp","Tăng theo nấc"),("unseen","Tăng sau quan sát")):
        g=info["fair_500"][k]
        data.append([n,num(info["stock_100"][k]["means"]["worst_decile"]*100,3)+"%",
                     num(g["means"]["worst_decile"]*100,3)+"%",num(g["extra_k"]),str(g["worsened"])+"/32"])
    table([1.8,1,1.45,1.05,1.2],data)
    source("Mức giao theo nhóm máy","atm/FAIRNESS.md","Phí tăng tính bằng nghìn đồng mô phỏng mỗi kỳ. Cột cuối đếm số kỳ nhóm yếu có tỷ lệ phục vụ thấp hơn khi áp dụng cách mới.")
    note("Cùng số chuyến và số kỳ đạt mục tiêu mạng, lợi ích tập trung ở ba hướng tăng. Nếu nhu cầu vẫn thấp, chi phí tăng mà nhóm yếu không được lợi. Chưa xác định mức chi chấp nhận được trong vận hành thực.")


if __name__ == "__main__":
    receipts()
    service()
    roster()
    atm()
    update()
    doc.save(FILE)
