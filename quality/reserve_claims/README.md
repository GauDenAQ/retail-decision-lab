# Đọc ngược hai báo cáo P04

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

```sh
python -B -S -X utf8 -m quality.reserve_claims --check
python -B -S -X utf8 -m unittest quality.reserve_claims.test_readback
```

Bộ đọc dùng thư viện chuẩn, không phụ thuộc chương trình dựng tài liệu. [Mã kiểm](verify.py) lấy dữ liệu trực tiếp từ hai tệp Office, kiểm 123 ô số chọn trước, 20 bảng về số lượng, bốn biểu đồ và các giá trị trong bốn bảng tính nhúng. Kiểm đủ 13 slide có ghi chú và nhãn phạm vi của tài liệu. Đối chiếu các ca 19, 757, bảng biến cố ghép cặp, chữ số sau làm tròn, các mốc 38 và 39 cùng thời gian ba phép kiểm đã ghi.

Ngoài kiểm số, còn so dấu của đúng hai bản đã duyệt. Một bản có sửa nội dung cần được duyệt lại. Sáu thử nghiệm thay đổi bảng, biểu đồ, dữ liệu nhúng và nhãn trên các tệp tạm phải bị từ chối tại bước đọc nội dung. Việc đọc này không chứng minh đúng mọi câu văn hoặc vị trí hiển thị. Xem [kết quả xác nhận và giới hạn của từng cách kiểm](../../reports/reserve/README.md).
