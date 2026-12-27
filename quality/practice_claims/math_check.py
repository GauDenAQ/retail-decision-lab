"""Independent arithmetic for all four projected cases. Monetary units follow each case."""
from fractions import Fraction as F
from itertools import product
from statistics import mean

from .core import CODES, OPEN, equal, require, rubric


def show(number):
    return str(number).replace("-", "−")


def check_text(blocks, where, *phrases):
    s = " ".join(blocks)
    for p in phrases:
        require(p in s, f"{where} • thiếu hoặc sai {p!r}")


def percentage(rows):
    return [[name]+[f"{v}%" for v in row] for name,row in rows.items()]


def portfolio(t, notes, face, inputs, scores):
    rows = inputs["QP08"]
    equal(t[4], [["Cú sốc","Lỗ của X","Lỗ của Y"]]+percentage(rows), "P08 tỷ lệ lỗ đồng thời")
    check_text(face[4], "P08 đề", "100 triệu đồng", "10%", "2% số vốn thực chuyển",
               "trung bình hai khoản lỗ lớn nhất", "trừ một nửa")
    x,y = zip(*rows.values())
    equal(mean(x),mean(y),"P08 lỗ biên")
    def value(moved,second):
        fees = F(moved*2,100)
        losses = [F((100-moved)*a+moved*b,100) for a,b in zip(x,second,strict=True)]
        # Worst half of the four complete rows. No marginal sorting here.
        tail = sum(sorted(losses)[2:])/2
        net = 10 - fees - mean(losses)
        return net,tail,net-tail/2
    keep = value(0,y)
    split = value(50,y)
    bad = value(50,sorted(y))
    equal((keep[2],*split,*bad[1:]),scores["P08"],"P08 • 6 ô")
    require(split[2]>keep[2]>bad[2] and split[0]==bad[0]<keep[0], "P08 thứ tự phải đảo")
    check_text(face[5], "P08 kết quả", f"lỗ bình quân {mean(x)}%",
               f"lãi là {split[0]} triệu đồng. Lỗ đuôi là {split[1]} triệu đồng",
               f"{split[0]} − {split[1]} ÷ 2 = {split[2]}",
               f"lỗ đuôi tăng lên {bad[1]} triệu. Điểm còn {bad[2]}, thấp hơn mức {keep[2]}")
    losses = ", ".join(map(str,x))
    check_text(notes[5],"P08 ghi chú",f"giữ X có bốn mức lỗ {losses} triệu",
               f"Y có thứ tự {losses} giống X",f"Lãi bình quân là {keep[0]} triệu, đuôi là {keep[1]} triệu",
               f"tăng từ {split[1]} lên {bad[1]} triệu",f"điểm giảm còn {bad[2]}")
    check_text(notes[13],"P08 phản biện", f"đuôi {split[1]}, cách còn lại cho đuôi {bad[1]}")


def queue(t, notes, face, inputs, scores):
    a,start,length,due = inputs["QP09"]["A"]
    b,arrive,minutes,deadline = inputs["RP09"]["B"]
    first = start+length
    back, repair = first+12, (length+1)//2
    end = arrive+minutes
    soon = max(end,back)+repair
    equal(due,deadline,"Hạn hai hồ sơ")
    require(first<arrive<back<end-1<due<soon and end-1+repair==due, "P09 thứ tự sự kiện")
    def completed(duration):
        # B occupies a continuous half-open interval. Find a free window for the repair.
        occupied = set(range(arrive,arrive+duration))
        fits = any(occupied.isdisjoint(range(u,u+repair)) for u in range(back,due-repair+1))
        return int(arrive+duration<=deadline)+int(fits)
    equal((back,repair,soon,completed(minutes),completed(minutes-1)),scores["P09"],"P09 • 5 ô")
    check_text(face[6],"P09 đề",f"Phút {start}",f"A cần kỹ năng {a} trong {length} phút",
               f"Phút {due}", "sau 12 phút", f"Đến phút {first} mới mở")
    equal(t[7], [
        ["Phút","Dữ kiện vừa biết","Quyết định của trưởng ca"],
        [str(first),"A xong lần đầu và cần sửa","Chờ A trở lại sau 12 phút"],
        [str(arrive),f"B đến, cần kỹ năng {b} trong {minutes} phút",f"Giao B ngay, hạn ở phút {deadline}"],
        [str(back),f"A trở lại, cần kỹ năng {b} trong {repair} phút","Đưa A vào hàng chờ vì B đang làm"],
        [str(end),"B xong và không cần sửa",f"Bàn giao A vì {end} + {repair} = {soon}, quá giờ"],
    ],"P09 nhật ký")
    check_text(face[7],"P09 giới hạn","Chỉ B hoàn tất trong ca, A vẫn chờ sửa",
               f"B chỉ mất {minutes-1} phút, A có thể sửa từ phút {end-1} đến {due}. Cả hai đều đúng hạn")
    check_text(notes[7],"P09 ghi chú", f"{first} cộng 12 bằng {back}",
               f"{end} cộng {repair} bằng {soon}. Đây là mốc giả định",
               "không được bắt đầu sửa", "chỉ tính một hồ sơ đúng hạn", f"từ {end-1} đến {due}")
    return arrive, f"{end} + {repair} = {soon}"


def retention(t, notes, face, inputs, scores):
    forecast = inputs["QP10"]
    equal(t[8],[["Khách","M0","M, ngày 1","M, ngày 7","N0","N, ngày 1","N, ngày 7"]]
          + percentage(forecast), "P10 dự báo")
    check_text(face[8],"P10 đề","90 ngày","100 nghìn đồng","6 nghìn đồng","bằng 0")
    options = []
    for col in (0,3):
        possible = [(0,"",0)]
        for client,row in forecast.items():
            possible.extend((row[col+j]-row[col]-6,client,j) for j in (1,2))
        options.append(max(possible))
        require(all(v<0 for v,_,day in possible if day==2),"P10 ngày 7 phải lỗ")
    # Only now release the probability table. Never re-optimize the two plans.
    after = inputs["RP10"]
    equal(t[9],[["Xác suất mở sau","Không liên hệ","Hỗ trợ ngày 1","Hỗ trợ ngày 7"]]
          + percentage(after), "P10 mở sau")
    excess, profit = [], []
    base = sum(F(v*(100-v),10000) for values in after.values() for v in values)/6
    for i,(predicted,client,action) in enumerate(options):
        group = "MN"[i]
        d = (0,1,7)[action]
        row = after[client]
        realized = row[action]-row[0]-6
        profit.append(realized)
        check_text(face[9], "P10 danh sách "+group, f"{group} chọn {client} ngày {d} Dự báo lãi {predicted} nghìn đồng. Khi chấm, "
                   f"{row[action]} − {row[0]} − 6 = {show(realized)} nghìn đồng")
        # Integrate over Y=0 and Y=1 separately; compare with the Bayes risk.
        loss = F()
        errors = []
        for k,actuals in after.items():
            for j,rate in enumerate(actuals):
                p,q = F(rate,100),F(forecast[k][i*3+j],100)
                errors.append(q-p)
                loss += p*(1-q)**2 + (1-p)*q*q
        excess.append(loss/6-base)
        equal(excess[-1],mean(e*e for e in errors),"P10 Brier phân rã")
        equal(errors, [0,F(1,25),0,0,-F(1,25),0] if i==0 else [F(1,10)]*6, "P10 hướng sai số")
    delta = profit[1]-profit[0]
    equal((options[0][0],options[1][0],*excess,*profit,delta),scores["P10"],"P10 • 7 ô")
    check_text(face[9],"P10 N trừ M",f"N hơn M {delta} nghìn đồng",
               f"{profit[1]} − ({show(profit[0])}) = {delta} nghìn đồng")
    require(excess[0]<excess[1] and delta>0, "P10 hai thước đo phải đảo thứ tự")
    check_text(face[10],"P10 Brier",f"{excess[0]} Phần Brier tăng thêm của M", "2 × 0,04² ÷ 6",
               "0,01 Phần Brier tăng thêm của N", "Cả sáu ô đều cao hơn 0,10")
    equal(excess[1],F("0.01"),"P10 Brier N")
    check_text(notes[10],"P10 mức nền",format(base.numerator,",").replace(",",".")+"/"+
               format(base.denominator,",").replace(",","."),"p(1 − p) + (q − p)²")
    for k, (gain, person, action) in enumerate(options):
        row = forecast[person][k*3:k*3+3]
        check_text(notes[9],"P10 số dự báo",f"{row[action]} trừ {row[0]} trừ 6 bằng {gain} nghìn")
    check_text(notes[9],"P10 ghi chú",f"Lãi chấm của N trừ M là {profit[1]} trừ âm {abs(profit[0])} bằng {delta} nghìn đồng")


def cost(plan, need, fee):
    """Trip even when zero loaded. No unmet demand is carried to day 1."""
    stock = unpaid = holding = 0
    for day, demand in enumerate(need):
        if plan is not None and plan[0]==day:
            stock = max(stock,plan[1])
        unpaid += max(0,demand-stock)
        stock = max(0,stock-demand)
        holding += 2*stock
    terminal = max(0,3-stock)
    return (fee if plan is not None else 0)+holding+5*(unpaid+terminal), unpaid,terminal


def inventory(t, notes, face, inputs, scores):
    forecast = [inputs["QP13"][k][0] for k in ("D0","D1")]
    equal(forecast,[0,0],"P13 dự báo")
    check_text(face[11],"P13 đề","0 bó và chứa tối đa 4 bó","D0 và D1 đều có nhu cầu dự báo bằng 0",
               "7 nghìn đồng","2 nghìn đồng","5 nghìn đồng","mục tiêu 3 bó","9 nghìn đồng","ít chuyến hơn")
    plans = [None,*product((0,1),range(5))]
    def choose(fee):
        return min(plans, key=lambda plan: (cost(plan,forecast,fee)[0],int(plan is not None)))
    opt, higher = choose(7),choose(9)
    low = cost(opt,forecast,7)[0]
    skip = cost(None,forecast,7)[0]
    equal(cost(opt,forecast,9)[0],skip,"P13 hòa phí 9")
    equal(higher,None,"P13 ưu tiên ít chuyến")
    equal(cost((0,0),forecast,7), (22,0,3), "P13 phí chuyến rỗng")
    for units in range(5):
        equal(cost((0,units),forecast,7)[0]-cost((1,units),forecast,7)[0],2*units,"P13 chi giữ")
    actual = [inputs["RP13"][k][0] for k in ("D0","D1")]
    paid,s,tgt = cost(opt,actual,7)
    other,u,v = cost(None,actual,7)
    equal((*opt,low,int(higher is not None),s,tgt,paid,other),scores["P13"],"P13 • 8 ô")
    check_text(face[12],"P13 sau mở",f"tốn {paid} nghìn đồng", f"nạp đến {opt[1]} bó đầu ngày D{opt[0]}",
               f"{actual[0]} bó ở D0 và {actual[1]} bó ở D1",f"7 + {opt[1]} × 2 = {low} nghìn đồng",
               f"Bỏ qua tốn {skip} nghìn đồng",f"hai cách cùng tốn {skip} nghìn đồng nên chọn 0 chuyến")
    equal(t[12],[
        ["Khi đã biết cầu","Thiếu phục vụ","Hụt cuối kỳ","Chi phí (nghìn đồng)"],
        ["Lịch chuẩn",f"{s} bó",f"{tgt} bó",f"7 + 5 × ({s} + {tgt}) = {paid}"],
        ["Bỏ qua",f"{u} bó",f"{v} bó",f"5 × ({u} + {v}) = {other}"],
    ],"P13 bảng chi")
    check_text(notes[12],"P13 ghi chú", f"nạp D{opt[0]} đến {opt[1]} bó",
               f"7 cộng {opt[1]} nhân 2 bằng {low} nghìn", f"tổng của {s} và {tgt}",f"được {paid} nghìn",f"bằng {other} nghìn",f"tốn {cost((1,2),actual,7)[0]} nghìn")


def claims(slides,t,notes,cases,inputs,scores):
    face = {i:[s for k,s in shapes] for i,shapes in slides.items()}
    where = dict(zip(OPEN,("4–5","6–7","8–10","11–12"),strict=True))
    def entry(c):
        return [c,cases[c]["topic"],"Trang "+where[c] if c in where else "Trên web"]
    equal(t[2],[["Bài","Chủ đề","Nơi xem"]*2]+[entry(a)+entry(b)
          for a,b in zip(CODES[:6],CODES[6:],strict=True)],"Bảng chọn bài")
    for c,span in where.items():
        first,last = map(int,span.split("–"))
        for i in range(first,last+1):
            require(face[i][0].startswith(c+". "), f"Nhầm bài trang {i}")
            check_text(notes[i], f"Nguồn trang {i}", "problems."+c)
    equal([i for i in range(4,13) if "training/defense/questions.md" in face[i][2]],
          [int(a.split("–")[0]) for a in where.values()], "Trang đề")
    equal([s for k,s in slides[3] if k=="Panel heading"],
          ["2 phút đầu","3 phút tiếp","3 phút phản biện","2 phút cuối"],"Mười phút")
    check_text(face[3],"Nhịp bảo vệ","10 phút","P09, chỉ chốt quy tắc nhận việc và cách đếm")
    portfolio(t,notes,face,inputs,scores)
    arrive, arithmetic = queue(t,notes,face,inputs,scores)
    retention(t,notes,face,inputs,scores)
    inventory(t,notes,face,inputs,scores)
    equal([r[0] for r in t[13][1:]],list(OPEN),"Bài phản biện")
    check_text(t[13][1],"Vai P08","bình quân 4%")
    check_text(t[13][2],"Vai P09",f"Ở phút {arrive}")
    check_text(t[13][3],"Vai P10","một kết quả quan sát")
    check_text(t[13][4],"Vai P13","Giao đủ ba bó")
    equal(t[14][0],["Tiêu chí","Bằng chứng trong bài làm minh họa","Điểm"],"Bảng tự chấm")
    # Points for demonstrated criteria in the example, not scores inferred for a learner.
    example = [4*5,3*10,1*10,2*5,1*5]
    for row,earned,(top,_) in zip(t[14][1:],example,rubric(),strict=True):
        equal(row[-1],f"{earned} / {top}","Tự chấm "+row[0])
    check_text(t[14][2],"Phản biện P09",arithmetic,"Chỉ B xong")
    check_text(face[14],"Thang điểm",f"{sum(example)} điểm","thang 100","80/100")
    check_text(notes[14],"Tự chấm","ví dụ giả định","10 trên 20","10 trên 15","được 5 điểm")
    equal([s for k,s in slides[15] if k=="Explanation"],
          ["python -B -m training.defense --case P10 --"+v for v in ("ask","reveal","answer")],
          "Lệnh P10 và thứ tự khóa")
