# Lời giải và cách tự chấm · P07

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Đề thực hành](EXERCISE.md) · [Công thức và chứng minh](METHODS.md). Ba câu đầu tính theo nghìn đồng. Hai câu cuối tính theo đồng.

## 1. Hạn nhỏ nhất có thể đã mất · 15 điểm

A trước thì A xong lúc 20, B lúc 40. Cả hai muộn nên được 60 + 45 = **105**. B trước thì B xong đúng hạn 20, A xong lúc 40, được 75 + 60 = **135**. Khi mọi việc mất 20 phút thì A dù được làm đầu tiên vẫn muộn. Cận theo từng hồ sơ là 60 + 75 = 135. Đã có lịch đạt cận, đủ chứng minh cực đại cho bài danh nghĩa.

Không thể mang cận này sang mọi lượt thực hiện. Chẳng hạn, xét ca riêng chỉ có A. Cận danh nghĩa của ca này là 60, nhưng nếu A mất 15 phút thì nhận 100. Trong cả bài hai việc, cận được xây theo giả định thời lượng cố định.

Chấm 6 điểm cho hai thứ tự, 5 cho cận và lập luận đạt cận, 4 cho phản ví dụ đúng phạm vi.

## 2. Thấy việc dở thì phải cập nhật xác suất · 20 điểm

A đang làm lúc 15. Đã loại thời lượng 15, vì khi ấy A phải được ghi hoàn tất. Hai trọng số còn lại là 3 và 1 nên giờ xong 20 và 25 có xác suất **3/4 và 1/4**. Người 0 không nhận thêm việc. Không chuyển A dù người khác có thể rảnh.

Giao B cho người 1 ngay phút 15. Theo giả định khách sẵn từ đầu ca nên có thể nhận sớm hơn giờ hẹn 20. Nếu khách chưa có mặt trước giờ hẹn thì phải thêm điều kiện thời điểm sẵn sàng. C không còn ai đủ kỹ năng nhận, mất 8 phí tồn. Vì chưa có hẹn, C không mất 6 phí hủy.

| Phạm vi | Cách tính | Điểm |
|---|---|---:|
| B, C theo dự kiến | 70 − 18 − 6 − 8 | 38 |
| B, C theo kỳ vọng | 38 − (1/5) × 0,4 × 70 | 32,4 |
| Cả ca theo thời lượng thực đúng dự kiến | 80 + 38 | 118 |

B muộn chỉ khi thời lượng B là 25. Phí tiếp quản chuyên môn và phí thông báo thay đổi người hẹn phát sinh cho hai việc khác nhau về bản chất, dù cùng tính trên B.

Chấm 5 điểm cho hậu nghiệm, 5 cho khóa lịch và điều kiện nhận sớm, 6 cho ba giá trị ròng, 4 cho tách phí và giải thích vì sao C còn chờ.

## 3. Khi đủ 30 phút vẫn phải từ chối việc 30 phút · 25 điểm

Ở thời lượng trung tâm, cả hai lịch xong sau 55 phút và nhận 150. Khi thời lượng biến động, thứ tự quyết định việc nào đối mặt với nguy cơ không còn đủ quỹ phút.

- **B trước.** B luôn kịp. A cần ít nhất 30 phút còn lại để được bắt đầu. A bị chặn khi B dài 35 phút, xác suất 1/5. Nếu được nhận thì A luôn kịp. Kỳ vọng bằng 150 − 100/5 = **130**.
- **A trước.** A luôn kịp. B cần ít nhất 35 phút còn lại. B bị chặn khi A dài 30 phút, xác suất 1/5. Nếu được bắt đầu, B muộn chỉ khi A dài 25 và B dài 35 phút, xác suất (3/5)(1/5) = 3/25. Tổn thất khi đó là 20. Kỳ vọng bằng 150 − 50/5 − 20 × 3/25 = **137,6**.

Chọn A trước nếu tối đa hóa kỳ vọng. Với thời lượng thực A = 30 và B = 25, A trước chỉ thu **100** vì phải bỏ B, còn B trước thu **150**. Khi quyết định nhận B, trưởng ca chưa biết B sẽ mất đúng 25 phút. Sử dụng thông tin này để nhận B sẽ làm sai phép thử. Trước mỗi lượt phải khóa thứ tự. Cả hai lịch cùng dùng một cặp thời lượng tiềm ẩn theo mã việc, kể cả khi một lịch bỏ một việc.

Chấm 8 điểm cho từng kỳ vọng, 4 cho kết quả khi thực hiện và 5 cho mô tả cách so theo cặp không nhìn trước.

## 4. Một khách giải thích toàn bộ chênh lệch tiền · 25 điểm

Chạy đoạn dưới từ gốc kho sau lệnh xuất CSV trong đề. Bật các câu lệnh kiểm bằng Python thông thường, tránh cờ `-O`.

~~~python
from csv import DictReader

print("Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận")
plans = {k: {} for k in ("baseline", "p07", "reference", "candidate")}
with open("runs/p07_baitap/record.csv", encoding="utf-8", newline="") as f:
    for x in DictReader(f):
        entries = plans[x["method"]]
        i = int(x["id"])
        assert i not in entries
        served = x["worker"] != ""
        assert served == (x["end"] != "") == (x["start"] != "")
        gross = int(x["value"]) if served else 0
        late = (40 * gross) // 100 if served and int(x["end"]) > int(x["due"]) else 0
        owner = 18000 if served and x["owner"] not in ("", x["worker"]) else 0
        change = 6000 if x["booked"] not in ("", x["worker"]) else 0
        queue = 0 if served else 8000
        net = gross - late - owner - change - queue
        cols = ("gross", "late_fee", "owner_fee", "change_fee", "queue_fee", "net")
        assert (gross, late, owner, change, queue, net) == tuple(int(x[k]) for k in cols)
        entries[i] = net
assert all(set(rows) == set(range(144)) for rows in plans.values())
a, b = plans["reference"], plans["candidate"]
print(sum(a.values()), sum(b.values()))
print({i: b[i] - a[i] for i in a if b[i] != a[i]})
~~~

Kết quả là **7.104.323**, **7.032.596** và `{26: -71727}`. Những việc khác vẫn có thể khác người hoặc thời điểm.

Mã 26 đã hẹn người 3 lúc 230. Cả hai lịch dự kiến chuyển cho người 11 và mất 6.000 vì thay đổi hẹn. Không có chủ quan hệ nên không trừ 18.000. Phương án danh nghĩa làm từ 200 đến 220 được 63.727 − 6.000 = 57.727. Phương án kỳ vọng xếp 335–355. Xem các hàng `worker=11` của lịch này, hồ sơ ngay trước mã 26 hoàn tất đúng phút 340. Chỉ còn 20 phút, chưa đủ mức an toàn 20 + 5, vì vậy hồ sơ tồn và chịu −8.000 − 6.000 = −14.000. Không mất thêm phí trễ vì chưa phục vụ.

Dùng bảng thứ hai của lệnh `verify` để xem cận, vì CSV chỉ chứa dòng nghiệp vụ. Cả hai có điểm phần còn lại 2.991.365 theo thời lượng danh nghĩa và cận 3.024.660. Khoảng hở 33.295 đồng chưa chứng minh lịch nào tối ưu. Kỳ vọng dự báo của ứng viên cao hơn 9.421. Không được lấy cận phần còn lại trừ điểm thực hiện cả ca.

Chấm 10 điểm cho mã kiểm không thiếu, trùng hoặc sai khoản phí, 5 cho hai tổng và tập chênh, 6 cho giải thích quyết định ở phút 340, 4 cho phạm vi cận.

## 5. Chi phí phát sinh có thể làm đổi quyết định · 15 điểm

~~~python
from csv import DictReader
from pathlib import Path

print("Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận")
def paired(file, field):
    seen = {}
    with Path("research/shift_assignment", file).open(encoding="utf-8", newline="") as f:
        for x in DictReader(f):
            k = x["policy"]
            if x["scenario"] == "absence" and k in ("reference", "candidate"):
                key = int(x["seed"]), k
                assert key not in seen
                seen[key] = int(x[field])
    assert len(seen) == 60
    return sum(seen[s, "candidate"] - seen[s, "reference"] for s in range(19701, 19731))

delta = paired("development/observations.csv", "score")
more = paired("posthoc/appointments.csv", "delayed_over_30")
assert delta > 0 and more > 0
print(delta, more, delta // more + 1)
~~~

Trên 30 ca được thêm 596.444 đồng nhưng có thêm 286 − 237 = **49** cuộc hẹn bắt đầu trễ trên 30 phút trong nhóm đã phục vụ. Số hẹn hủy lại giảm 3. Nếu trừ c cho mỗi lần trễ thuộc nhóm này, chênh tổng là 596.444 − 49c. Tại 12.172 còn +16 đồng, tại **12.173** còn −33 đồng. Lấy 46 làm mẫu số sẽ đánh đồng lịch bị hủy với lịch đã phục vụ trễ hẹn.

> Tôi giữ cách xếp theo thời lượng danh nghĩa làm đối chứng chính. Ứng viên tăng bình quân 19.881 đồng mỗi ca nhưng thêm 49 hẹn đã phục vụ trễ trên 30 phút. Cần kiểm phí bồi hoàn có trùng tổn thất hoàn tất muộn không. Đây là mẫu phát triển giả lập, chưa biết liệu khách có mặt sớm hơn hẹn hoặc thời lượng có cận chắc chắn. Lần thử sau cần chốt cả ngưỡng lỡ hẹn trước khi xem kết quả.

Chấm 5 điểm cho đúng hai chênh lệch, 5 cho bất đẳng thức và mốc nguyên, 5 cho khuyến nghị có điều kiện.

**Tự kiểm.** Mục tiêu luyện tập là từ 80/100. Nếu dùng dữ liệu tương lai để chọn lịch, chuyển việc đã bắt đầu hoặc khẳng định cận danh nghĩa bảo đảm kết quả thực tế thì cần sửa lại phần đó trước khi coi mình đã nắm bài. Đây là thước đo học tập riêng, không đánh giá hiệu quả sản phẩm.
