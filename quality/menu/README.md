# P02 · Kiểm lại biểu phí và quyền hoãn

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết quả phát triển không ủng hộ thay đối chứng danh nghĩa.** Phương án giảm hối tiếc mất trung bình 1.044,71 nghìn đồng so với đối chứng ở cơ sở. Tại kịch bản bất lợi, nó hơn đối chứng 2.849,79 nghìn nhưng vẫn lỗ cả 30 lần. Ngay cả biểu phí tốt nhất khi biết trước tình huống cũng lỗ 29/30 lần nếu bắt buộc mở hai bậc.

Đã dùng đủ 30 hạt phát triển 4601–4630 của [giao thức P02](../../pilots/pricing/PROTOCOL.md). Mỗi hạt có 1.000 hồ sơ, giữ nguyên khi chấm ba tình huống. Đơn vị trong bảng là nghìn đồng trong 12 tháng, tính trên cả 1.000 hồ sơ. Mỗi ô là trung bình theo hạt.

| Phương án | Cơ sở | Bất lợi | Đảo chiều |
|---|---:|---:|---:|
| Danh nghĩa | 28.548,99 | −17.593,34 | 81.931,68 |
| Giảm hối tiếc | 27.504,28 | −14.743,55 | 76.318,97 |
| Bảo vệ mức sàn | 21.760,89 | −7.906,59 | 51.556,45 |
| Cận biết trước khi buộc mở | 30.232,79 | −7.837,48 | 93.463,75 |

Theo [quy ước chung](../../pilots/CONTRACT.md), lấy trung bình ba chênh lệch trong từng hạt rồi mới tổng hợp. Hiệu ứng trên nhóm phát triển là −1.269,21 nghìn đồng, ứng viên thắng 6/30 hạt. Chỉ tiêu cơ sở riêng của P02 vẫn được giữ nguyên. Chưa sử dụng dữ liệu xác nhận.

## Kiểm nghiệm và chi phí

[Đường tính riêng](oracle.py) dựng lại danh mục và sáu trạng thái kế hoạch, chuẩn hóa trọng số gói theo tổng trọng số của ba lựa chọn ngoài. Tính lãi mỗi tháng tương đối với việc tiếp tục dịch vụ cũ. Trừ chi phí quyền lợi theo mức sử dụng đã chặn riêng từng tháng, rồi trừ 10,2 nghìn mỗi hồ sơ mỗi bậc mở trong cả năm. Phí bằng 0 nếu số dư bằng ngưỡng. Chỉ tính phí cao khi phí phải trả lớn hơn 0,5% thu nhập tháng.

Đã duyệt đủ 1.872 biểu phí trong sáu trạng thái cho từng hạt, đối soát cận chung, hối tiếc và quy tắc hòa sau làm tròn đến sáu chữ số thập phân. Phương án `guard` chọn trong 208 biểu hợp lệ, đo hối tiếc theo cận toàn lưới. Đã chấm lại cả lưới ở mỗi tình huống để kiểm cận biết trước. Cả 90 mã băm bản ghi khớp [bảng gốc](../../pilots/pricing/by_seed.csv). Sai lệch tuyệt đối lớn nhất trên các trường số của quyết định, chứng nhận và kết quả của 450 lượt chấm là 7,28 × 10⁻¹¹, dưới ngưỡng 10⁻⁷.

Dùng chung bộ sinh hồ sơ công khai. Mã kiểm tự tái tạo các dòng ngẫu nhiên ẩn theo quy ước bộ sinh. Đã thử khóa truy cập dữ liệu ẩn cho đến khi chọn xong biểu phí, thay nhu cầu tương lai, đảo thứ tự hồ sơ và đối chiếu tính bất biến của quyết định, chứng nhận và mã đầu vào giữa các tình huống. Cả hai bộ kiểm đều phát hiện việc tráo đồng thời biểu phí, điểm và chứng nhận giữa các chính sách được thử.

## Thử riêng quyền hoãn miễn phí

Giao thức gốc buộc mở hai bậc, cho phép bỏ bậc ba. Khách có thể giữ gói cũ, dùng lẻ hoặc ngừng dùng. Quyền hoãn của bên mở gói là giả định bổ sung sau khi đọc báo cáo phát triển. Để kiểm tác động của giả định, thêm phương án có lãi tăng thêm bằng 0 trong cả sáu trạng thái rồi tính lại cận **trước** khi chấm. Không điều chỉnh kết quả gốc.

- Phương án bảo vệ mức sàn hoãn cả 30 lần. Mỗi hạt có ít nhất một trạng thái kế hoạch mà cận tốt nhất trên toàn bộ các biểu bắt buộc mở vẫn âm. Hoãn miễn phí cho sàn bằng 0.
- Phương án giảm hối tiếc không lần nào chọn hoãn nhưng đổi biểu phí ở 29/30 hạt. Các điểm trung bình khi thêm quyền hoãn là 24.025,54 ở cơ sở, −10.967,30 khi bất lợi và 60.293,55 khi đảo chiều. Thiệt hại ở kịch bản bất lợi giảm, đổi lại hai kịch bản khác đều giảm lãi. Cả 30 điểm bất lợi vẫn âm.

Ví dụ hai trạng thái cho A = (10, −6), B = (7, −4). Khi buộc mở, cận là (10, −4), hối tiếc lớn nhất của A và B lần lượt là 2 và 3 nên chọn A. Khi có thêm lựa chọn hoãn D = (0, 0), cận thành (10, 0). Ba mức hối tiếc tương ứng là 6, 4 và 10 nên chọn B. Quyền hoãn có thể thay đổi cận so sánh ngay cả khi không được sử dụng.

## Tái lập

```powershell
.venv/Scripts/python.exe -B -m pytest quality/menu -q -p no:cacheprovider
.venv/Scripts/python.exe -B -m quality.menu.review
```

[23 phép thử](test_menu.py) và [lệnh đối soát](review.py) đều đã chạy với mã thoát 0. [Bằng chứng đã lưu](reviewed.json) gồm dấu nguồn, kết quả gốc tính lại, các trường `_optional` cho phép hoãn và số lần thay đổi lựa chọn. Kiểm dấu bản ghi là so khớp chính xác, nên khác biệt số học giữa các bản thư viện có thể làm dừng lệnh dù chênh lệch nhỏ.

Đây là phản biện nội bộ có đường tính độc lập. Tính tối ưu chỉ áp dụng trong lưới và các trạng thái nêu trên. Lựa chọn hoãn chưa tính tổn thất do trì hoãn, thay đổi nhu cầu hoặc khả năng mở lại sau đó. Cần giao thức và dữ liệu mới trước khi kiểm định lợi ích của lựa chọn này.
