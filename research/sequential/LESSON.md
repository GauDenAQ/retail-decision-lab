# Thực hành P12 · Có nên tin một lần thử thắng sớm?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Sau buổi này, học viên cần phân biệt được tín hiệu đủ mạnh, quyết định đúng và hiệu quả kinh tế. Chỉ dùng dữ liệu giả lập của bài. Đơn vị tiền là nghìn đồng cho kỳ 90 ngày. Xem [giao thức](PROTOCOL.md) trước khi mở [kết quả](TABLES.md).

## Đề thực hành

### 1. Lập kế hoạch với ngân sách tròn ngày · 20 điểm

Ba nhóm 0, 1, 2 có lưu lượng bằng nhau, mỗi nhóm 14 người/ngày. Mỗi ngày tuyển được tối đa 2 cặp ở từng nhóm. Mỗi nhóm có tối đa 28 ngày tuyển và cỡ mẫu phải là bội dương của 20 cặp. Một cặp gồm hai người độc lập, một ở mỗi nhánh. Độ lệch chuẩn mỗi nhánh lần lượt là 4, 7, 10. Giá mỗi cặp là 1, 2, 3 và mỗi ngày còn tuyển thu thêm 4, 6, 8.

Hãy liệt kê hết các bộ cỡ mẫu và chọn bộ tối thiểu hóa phương sai của chênh lệch trung bình có trọng số bằng nhau khi có 400. Làm lại với 299 và 440. Nếu không đủ để ước lượng cả ba nhóm thì dừng kế hoạch. Vì sao không thể kết luận cách chia có phương sai nhỏ nhất cũng cho lãi cao nhất?

### 2. Đọc quyết định trước khi mở đáp án · 25 điểm

Chạy lần lượt từ gốc kho. Ở lệnh đầu hãy che phần `effect_after_scoring` và `metrics`, chỉ đọc `groups`. Dùng cùng hạt và chỉ số cho cả bốn lệnh.

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONIOENCODING = "utf-8"
$env:OMP_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -m research.sequential.demo --seed 5201 --index 0 --scenario delayed --method adjacent
.\.venv\Scripts\python.exe -m research.sequential.demo --seed 5201 --index 0 --scenario mixed --method adjacent
.\.venv\Scripts\python.exe -m research.sequential.demo --seed 5201 --index 0 --scenario delayed --method fixed
.\.venv\Scripts\python.exe -m research.sequential.demo --seed 5201 --index 0 --scenario delayed --method peek
```

Hạt này có lưu lượng (77, 106, 57) và công suất tuyển (11, 15, 8) cặp/ngày. Chi phí như phần 1. Kế hoạch (80, 180, 100). Nhận đến cuối ngày, tối đa bằng kế hoạch. Nhãn đến sau 7 ngày ở `delayed` và ngay trong ngày ở `mixed`. Tại một mốc, chỉ tính Z bằng số cặp có nhãn theo đúng mốc. Chọn nhóm nếu Z vượt ngưỡng trên, dừng không chọn nếu Z dưới −1,5. Nếu không vượt ở mốc cuối thì không chọn.

- Cho từng nhóm, ghi ngày chốt, số cặp dùng cho Z lúc chốt, số đã nhận, số ngày có tuyển, phí và quyết định ở lệnh đầu.
- Nhóm nào dừng sớm? Bao nhiêu cặp của nhóm tới sau mốc cần đo nhưng vẫn tốn tiền? Khi nhãn đến ngay thì thay đổi những gì?
- So sánh ba cách đọc cùng tín hiệu nhóm 1 ở `delayed`. Tại sao chúng có thể chọn khác nhau?

### 3. Tự tính sổ thu chi và lỗi · 25 điểm

Bây giờ mở hiệu ứng thật. Trong thử, mỗi cặp chỉ có một người nhận tác động. Từ ngày kế tiếp sau khi chốt, nhóm được chọn nhận tác động trên **toàn bộ** lưu lượng. Tính lãi, phần thiệt so với biết trước dấu ngay đầu kỳ và tách thiệt thành phí, phần mất trong khi thử và phần mất sau khi chốt. Tính các cờ báo nhầm, chọn có hại, bỏ sót, chọn sai và công suất tại lệnh đầu. Việc các cặp trong nhóm có hại đã được nhận có làm cờ chọn có hại bật lên không?

### 4. Bảo vệ kết luận · 30 điểm

1. Dùng hai biến chuẩn độc lập X, Y cho hai khối. Chứng minh xem X rồi xem (X+Y)/√2 với cùng ngưỡng 2,128045… có thể vượt ngân sách 5% ở họ ba nhóm toàn không, ngay cả khi dừng dưới ở −1,5. Có được dùng công thức hai phép thử độc lập không?
2. Đối chiếu [bảng kết quả](TABLES.md) ở toàn không và khi độ lệch chuẩn tăng 50%. Tại sao không được chọn `peek` chỉ vì nó thắng lệnh thứ tư? Có thể kết luận không còn nguy cơ khi mô phỏng không ghi nhận ca có hại nào không?
3. Chỉ ra một thông tin mà người thiết kế không được đọc khi chọn, một giả định cần cho cận và một phép kiểm có thể phát hiện lỗi khi thay đổi mã.

---

## Lời giải dành cho người hướng dẫn

### 1. Vét cạn nhỏ

Một nhóm có tối đa 56 cặp, do đó chỉ có thể chọn 20 hoặc 40. Với 20 cặp, cần 10 ngày, phí mỗi nhóm là 60, 100, 140. Với 40 cặp, nhân đôi cả hai khoản. Các trọng số bằng 1/3. Do hai nhánh độc lập, phương sai cần giảm là V = (2/9) Σ σ²/n. Dùng 180V để tính bằng số nguyên.

| Cỡ mẫu 0 / 1 / 2 | Chi | 180V |
|---|---:|---:|
| 20 / 20 / 20 | 300 | 330 |
| 40 / 20 / 20 | 360 | 314 |
| 20 / 40 / 20 | 400 | 281 |
| 20 / 20 / 40 | 440 | 230 |
| 40 / 40 / 20 | 460 | 265 |
| 40 / 20 / 40 | 500 | 214 |
| 20 / 40 / 40 | 540 | 181 |
| 40 / 40 / 40 | 600 | 165 |

Ngân sách 299 không đủ. Ở 400 tăng nhóm 1, ở 440 tăng nhóm 2. Chênh lệch mục tiêu là lượng nhiễu tại cỡ mẫu cố định. Lãi còn phụ thuộc dấu, độ lớn hiệu ứng, ngày còn lại và xác suất chọn. Thử thay riêng dấu nhóm 2 sẽ thấy V giữ nguyên.

### 2. Quyết định và chi phí

| Nhóm | Ngày chốt | Cặp trong Z | Đã nhận | Ngày có tuyển | Phí | Kết luận |
|---|---:|---:|---:|---:|---:|---|
| 0 | 15 | 80 | 80 | 8 | 112 | Không chọn khi đủ mẫu |
| 1 | 19 | 180 | 180 | 12 | 432 | Không chọn khi đủ mẫu |
| 2 | 12 | 40 | 96 | 12 | 384 | Dừng dưới |

Nhóm 2 đạt 40 cặp vào ngày 5. Đến ngày 12 mới thấy Z ≈ −1,814. Đã nhận min(100, 12 × 8) = 96, có 56 cặp ngoài mốc, chi 96 × 3 + 12 × 8 = 384. Nếu nhãn đến ngay thì chốt ngày 5, nhận 40, chi 160. Tổng phí của ba nhóm giảm từ 928 xuống 704. Các nhóm chốt sớm hơn bảy ngày và giữ nguyên quyết định.

Ở nhóm 1, `peek` chọn khi Z ≈ 2,156 vượt 2,128 vào ngày 11. Quy tắc `adjacent` cần 2,902 ở mốc đầu. Mốc cuối, Z ≈ 2,261 thấp hơn 2,297 nên vẫn không chọn. `fixed` chỉ nhìn mốc cuối, cần 2,128 nên chọn. Mỗi phép xem trung gian tiêu một phần xác suất báo nhầm cho phép.

### 3. Bảng cân đối

Hiệu ứng là (0, 1,70, −1,90). Không có nhóm được chọn, phần sau chốt bằng 0. Phần trong thử bằng 180 × 1,70 − 96 × 1,90 = 123,60. Lãi là 123,60 − 928 = **−804,40**. Biết trước dấu thì chọn nhóm 1 từ ngày đầu, được 90 × 106 × 1,70 = 16.218. Tổng thiệt là **17.022,40**, gồm

- Phí 928.
- Khi thử, 19 × 106 × 1,70 − 123,60 = 3.300,20.
- Sau chốt, (90 − 19) × 106 × 1,70 = 12.794,20.

Báo nhầm và chọn có hại đều bằng 0. Bỏ sót và chọn sai đều bằng 1. Công suất ở lần thử này bằng 0/1. Dù không chọn nhóm âm, phần thiệt trong thời gian đo vẫn có 96 × 1,90. Không thể dùng một mình cờ chọn có hại để thay thế sổ thiệt hại.

### 4. Phản biện

- Đặt a = 1/60 và z = Φ⁻¹(1−a). Hai sự kiện rời nhau X > z và {0 ≤ X ≤ z, Y > √2 z} đều dẫn đến chọn. Xác suất ít nhất a + (1/2−a)Φ(−√2 z) ở mỗi nhóm. Độc lập **giữa** ba nhóm cho cận dưới 5,10045% của cả họ. Hai thống kê trong một nhóm có chung X, tương quan 1/√2. Xem [phép tính và cận](MATH.md).
- Một đường đi thuận lợi không đủ đánh giá quy tắc. Với phân phối kế hoạch, `peek` báo nhầm 11,78%, `adjacent` 4,76%. Khi tăng độ lệch chuẩn, hai số lên 41,16% và 27,02%. Quy tắc `guard` chỉ được bảo đảm trong giới hạn đã giả định. Một ô trống biến cố cũng có sai số lấy mẫu. Với 300.000 lượt độc lập, cận trên một phía 95% sau 0 lần quan sát là khoảng 0,000999%.
- Ví dụ kiểm soát truy cập là thay mọi nhãn sau khi dừng bằng giá trị thiếu, quyết định và chi phí phải đứng yên. Xóa một khối thật sự đã dùng phải gây lỗi. Thử sửa khoản chi của nhóm 2 thành 160 ở `delayed`, bộ đối soát phải bác. Cận cần các mốc đã chốt, mô hình nhiễu chuẩn với tỷ lệ thích hợp và khối tăng thêm độc lập. Không được đưa hiệu ứng thật cho bộ chọn.

**Cách chấm.** Phần 1 dành 10 điểm cho bảng và 10 cho quyết định, lý do. Phần 2 chia 10 điểm cho bảng, 10 cho trễ và 5 cho khác biệt ngưỡng. Phần 3 chia 15 cho cân đối và 10 cho cờ. Mỗi ý phần 4 được 10 điểm. Đề xuất đạt từ 80/100 và phải tính cả cặp đã nhận, phân biệt báo nhầm với bỏ sót và giữ bí mật nhãn tương lai.

**Mở rộng.** Hãy thay vét cạn bằng quy hoạch động theo chi phí nguyên rồi đối chiếu mọi dòng của bảng nhỏ. Nếu đưa thêm một mốc sau khi thấy tín hiệu gần ngưỡng, hãy giải thích vì sao phải xây lại cơ chế kiểm soát trước khi diễn giải số mới. Bài tập chỉ xét mô phỏng ngoại tuyến.

