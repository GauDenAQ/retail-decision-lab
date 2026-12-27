# RDL-78 · Giao thức hậu kiểm và thử độ nhạy

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đây là nghiên cứu tiếp sau khi biết kết quả và lỗi của RDL-57, RDL-71. Chốt thiết kế dưới đây trước khi chạy phép thử dịch chuyển của RDL-78. Tất cả cơ chế và con số nghiệp vụ là giả định D. Dùng lại dãy phát triển 5201–5230, không thêm hạt hay dùng tập xác nhận. Mọi lưới, mức chi, cách chuẩn hóa, trễ bằng 0 và thời hạn 90 ngày theo RDL-57. Dùng cùng lịch giảm phương sai ở cỡ cuối cho mọi quy tắc. Một lịch có ba nhóm. Mỗi nhóm tối đa bốn lần xem.

## Hậu kiểm

1. Kiểm quyết định một phương án hoặc đủ thư mục đầu ra của P12. Giữ quy trình đọc gốc, thêm kiểm từng lịch bằng cận vét cạn độc lập theo cấu hình thực của hồ sơ. Với thư mục chuẩn, đối chiếu thêm tên phương pháp, bảng đầu vào, cấu hình, điểm sau thử và bằng chứng. Ca hỏng chính thay nhãn chia đều thành tối ưu kể cả sửa đồng bộ cận, khoảng cách và dấu vân tay.
2. Đọc nguồn cố định của RDL-57, kiểm toàn bảng bằng bộ đối chiếu RDL-71. Lập bản đính chính riêng. Với một thống kê hằng trong từng hạt, dùng phương sai có điều kiện bằng 0, không in khoảng chuẩn. Áp điều kiện trên số nguyên cho cả hiệu ghép. Dự kiến 27 ô đổi SE và khoảng, giữ mọi trường còn lại. Nếu phát hiện khác phải báo lỗi. Không sửa tệp gốc.

## Thử dịch chuyển đã định trước cho nhánh này

Giả thuyết cần bảo vệ là không có lợi ích trong từng nhóm. Thống kê một khối 20 cặp là $X_i=\delta\sqrt{10}/\sigma+s_i U_i+b_i$. Trong thí nghiệm $U_1$ chuẩn tắc, $U_i=\rho U_{i-1}+\sqrt{1-\rho^2}\varepsilon_i$ với nhiễu chuẩn độc lập. Các nhóm độc lập. Cùng 10.000 đường mỗi lịch, cùng thứ tự nhóm và khối, cùng luồng nhiễu theo giao thức cũ. Mỗi lịch chỉ đóng góp một khối thống kê, ghép cùng đường giữa phương pháp.

Phạm vi thiết kế bao gồm nhiễu đồng thời chuẩn tâm 0, $0,65\le s_i\le1,5$, tương quan giữa hai khối cách $h$ nằm từ 0 đến $0,35^h$. Trong phạm vi này $b_i=0$. Lịch xem và quy tắc được ấn định trước. Không truyền mã thế giới, hạt, hiệu ứng thật, nhiễu hoặc ước lượng sau thử vào bộ đặt ngưỡng.

| Môi trường | $s_i$ theo thứ tự 12 khối | $\rho$ | $b_i$ | Trong phạm vi |
|---|---|---:|---|---|
| clean | 1 | 0 | 0 | Có |
| ramp | tuyến tính từ 0,65 đến 1,5 | 0,35 | 0 | Có |
| fall | đảo chuỗi ramp | 0,35 | 0 | Có |
| jump | 0,65 trong ba khối đầu rồi 1,5 | 0,35 | 0 | Có |
| edge | 1,5 | 0,35 | 0 | Có |
| outside | 1,5 | 0,75 | 0 | Không |
| bias | 1,5 | 0,35 | từ khối 4 cộng 0,6 | Không |

Chạy mỗi môi trường với cả ba hiệu ứng bằng 0 và với cả ba hiệu ứng dương (0,65, 1,70, 1,90) nghìn đồng. Sai lệch đo b chỉ làm lệch thống kê, không đổi giá trị kinh tế thật. Không cộng kết quả các môi trường để tối ưu lại ngưỡng.

## Cách so và chỉ tiêu

- `adjacent` và `guard` là hai quy tắc gốc. `guard` nhân ngưỡng trên với 1,5. Cả hai vẫn dùng giới hạn dưới −1,5.
- `union` nhân ngưỡng Bonferroni từng mốc với căn phương sai tối đa của thống kê chuẩn hóa kế hoạch khi các chặn trên cùng đạt. `fixed` dùng duy nhất mốc cuối với chặn phương sai đó và ngân sách một nhóm 1/60. `bands` giữ lưới và phần ngân sách theo bình phương tỷ lệ thông tin, chặn xác suất vượt lần đầu bằng cặp mốc liền nhau. Chia miền phương sai tổng ở mốc trước thành 64 đoạn đều để siết cận cho mốc sau. Tìm ngưỡng bằng cận tích phân trái bước 1/128 và đuôi như RDL-57, giữ đệm tương đối $10^{-8}$. Giới hạn dưới của mọi phương pháp giữ −1,5.
- Chỉ tiêu chính là xác suất có ít nhất một báo thắng sai của `bands` khi không có lợi ích ở `edge`. Kiểm cận theo mô hình cho cả miền công bố. So `bands` trừ `guard` và trừ `union`. Đo thêm công suất bình quân theo nhóm khi có lợi ích, lãi sau chi phí nghìn đồng, số cặp nhận, sai số chuẩn Monte Carlo có điều kiện trên lịch. Báo kết quả thua, hai ví dụ ngoài miền và giới hạn của bảo đảm. Không diễn giải xác suất đo được thành chứng minh.
- Dựng lại tích phân xác suất khi toàn không cho từng số khối cuối dùng trên dãy, so với mô phỏng. Kiểm riêng 12 lưới và phương sai, cận hai biến bằng tích phân đổi biến, ca nhỏ hỏng, sơ đồ thời gian. Lưu đầu vào theo lịch, mã nhiễu, quyết định ngưỡng, kết quả và lệnh phát lại. Sai khác số thực liên nền tảng được so trong dung sai công bố.

