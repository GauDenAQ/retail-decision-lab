# Nhiều biến động · Hạt 13603

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Đề xuất xem xét v0** với 1.400.954 đồng dự báo trong 30 ngày. Cận chung 1.401.095 đồng từ v0, v3, Kiểm giá rồi tìm từ v0. Còn cách cận 141 đồng. Có thể tồn tại lịch tốt hơn.

So với v0, tăng 0 đồng, tác động đến 0 khách. Các lịch dẫn đầu gồm v0, v3, Kiểm giá rồi tìm từ v0. Khi hòa, ưu tiên v0 rồi v3 rồi phương án kiểm giá.

## Điều kiện trước khi liên hệ

- 1.000 khách giả lập, 2.243 đề xuất, 8 nhân viên. Nhân viên vắng có mã 5. Số mã bị chặn là 60.
- Quỹ từ 1.650.000 còn 1.320.000 đồng (80% quỹ gốc). Hạn mức gọi / tin nhắn / ứng dụng là 100 / 150 / 170 (100% từng kênh gốc, làm tròn xuống).
- Lịch trước biến động có 333 khách. Phí hủy 600, đổi đề xuất 200, đổi người 50 đồng. Mỗi khách chịu nhiều nhất một phí. Mã bị chặn phải loại khỏi lịch và không chịu phí.

## Đối chiếu trên cùng đề

Đơn vị tiền là đồng dự báo trong 30 ngày. Khoản giữ chỗ chỉ giới hạn quỹ, không trừ lại vào điểm.

| Cách lập lịch | Điểm | Cận giá | Cận riêng | Phí đổi lịch | Giữ chỗ | Khách | Khác v0 |
|---|---:|---:|---:|---:|---:|---:|---:|
| v0 | 1.400.954 | 1.401.095 | 1.401.095 | 2.600 | 1.320.000 | 329 | 0 |
| v3 | 1.400.954 | 1.401.095 | 1.401.095 | 2.600 | 1.320.000 | 329 | 0 |
| Kiểm giá rồi tìm từ v0 | 1.400.954 | 1.401.095 | 1.401.095 | 2.600 | 1.320.000 | 329 | 0 |

Cận giá theo hợp đồng có thể lỏng. Cận riêng tính thêm chứng cứ của từng cách. Cận chung lấy mức nhỏ nhất đã kiểm trên cùng đề.

| Cách lập lịch | Gọi / tin nhắn / ứng dụng | Phút gọi | Giữ | Thêm | Bỏ | Đổi đề xuất | Đổi người | Loại do bị chặn |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v0 | 9 / 150 / 170 | 172 | 298 | 21 | 1 | 10 | 0 | 24 |
| v3 | 9 / 150 / 170 | 172 | 298 | 21 | 1 | 10 | 0 | 24 |
| Kiểm giá rồi tìm từ v0 | 9 / 150 / 170 | 172 | 298 | 21 | 1 | 10 | 0 | 24 |

## Cách đọc và giới hạn

- Đã kiểm giá. Người chạy đặt mốc 0 nên không tìm đề xuất khác. Mốc mềm 0 giây áp dụng cho bước tìm dự phòng.
- Bảng sự kiện so với lịch trước biến động. Cột khác v0 so với phương án v0 cùng đề.
- v3 có thể dùng lại v0. Kiểm giá bắt đầu từ v0. Không coi ba phương án là ba mẫu độc lập.
- Không dùng dữ liệu phản hồi sau liên hệ. Điểm dự báo không phải lợi nhuận thực. Không tự động đổi lịch hoặc gửi liên hệ.

Mã kết thúc 3. Dấu đề sau biến động `46b525b89a2f8c6580f7a8f812fed71b0f4659a4ac45824f237fb72bbd62591b`.
