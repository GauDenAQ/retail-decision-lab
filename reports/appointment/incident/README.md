# P07 · Biên bản dừng đợt thứ nhất

[Đăng ký và nhật ký công khai](https://github.com/GauDenAQ/retail-decision-lab/issues/31) · [Mã đã khóa](https://github.com/GauDenAQ/retail-decision-lab/tree/a40b38e533cb6a5f5eda3b269286df914316fab8/research/appointment_trial)

**Đã dừng lô ở pha lập lịch. Không có kết quả kiểm định.**

Lệnh `--plan-only` chạy lúc 19:15:10–19:15:56 (UTC+7), sau mốc H, kết thúc với mã 1 và thông báo `Lỗi bộ giải, dừng lô`. Kiểm tra nhật ký ở chế độ chỉ đọc cho thấy 330 bản ghi đã chốt riêng lẻ (vị trí 0–329), một lỗi ValueError ở vị trí 330 và **0** bản ghi chấm điểm. Chưa có dấu B. Kiểm tra SQLite trả về `ok`. SHA-256 của nhật ký giữ nguyên tại thời điểm dừng là `64a819933e269ec8ac6f0d5423faf729b7f779a7c40914d9550d44b9c5c4344c`.

Bản này gộp ba tín hiệu lỗi bộ giải vào cùng một thông báo nên chưa thể quy nguyên nhân cho một bộ giải cụ thể. Giữ nguyên toàn lô, không sửa kết quả, không nối, không bù hạt và không dùng 330 ca làm mẫu rút gọn. Phân tích lỗi sẽ dùng dữ liệu phát triển khác. Mọi đợt đánh giá tiếp theo phải có đăng ký mới.

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Tái hiện riêng trên dữ liệu phát triển

Trong 1.024 ca thử từ 220000 đến 221023, chỉ ca 220950 trả cùng loại lỗi tổng hợp. Vùng 1 của ca này trả mã 4 ở 160 nút. [SciPy 1.15.3](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.optimize.milp.html) quy mã 4 về nhóm khác và cần đọc thông báo cụ thể. Bản 2 kiểm riêng chuỗi thông báo và nghiệm khả thi, kể cả nghiệm không được chọn. [Phiếu đo](../../../research/appointment_trial/diagnostic.json) ghi nguồn lịch vùng 1 đổi từ `p07` sang `mip` trên ca này. Đây là giả thuyết cho sự cố, chưa chứng minh quan hệ nhân quả.

[Danh sách loại trừ](PLAN.json) có 1.024 hạt giả lập, bao gồm cả các ca chưa lập lịch. H của tệp nguyên bản là `a6db2d7df2b83af560deab0921b21e8c2178ab330326171d2da3f2cc15555a4e`. Giữ nhật ký SQLite ở máy thử nghiệm. Không có bảng điểm nào của đợt này.
