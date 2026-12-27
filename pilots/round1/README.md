# P03 dừng ở hạt thứ 63

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Hủy kết quả xác nhận lần đầu của riêng P03.** Sau khi giải 62 cụm, chương trình dừng ở hạt 135912259, kịch bản cơ sở. Kiểm duyệt thấy ít nhất một danh mục khả thi có mục tiêu cao hơn nghiệm đối chứng mà bộ giải trả về. Không lấy 186 lượt đã qua kiểm hoặc bất kỳ phần nào của hạt 63 để tính trung bình.

[Mốc mã trước thử](https://github.com/GauDenAQ/retail-decision-lab/commit/6cfe1101f9762740a6792e96b0f97041de898dae) · [Cam kết](../plan.sha256) · [Kế hoạch ban đầu](pilot-plan.json) · [Điểm dừng](failure.json) · [Bản ghi bị loại dựng lại](invalid.json) · [Chẩn đoán](diagnostic.json) · [Issue #9](https://github.com/GauDenAQ/retail-decision-lab/issues/9)

## Khi đối chứng bị chấm thấp

Đơn vị là nghìn đồng trên toàn kỳ hạn. Mục tiêu dùng dự báo khi lập phương án. Điểm mô phỏng chỉ được tính sau khi đã chọn. Bộ giải cực tiểu hóa số đối của mục tiêu. Bảng đã đổi dấu về bài toán cực đại.

| Phép thử tại đúng một hạt | Mục tiêu đối chứng | Cận trên đã báo | Điểm đối chứng | Điểm ứng viên | Lợi thế ứng viên |
|---|---:|---:|---:|---:|---:|
| Mặc định, bị loại | 56.190,62 | 61.857,32 | 57.557,63 | 68.877,89 | 11.320,27 |
| Tắt rút gọn, chỉ để chẩn đoán | 61.857,32 | 61.857,32 | 64.979,99 | 68.877,89 | 3.897,91 |

Chế độ mặc định báo thành công và độ lệch bằng 0 dù cận trên cách mục tiêu hơn 5.666 nghìn. Để tái hiện, dùng môi trường gốc với Python 3.10.7, SciPy 1.15.3 và NumPy 2.2.6. Chạy `python -m pilots.round1.diagnose`. Mô-đun in chẩn đoán và không cập nhật bảng. Kết quả có thể khác với môi trường khác. Một trường hợp không đủ để kết luận về mọi phiên bản trình giải.

## Điều chỉnh trước khi mở mẫu thay thế

[Cam kết tiếp theo](../plan-2.sha256) thay toàn bộ 100 hạt P03 bằng tập ngẫu nhiên mới, rời mọi kế hoạch cũ. Giữ nguyên thứ tự và dữ liệu của bốn nhóm khác. Không đổi mục tiêu, trọng số, tiêu chí chấm, dung sai hay bộ kiểm đã bắt được lỗi. Tách mã sinh phương án P03 khỏi bản gốc, chốt phiên bản mới sau các phép thử phát triển và hồi quy. Khi phát hành, giải lại cả 1.500 quyết định và dừng nếu bất kỳ quyết định nào sai khác.
