# Bài tập đổi một đề xuất lấy hai · Hạt 13601

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Đề xuất xem xét v3** với 10.075.000 đồng dự báo trong 30 ngày. Cận chung 10.075.000 đồng từ v3, Kiểm giá rồi tìm từ v0. Điểm đã khớp cận trên.

So với v0, tăng 4.874.999 đồng, tác động đến 3 khách. Các lịch dẫn đầu gồm v3, Kiểm giá rồi tìm từ v0. Khi hòa, ưu tiên v0 rồi v3 rồi phương án kiểm giá.

## Điều kiện trước khi liên hệ

- 1.000 khách giả lập, 1.000 đề xuất, 8 nhân viên. Không có nhân viên vắng. Số mã bị chặn là 0.
- Quỹ từ 101.000.000 còn 101.000.000 đồng (100% quỹ gốc). Hạn mức gọi / tin nhắn / ứng dụng là 1 / 999 / 0 (100% từng kênh gốc, làm tròn xuống).
- Lịch trước biến động có 0 khách. Phí hủy 600, đổi đề xuất 200, đổi người 50 đồng. Mỗi khách chịu nhiều nhất một phí. Mã bị chặn phải loại khỏi lịch và không chịu phí.

## Đối chiếu trên cùng đề

Đơn vị tiền là đồng dự báo trong 30 ngày. Khoản giữ chỗ chỉ giới hạn quỹ, không trừ lại vào điểm.

| Cách lập lịch | Điểm | Cận giá | Cận riêng | Phí đổi lịch | Giữ chỗ | Khách | Khác v0 |
|---|---:|---:|---:|---:|---:|---:|---:|
| v0 | 5.200.001 | 10.100.001 | 10.100.001 | 0 | 52.000.000 | 2 | 0 |
| v3 | 10.075.000 | 10.100.001 | 10.075.000 | 0 | 101.000.000 | 3 | 3 |
| Kiểm giá rồi tìm từ v0 | 10.075.000 | 10.100.001 | 10.075.000 | 0 | 101.000.000 | 3 | 3 |

Cận giá theo hợp đồng có thể lỏng. Cận riêng tính thêm chứng cứ của từng cách. Cận chung lấy mức nhỏ nhất đã kiểm trên cùng đề.

| Cách lập lịch | Gọi / tin nhắn / ứng dụng | Phút gọi | Giữ | Thêm | Bỏ | Đổi đề xuất | Đổi người | Loại do bị chặn |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v0 | 1 / 1 / 0 | 12 | 0 | 2 | 0 | 0 | 0 | 0 |
| v3 | 1 / 2 / 0 | 12 | 0 | 3 | 0 | 0 | 0 | 0 |
| Kiểm giá rồi tìm từ v0 | 1 / 2 / 0 | 12 | 0 | 3 | 0 | 0 | 0 | 0 |

## Thay đổi so với v0

| Mã khách giả lập | v0 | Đề xuất xem xét |
|---|---|---|
| 0 | P02 · tin nhắn · đề xuất 0 | Không liên hệ |
| 1 | Không liên hệ | P02 · tin nhắn · đề xuất 1 |
| 998 | Không liên hệ | P02 · tin nhắn · đề xuất 998 |

**Bài tập có đáp án.** Đây là phản ví dụ dựng riêng, không dùng bộ sinh tích hợp. Hai tin nhắn có mức giữ chỗ thấp nhất dùng vừa hết quỹ gốc. Hạ quỹ xuống 99% để xem vì sao phương án tốt nhất thay đổi.

## Cách đọc và giới hạn

- Đã chạy bước tìm dự phòng từ v0. Mốc mềm 5 giây áp dụng cho bước tìm dự phòng.
- Bảng sự kiện so với lịch trước biến động. Cột khác v0 so với phương án v0 cùng đề.
- v3 có thể dùng lại v0. Kiểm giá bắt đầu từ v0. Không coi ba phương án là ba mẫu độc lập.
- Không dùng dữ liệu phản hồi sau liên hệ. Điểm dự báo không phải lợi nhuận thực. Không tự động đổi lịch hoặc gửi liên hệ.

Mã kết thúc 0. Dấu đề sau biến động `8e853fda6d6500a65be4a0eb5256812df5783068d4656a4302f0f5a4c23f3a78`.
