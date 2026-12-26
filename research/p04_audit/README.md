# P04 · Khi vốn thực hiện vượt dự toán

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

Cả ba quy tắc đều đạt giới hạn khi lập kế hoạch ở 10/10 lượt và vượt vốn mô phỏng ở cùng sáu seed 62, 207, 954, 811, 9037, 661. Mỗi lượt có 10.000 hồ sơ, trần 550.000 nghìn đồng. Các số tiền dưới đây tính bằng **nghìn đồng**, KPI tính trên 12 tháng. Cùng một seed dùng chung biến động cho cả ba quy tắc.

| Quy tắc | KPI bình quân | Vốn còn dư lúc lập kế hoạch, bình quân | Phần vượt bình quân 10 lượt | Bình quân riêng 6 lượt vượt | Vượt lớn nhất |
|---|---:|---:|---:|---:|---:|
| Theo bậc PD · baseline | 93.013,46 | 17,73 | 8.044,58 | 13.407,64 | 17.783,65 |
| Theo hiệu quả vốn · density | 123.770,85 | 14,37 | 8.617,16 | 14.361,94 | 20.571,60 |
| Đề xuất · solve | 124.392,48 | 7,41 | 8.764,27 | 14.607,12 | 20.908,09 |

**Giải thích một lần vượt.** Ở seed 811, `solve` lập kế hoạch 549.978,22 và còn dư 21,78. Mức sử dụng thay đổi làm vốn tăng 20.929,87 lên 570.908,09. Trừ phần dư ban đầu, vốn vượt 20.908,09. Điểm ròng là 137.084,94. Tổn thất mô phỏng 32.896,21 vẫn dưới mức 50.000. Cả hai đối chứng cũng vượt vốn ở lượt này.

**Kiểm tra khi thay trần.** Thử riêng seed 2301, loại khỏi thống kê trên. Khi hạ `capital_each` từ 55 xuống 48, bộ giải lập lại kế hoạch. Vốn thực hiện giảm từ 559.126,92 xuống 487.497,33. Số sau vượt trần đã hạ 7.497,33 nhưng thấp hơn mốc gốc 62.502,67. KPI giảm từ 128.023,98 xuống 115.425,72. Một lượt bổ sung chưa đủ để chọn mức dự phòng.

## Chạy kiểm tra

Từ gốc kho, dùng Python của môi trường dự án. Lệnh đầu tạo lượt mới nếu chưa có thư mục kết quả. Thay đối số của lệnh thứ hai bằng đường dẫn tới thư mục con P04 vừa tạo. Ví dụ dùng thư mục gốc của lượt 811 còn lưu trên máy thử.

```powershell
.\.venv\Scripts\python.exe lab.py run P04 --profile standard --seed 811
.\.venv\Scripts\python.exe research/p04_audit/audit.py runs/20261226T190157Z_holdout_P04_76cf72d8/811/P04
.\.venv\Scripts\python.exe -m pytest -q research/p04_audit
.\.venv\Scripts\python.exe research/p04_audit/replay.py --fresh
```

[Kiểm toán](audit.py) chỉ đọc. API `from research.p04_audit.audit import audit` rồi `audit(folder)` trả từ điển hoặc ném `ValueError`. CLI trả JSON, mã 0 nếu đối chiếu khớp dù vốn thực hiện vượt trần, mã 1 khi tệp hỏng, thiếu, sai phiên bản hoặc sai số liệu. Trong `methods`, `delta_capital` so vốn thực hiện với trần cấu hình, `delta_original` so với 55 × n. `excess_capital` và `excess_original` giữ phần dương. Cờ vượt dùng dung sai tuyệt đối 0,0000001 nghìn đồng.

[Tái kiểm](replay.py) mặc định đọc 10 thư mục gốc. Thêm `--fresh` để tái tạo chúng trong thư mục tạm khi chỉ có bản phát hành. Cả hai cách đối chiếu mã băm đầu vào, quyết định và điểm với [báo cáo](../../reports/evaluation.json), rồi chạy thêm hai cấu hình seed 2301 riêng. [Bằng chứng](evidence.json) cho kết quả trùng nhau khi đọc tệp cũ và khi tính lại trên máy thử. [19 kiểm thử](test_audit.py) gồm sổ tính tay, trần bằng 0, biến động chấm điểm và chỉnh sửa tệp kể cả sau khi tính lại mã băm.

## Căn cứ và giới hạn

Bộ kiểm toán dựng lại hồ sơ từ luồng ngẫu nhiên thứ nhất, biến động ẩn từ luồng thứ ba. Từ hạn mức cũ, thu nhập, chi tiêu, độ hoạt động, rủi ro và bậc tăng, bộ kiểm toán tính lại số rút, EAD, vốn, tổn thất và thu ròng theo [quy ước P04](../../projects/P04/README.md). Khi chấm, xác suất sử dụng được nhân với biến động nhu cầu và chặn ở 1. Xác suất vỡ nợ thay đổi tổn thất và điểm, vốn thay đổi theo EAD. Hồ sơ chuyển xem xét chỉ đóng góp giá trị thông tin trừ chi phí.

Mã kiểm toán không nhập bộ giải, bộ chấm hay bộ sinh dữ liệu của dự án. Việc tái tạo dùng cùng giả định và thư viện ngẫu nhiên. Kết quả chứng minh tính nhất quán nội bộ trên những seed này. Tần suất 6/10 chưa đo được xác suất vượt vốn ngoài thực tế. Mã băm phát hiện thay đổi so với bản tham chiếu, không xác thực nguồn gốc nếu toàn bộ hồ sơ và tham chiếu cùng bị thay. Đổi phiên bản thư viện hoặc nền tảng có thể làm khác mã băm dù điểm gần nhau.
