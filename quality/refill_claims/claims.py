"""P13 claim contracts. No report builder, presentation manifest or Office dependency."""
from argparse import ArgumentParser
from hashlib import sha256
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from .data import (ROOT, NOTICE, Facts, SCENES, CUTS, LOCK, MENU, JOINT,
                   B, H, L, X, Y, Z, W, COST, LOST, need, fmt)
from .office import readback

BASE = ROOT / "reports/refill"
WORD = BASE / "word/Refill_Review.docx"
PPT = BASE / "slides/Refill_Brief.pptx"
PINS = ("04d0b22f25b1f965baa0125649fc64e4da1b50f7cd2e37f46c91ac0614b1c71c",
        "944e37ea4ddcd28458b11fd917504cf1bbab020a1a3a0bf7fe63cfbfac31ef69")
WN = ["Gốc","Bật tăng","Giảm kéo dài"]
SN = ["Gốc","Bật tăng","Thấp kéo dài"]
FEES = ["transport_k","holding_k","shortage_cost_k","revision_k",COST,"terminal_cost_k","full_k"]


def n(x):
    return fmt(x,0)


def signed(x,d=2):
    return fmt(x,d,True)


def chart_specs(a,slides):
    start = 9 if slides else 7
    axis = ["Ngày "+str(i) if slides else str(i) for i in range(start,14)]
    cash = ("Ngày",axis,["Yêu cầu","Đã giao"],[[r[j] for r in a.machine[start:]] for j in (2,3)])
    def passes(names,pair):
        return ("Hướng cầu",SN if slides else WN,names,[[a.count(k,m) for k in SCENES] for m in pair])
    if slides:
        return {3:cash,4:passes(["Khóa 4 ngày đầu","Xếp lại 4 ngày đầu"],(LOCK,MENU)),
                7:passes(["Bỏ cả hai điều chỉnh","Lịch chính"],(X,W))}
    return {2:cash,4:passes(["Bỏ cả hai","Lịch chính"],(X,W))}


def grid(header,rows):
    return [header.split("|"),*[[str(c) for c in row] for row in rows]]


def slide_tables(a):
    nmet,avg = a.count,a.avg
    return {
        5:[grid("Ngày chốt|Ngày thực hiện|Dữ liệu mới nhất|Vẫn thấp|Bật tăng",
                [[i,f"{i}–{j-1}",f"Hết ngày {i-1}" if i else "Hồ sơ đầu kỳ",
                  *[f"{a.trips(k,i,j)} chuyến" for k in (L,H)]] for i,j in CUTS])],
        8:[grid("Phiên bản|Kỳ đạt / 32|Bó thiếu mỗi kỳ|Chi phí mỗi kỳ (nghìn đồng)",
                [[label,nmet(H,m),fmt(avg(H,m,LOST)),fmt(avg(H,m))]
                 for label,m in zip(["Bỏ cả hai","Chỉ cân hai hướng","Chỉ định giá tồn","Bật cả hai"],(X,Y,Z,W))])],
        9:[grid("Nhu cầu|Phí chuyến|Giữ tiền|Phạt thiếu|Tổng tăng",
                [[label,*[signed(a.delta(k,key)) for key in FEES[:3]+[COST]]] for label,k in zip(SN,SCENES)])],
        10:[grid("Nhu cầu|Lịch cũ đạt|Lịch chính đạt|Chi phí lịch cũ|Chi phí lịch chính",
                 [[label,f"{nmet(k,JOINT)} / 32",f"{nmet(k)} / 32",fmt(avg(k,JOINT)),fmt(avg(k))]
                  for label,k in zip(SN,SCENES)])],
        11:[grid("Nhu cầu|Kỳ mạng đạt|Có máy dưới 90%|Có máy thiếu từ 3 ngày",
                 [[label,nmet(k),*[f"{a.weak(k,col)} / {nmet(k)}" for col in ("below90","machines_short3")]]
                  for label,k in zip(SN,SCENES)])]}


def word_tables(a):
    count,avg,diff = a.count,a.avg,a.delta
    labels = tuple(zip(WN,SCENES))
    result = {}
    def add(page,header,rows):
        result.setdefault(page,[]).append(grid(header,rows))
    def paired(first):
        for label,k in labels:
            x,y = (count(k,m)-count(k,m,first) for m in (X,W))
            yield [label,f"{x}/{32-first}",f"{y}/{32-first}",signed(y-x,0)]
    add(1,"Hướng cầu|Bỏ cả hai|Lịch chính|Thêm kỳ đạt|Chi thêm",
        [r+[signed(diff(k))] for r,k in zip(paired(0),SCENES)])
    add(2,"Ngày|Tồn đầu|Nạp|Yêu cầu|Giao|Thiếu|Tồn cuối",
        [[i if i+1==j else f"{i}–{j-1}",a.machine[i][0],
          *[sum(x[c] for x in a.machine[i:j]) for c in range(1,5)],a.machine[j-1][5]]
         for i,j in [(0,9),(9,10),(10,12),(12,13),(13,14)]])
    infos = ["Lịch sử 42 ngày, tồn và sức chứa","Khả dụng và số giao ngày 0–3","Thêm ngày 4–6","Thêm ngày 7–9"]
    add(3,"Đầu ngày|Thông tin được dùng thêm|Chốt ngày|Chuyến còn|Đã đặt",
        [[i,info,f"{i}–{j-1}",604-a.trips(H,0,i),a.trips(H,i,j)] for (i,j),info in zip(CUTS,infos)])
    add(4,"Hướng cầu|Khóa đầu kỳ|Chọn lại|Hiệu phí chính|Kể cả hụt sàn",
        [[label,f"{count(k,LOCK)}/32",f"{count(k,MENU)}/32",
          *[signed(diff(k,key,LOCK,MENU)) for key in (COST,"full_k")]] for label,k in labels])
    add(5,"Quyết định hôm nay|Giá tìm hôm nay|Giá tìm hai ngày|Phí chấm hai ngày",
        [["Không ghé cả hai ngày",72,2*72,2*12],["Nạp một bó hôm nay",25,25+72,25+12],
         ["Nạp hai bó hôm nay",25+1,25+1,25+1]])
    add(6,"Thay đổi được bật|Đạt ở mức gốc|Đạt khi bật tăng|Bó thiếu|Phí khi bật tăng|Phí khi vẫn thấp",
        [[label,count(B,m),count(H,m),fmt(avg(H,m,LOST)),fmt(avg(H,m)),fmt(avg(L,m))]
         for label,m in zip(["Không bật","Chỉ ghép hướng","Chỉ định giá tồn","Bật cả hai"],(X,Y,Z,W))])
    add(6,"Hướng sau tuần thấp|Hiệu chi phí chính|Hiệu bó thiếu",
        [[label,signed(diff(k,COST,Z),3),signed(diff(k,LOST,Z),3)] for label,k in labels[1:]])
    costs = ["Phí chuyến","Phí giữ tồn","Phạt thiếu cầu","Phí sửa lịch","Chi phí chính","Phạt hụt sàn cuối kỳ","Chi phí gồm hụt sàn"]
    add(7,"Hiệu bình quân mỗi kỳ|Gốc|Bật tăng|Giảm kéo dài",
        [[label,*[signed(diff(k,col),3) for k in SCENES]] for label,col in zip(costs,FEES)])
    add(7,"Hướng cầu|Bó thiếu tránh được|Giá hòa vốn mỗi bó|Chi thêm mỗi kỳ cứu được",
        [[label,fmt(-diff(k,LOST),4),fmt(12-diff(k)/diff(k,LOST)),
          fmt(32*diff(k)/(count(k)-count(k,X))) if count(k)>count(k,X) else "Không thêm kỳ đạt"]
         for label,k in labels])
    add(8,"Ngày|Chuyến|Tồn, bó-ngày|Bó thiếu|Phí chính",
        [["Cả kỳ" if j-i==14 else f"{i}–{j-1}",*[signed(sum(col),0) for col in zip(*a.days[H][i:j])]]
         for i,j in (*CUTS,(0,14))])
    add(9,"Lịch|Gốc|Bật tăng|Giảm kéo dài",
        [[label,*[f"{count(k,m)} / {n(avg(k,m))}" for k in SCENES]] for label,m in zip(
            ["Premium cũ","Lập chung 14 ngày","Bỏ cả hai","Lịch chính","Đứng đầu lưới"],("premium",JOINT,X,W,a.top))])
    add(9,"Hướng cầu|Máy dưới 90%|Kỳ đạt có máy dưới 90%|Thiếu từ 3 ngày",
        [[label,fmt(avg(k,W,"below90")),*[f"{a.weak(k,col)}/{count(k)}" for col in ("below90","machines_short3")]]
         for label,k in labels])
    add(10,"Hướng cầu|Ngày 0|Ngày 4|Ngày 7|Ngày 10|Đã đạt",[[label,*a.possible[k]] for label,k in labels])
    add(10,"Kỳ bật tăng|Cho phép thiếu|Ít nhất sau 4 ngày|Ít nhất sau 10 ngày|Thực hiện",
        [[i,a.bound(i)["required_loss_at_most"],*[a.bound(i)["minimum_lost"][t] for t in (1,3,4)]] for i in (23,5)])
    total = sum(map(len,a.cards.values()))
    add(11,"Phạm vi|Số lượng|Đã kiểm",
        [["Lượt chấm toàn kỳ",n(total),"32 kỳ × 3 hướng × 23 lịch, gồm 14 lịch cũ được chấm lại."],
         ["Ngày trên từng máy",n(total*180*14),"Tồn đầu + nạp = giao + tồn cuối. Kiểm cả chuyến trống."],
         ["Mốc quyết định",n(total*4),"Đối chiếu dấu chốt và thông tin có trước từng mốc."],
         ["Đoạn giải lại",n(a.segments),"32 kỳ × 3 hướng × 9 lịch mới × 4 đoạn. So máy, ngày, đích và hạn mức."]])
    add(11,"Hướng cầu|Bỏ cả hai|Lịch chính|Chênh số kỳ",paired(4))
    return result


def phrases(parts,tests,kind):
    for index,items in tests.items():
        for value in items:
            need(value in parts[index],f"{kind} {index} thiếu “{value}”")


def statements(a,slides,p,notes):
    r = a.network
    paid,requested = r["served_bundles"],r["demand_bundles"]
    served,total = (sum(row[i] for row in a.machine) for i in (3,2))
    pct,local = fmt(100*paid/requested,3)+"%",fmt(100*served/total,3)+"%"
    h,l = a.steps[H],a.steps[L]
    signals = [fmt(x,4) for x in (h[2]["signals"][0],l[3]["signals"][-1],h[3]["signals"][-1])]
    need(32*a.avg(H,W,"empty_trips")==32*a.avg(H,X,"empty_trips")==5 and
         all(a.avg(k,m,"trips")==604 for k in (B,H) for m in (X,W)),"Tổng chuyến")
    need(h[2]["signals"]==l[2]["signals"] and h[2]["signals"][0]<.75 and
         l[3]["signals"][-1]<1<=h[3]["signals"][-1],"Phân nhánh")
    c5,c23 = a.bound(5),a.bound(23)
    visits = c23["least_total_visits"]
    feasible = a.possible[H][3]
    rescued = sum(not x["met"] and a.bound(i)["minimum_lost"][3]<=x["demand_bundles"]//50
                  for i,x in enumerate(a.cards[H,W],1))
    lost = 32-a.count(H)
    need(rescued==feasible-a.count(H)==8 and lost==9,"Cận cặp")
    total_fee = a.delta(H)*32
    size = sum(map(len,a.cards.values()))
    old_gain = a.count(H)-a.count(H,JOINT)
    old_save = -a.delta(H,COST,JOINT)
    old_loss = a.delta(B,COST,JOINT)
    interaction = [a.count(H,m) for m in (W,Z,Y,X)]
    if slides:
        phrases(p,{
            1:["P13.","mạng đạt mục tiêu"],
            2:[pct,local,"Kỳ 1 khi nhu cầu bật tăng",f"Giao {n(paid)} trong {n(requested)} bó",
               f"Giao {served} trong {total} bó",f"{r['below90']} máy phục vụ dưới 90%",f"Máy thiếu {total-served} bó"],
            3:["Máy 65 cạn tiền vào ngày 12","tính bằng bó","4 bó. Xe nạp thêm 29 bó","mức đích 33",
               "2 trong 15 bó ngày 12","cả 7 bó yêu cầu đều thiếu"],
            4:["Thí nghiệm cũ trên 32 kỳ phát triển","ít nhất 98%","40% mức gốc","ngày 7, nhu cầu tăng lên 160%"],
            5:["Đến ngày 10, hai lịch mới được phép khác nhau","cùng tuần đầu thấp"],
            6:["180 máy","604 chuyến","75% cho hướng bật tăng và 25% cho hướng thấp"],
            7:[f"thêm {a.count(B)-a.count(B,X)} kỳ gốc và {a.count(H)-a.count(H,X)} kỳ bật tăng",
               "mục tiêu 98%","ít nhất 29 trong 32 kỳ ở từng hướng","4 kỳ để chọn tham số","32 kỳ đều thuộc tập phát triển"],
            8:[f"thêm {a.count(H,Z)-a.count(H,X)} kỳ đạt","Khi cầu bật tăng",
               f"tiết kiệm {fmt(-a.delta(H,COST,Z))} nghìn đồng mỗi kỳ",f"vẫn là {a.count(H)}"],
            9:["Lịch chính trừ lịch bỏ cả hai điều chỉnh","Bình quân mỗi kỳ, nghìn đồng cho toàn mạng trong 14 ngày"],
            10:["lịch cũ lập cho cả 14 ngày","nghìn đồng mỗi kỳ",
                f"thêm {old_gain} kỳ và rẻ hơn {fmt(old_save)} nghìn đồng mỗi kỳ"],
            11:[f"Cả {a.weak(H,'below90')} kỳ bật tăng","đạt 98% toàn mạng","dưới 90% số bó"],
            12:[f"{rescued} trong {lost} kỳ trượt","giữ nguyên lịch 10 ngày đầu",
                f"tối đa {c5['required_loss_at_most']} bó",f"đã chọn thiếu {c5['minimum_lost'][4]} bó",
                f"chỉ thiếu {c5['minimum_lost'][3]} bó",f"tối đa {c23['required_loss_at_most']} bó",
                f"vẫn thiếu {c23['minimum_lost'][1]} bó","không được biết trước nhu cầu"],
            13:[n(size)+" lượt",n(a.segments)+" đoạn","9 lịch mới","1.984 bài","mẫu đã biết"],
            14:["Chưa nên triển khai","Không lịch nào trong 23 lịch đạt ít nhất 29 trên 32 kỳ","các kỳ chưa xem"]
        },"Slide")
        phrases(notes,{
            1:["98%","dữ liệu phát triển đã xem"],
            2:["180 máy, 14 ngày","604 chuyến","5 triệu đồng","50 lần số bó giao","49 lần số bó yêu cầu",
               f"thiếu {requested-paid} bó",f"{r['machines_short3']} máy thiếu","Máy 65 có tỷ lệ phục vụ thấp nhất"],
            3:["28 bó","4 bó ngày 9, 14 bó ngày 10 và 13 bó ngày 11","Ngày 12 thiếu 13 và ngày 13 thiếu 7"],
            4:[LOCK,MENU,"72 và mức dự phòng 150%","từ 9 lên 19","từ 7 xuống 4","cùng đạt 32 kỳ"],
            5:[*signals,"42 ngày","ngày 7 còn 454 chuyến","ngày 10 còn 284 chuyến"],
            6:["75% cho hướng tăng","chưa phải tần suất","là 180","12 nghìn đồng mỗi bó thiếu"],
            7:[W+" với "+X,"không có kỳ nào đối chứng đạt mà lịch chính trượt","từ 16 lên 22, từ 16 lên 19",
               "giữ ở 28","vẫn là mẫu phát triển"],
            8:["%s trừ %s trừ %s cộng %s, bằng 1 kỳ"%tuple(interaction),
               fmt(-a.delta(H,COST,Z),3)+" nghìn đồng",fmt(a.delta(H,LOST,Z),5)+" bó","Không tính phạt hụt sàn"],
            9:["25 nghìn mỗi chuyến","1 nghìn cho mỗi bó","12 nghìn mỗi bó thiếu","100 nghìn mỗi lần sửa",
               f"{n(32*a.delta(H,'holding_k'))} trừ 12 nhân {n(-32*a.delta(H,LOST))}, bằng {n(total_fee)}",
               n(a.delta(H))+" nghìn đồng mỗi kỳ",signed(a.delta(H,"full_k"),3)+" nghìn đồng"],
            10:["Lịch cũ "+JOINT+" lập từ đầu","lịch cũ đạt thêm 3 kỳ và rẻ hơn "+fmt(old_loss),f"thêm {old_gain} kỳ và rẻ hơn {fmt(old_save,5)}",
                f"phí tăng {n(a.delta(H))}"],
            11:["23 kỳ mạng đạt","dưới 90%","không cần liên tiếp","không cộng lại"],
            12:[f"{feasible} kỳ có thể đạt",f"{rescued} trong {lost} kỳ trượt","không chứng minh",
                f"ít nhất {visits[1]} chuyến",f"{visits[0]} chuyến"],
            13:[f"{n(size*180*14)} ngày-máy","1.984 bài","14 lịch cũ","không giải lại","không chứng minh tối ưu"],
            14:["đắt hơn ở cả ba hướng","vẫn cần kiểm chứng trên mẫu riêng"]
        },"Ghi chú")
    else:
        phrases(p,{
            1:[pct,local,"nghìn đồng cho toàn mạng 180 máy trong 14 ngày","lịch chính trừ lịch bỏ cả hai",
               "ít nhất 98%","ít nhất 29/32 kỳ ở từng hướng","Chưa có xác nhận ngoài mẫu"],
            2:[f"{n(paid)} trên {n(requested)} bó",f"là {requested//50} bó",f"mạng thiếu {requested-paid} bó",
               f"{served} bó trên tổng nhu cầu {total} bó",local,"5 triệu đồng","Máy 65"],
            3:[*signals,"100%","40%","160%","cùng chốt 170 chuyến cho ngày 7–9","6 và 284 chuyến","dưới ngưỡng 0,75"],
            4:[MENU+" trừ "+LOCK,"72, mức dự phòng là 150%",f"tăng từ {n(32*a.avg(H,LOCK,'empty_trips'))} lên {n(32*a.avg(H,MENU,'empty_trips'))}",X,W,
               f"{n(32*a.avg(H,W,'empty_trips'))} chuyến trống"],
            5:["Giá trị của một bó","72 cho mỗi bó thiếu","12 khi chấm","180 máy","8 hay 16 mẫu"],
            6:["180","75%","c1-s1 trừ c1-s0","%s − %s − %s + %s = 1 kỳ"%tuple(interaction),
               *[fmt(a.avg(B,m,"trips4")) for m in (X,W)],
               *[fmt(sum(r["daily"]["closing"][3] for r in a.cards[B,m])/32) for m in (X,W)]],
            7:["Lấy lịch chính trừ lịch bỏ cả hai","25 cho mỗi chuyến","12 cho mỗi bó thiếu","100 cho mỗi lần sửa",
               fmt(-a.delta(H,"shortage_cost_k"),3),fmt(a.delta(H,"holding_k"),3),signed(a.delta(H),0)+" nghìn",
               f"{sum(b[LOST]<x[LOST] and b[COST]>x[COST] for x,b in a.pairs(H))}/32 kỳ",
               fmt(12-a.delta(H)/a.delta(H,LOST))+" nghìn đồng mỗi bó"],
            8:["trên 32 kỳ", "25 × %s + %s − 12 × %s = %s"%tuple(n(abs(v)) for v in a.days[H][3]),
               n(total_fee),fmt(total_fee/(a.count(H)-a.count(H,X))),*[n(r[c]) for c in FEES]],
            9:[JOINT,a.top,"đứng thứ ba",fmt(old_loss),fmt(old_save),fmt(a.delta(L,COST,"premium")),
               *[fmt(-100*a.order(m)[1],3)+"%" for m in (a.top,W)],fmt(a.order(a.top)[2]-a.order(W)[2])],
            10:[f"{feasible} kỳ còn lịch đạt",f"Trong {lost} kỳ trượt, {rescued} kỳ","biết trước",
                f"{visits[1]} chuyến",f"{visits[0]} chuyến",n(a.cards[H,W][22]["demand_bundles"]),
                f"đã dùng {c23['spent'][1]} chuyến và hụt {a.cards[H,W][22]['lost4']} bó",
                f"cao hơn cận {c5['minimum_lost'][4]-c5['minimum_lost'][3]} bó"],
            11:["1.984 bài phân biệt","Không giải mới 14 đối chứng","4/4","28 kỳ vẫn là dữ liệu phát triển"],
            12:["Giữ lịch mới để nghiên cứu","không xác nhận thành tích","quality.contingent_review.case"]
        },"Word")


def verify_content(data,slides,a):
    specs = chart_specs(a,slides)
    prose,notes,tables = readback(data,slides,specs)
    want = slide_tables(a) if slides else word_tables(a)
    if not slides:
        table, = tables.pop(12)
        need([row[0] for row in table]==["Câu hỏi vận hành","Máy nào thiếu lặp lại?",
             "Tín hiệu có đến quá muộn?","Nếu không còn tiền, biết cầu bằng cách nào?",
             "Lịch có đi được không?","Khi nào được cân nhắc tiếp?"] and table[0][1]=="Thiết kế đề nghị cho lần thử tiếp theo"
             and "10% máy" in table[1][1] and "ngày 7" in table[2][1] and "160%" in table[2][1]
             and "mẫu mới độc lập" in table[5][1],"Bảng đề xuất")
    need(want.keys()==tables.keys(),"Trang có bảng")
    cells = 0
    for page,expected in want.items():
        actual = tables[page]
        need(len(expected)==len(actual),f"Số bảng trang {page}")
        for i,(left,right) in enumerate(zip(expected,actual),1):
            need(len(left)==len(right),f"Số hàng trang {page}")
            for j,(x,y) in enumerate(zip(left,right),1):
                need(x==y,f"Trang {page}, bảng {i}, hàng {j} cần {x}, đọc được {y}")
                cells += len(x)
    statements(a,slides,prose,notes)
    return cells,sum(len(names)*len(labels) for _,labels,names,_ in specs.values())


def verify():
    a = Facts()
    counts = []
    for slides,path,pin in [(False,WORD,PINS[0]),(True,PPT,PINS[1])]:
        data = path.read_bytes()
        counts.append(verify_content(data,slides,a))
        # Secondary release fence, never a substitute for checking the contents.
        need(sha256(data).hexdigest()==pin,f"Thay đổi phiên bản {path.name}")
    return {"notice":NOTICE,"ok":True,"word_sections":12,"slides":14,"notes":14,
            "tables":22,"exact_grid_cells":sum(i for i,_ in counts),
            "charts":5,"embedded_books":5,"matched_bars":sum(n for _,n in counts),
            "development_periods":32,"schedules":sum(map(len,a.cards.values())),
            "new_segments":a.segments,"resolved_by_this_command":False}


def main():
    import json
    parser=ArgumentParser(allow_abbrev=False)
    parser.add_argument("--check",action="store_true",required=True)
    parser.parse_args()
    try:
        result=verify()
    except (OSError,KeyError,ValueError,TypeError,IndexError,AttributeError,ZeroDivisionError,BadZipFile,ParseError) as exc:
        result={"notice":NOTICE,"ok":False,"error":str(exc)}
    print(json.dumps(result,ensure_ascii=False))
    return int(not result["ok"])
