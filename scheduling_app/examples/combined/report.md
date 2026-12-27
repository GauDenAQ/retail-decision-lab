# Nhiều biến động · Hạt 13601

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Đề xuất xem xét v0** với 133.179 đồng dự báo trong 30 ngày. Cận chung 133.179 đồng từ v3, Kiểm giá rồi tìm từ v0. Điểm đã khớp cận trên.

So với v0, tăng 0 đồng, tác động đến 0 khách. Các lịch dẫn đầu gồm v0, v3, Kiểm giá rồi tìm từ v0. Khi hòa, ưu tiên v0 rồi v3 rồi phương án kiểm giá.

## Điều kiện trước khi liên hệ

- 80 khách giả lập, 178 đề xuất, 4 nhân viên. Nhân viên vắng có mã 3. Số mã bị chặn là 4.
- Quỹ từ 132.000 còn 105.600 đồng (80% quỹ gốc). Hạn mức gọi / tin nhắn / ứng dụng là 8 / 12 / 13 (100% từng kênh gốc, làm tròn xuống).
- Lịch trước biến động có 18 khách. Phí hủy 600, đổi đề xuất 200, đổi người 50 đồng. Mỗi khách chịu nhiều nhất một phí. Mã bị chặn phải loại khỏi lịch và không chịu phí.

## Đối chiếu trên cùng đề

Đơn vị tiền là đồng dự báo trong 30 ngày. Khoản giữ chỗ chỉ giới hạn quỹ, không trừ lại vào điểm.

| Cách lập lịch | Điểm | Cận giá | Cận riêng | Phí đổi lịch | Giữ chỗ | Khách | Khác v0 |
|---|---:|---:|---:|---:|---:|---:|---:|
| v0 | 133.179 | 133.987 | 133.987 | 400 | 105.546 | 19 | 0 |
| v3 | 133.179 | 133.987 | 133.179 | 400 | 105.546 | 19 | 0 |
| Kiểm giá rồi tìm từ v0 | 133.179 | 133.987 | 133.179 | 400 | 105.546 | 19 | 0 |

Cận giá theo hợp đồng có thể lỏng. Cận riêng tính thêm chứng cứ của từng cách. Cận chung lấy mức nhỏ nhất đã kiểm trên cùng đề.

| Cách lập lịch | Gọi / tin nhắn / ứng dụng | Phút gọi | Giữ | Thêm | Bỏ | Đổi đề xuất | Đổi người | Loại do bị chặn |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v0 | 0 / 6 / 13 | 0 | 13 | 4 | 0 | 2 | 0 | 3 |
| v3 | 0 / 6 / 13 | 0 | 13 | 4 | 0 | 2 | 0 | 3 |
| Kiểm giá rồi tìm từ v0 | 0 / 6 / 13 | 0 | 13 | 4 | 0 | 2 | 0 | 3 |

## Cách đọc và giới hạn

- Kiểm giá đã khép cận cho v0 trước khi cần tìm. Mốc mềm 5 giây áp dụng cho bước tìm dự phòng.
- Bảng sự kiện so với lịch trước biến động. Cột khác v0 so với phương án v0 cùng đề.
- v3 có thể dùng lại v0. Kiểm giá bắt đầu từ v0. Không coi ba phương án là ba mẫu độc lập.
- Không dùng dữ liệu phản hồi sau liên hệ. Điểm dự báo không phải lợi nhuận thực. Không tự động đổi lịch hoặc gửi liên hệ.

Mã kết thúc 0. Dấu đề sau biến động `5e24c21e371576d1f7c60b2045211677e91dd0ca61fe6436d5de843d82eaaa0a`.
