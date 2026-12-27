# RDL-114 · Kiểm hành vi màn hình giữ chân

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Đã tái hiện hai nhóm lỗi và kiểm lại bản sửa.** Tất cả 13 ca giao diện đạt trên Windows với Node 24.11.1. Khi chạy chung với bốn ca kiểm thuật toán, cả 17 ca đạt, mã thoát 0.

```powershell
node --test quality/impact/test_client.cjs
node --test quality/impact/test_solver.cjs quality/impact/test_client.cjs
```

## Hành vi được kiểm

[Bộ thử](test_client.cjs) chạy trọn [solver.js](../../docs/impact/solver.js) rồi [app.js](../../docs/impact/app.js) trong một ngữ cảnh V8 mới mỗi lần. Các mã phần tử, danh sách bộ lọc và kịch bản được lấy từ [HTML thực](../../docs/impact/index.html). Không cắt hàm hay thay thuật toán. DOM tối thiểu, phản hồi tải, ghi hình học trên canvas và tải tệp được mô phỏng trong bộ nhớ.

- Bản API có 32 lựa chọn. Khi thay hạt liên tục, lỗi hay thành công đến muộn của lô cũ không được ghi đè lô mới, kể cả lúc đang chốt. Kiểm nút bấm lặp, thời điểm khóa ngân sách và phương pháp, tải sai lô, sai mã, dữ liệu trước chốt có trường kết quả, lỗi tạm thời rồi thử lại.
- Bản tĩnh dùng tệp JSON tương đối. Bản nhúng dùng `ImpactExamples` ngay cả khi cờ cục bộ tồn tại. Cả hai có ba danh mục. Ở hạt 8801, chỉ đọc dữ liệu kết quả sau khi chốt. Kiểm đủ năm điểm trong bảng xếp hạng và ba kịch bản với [bảng chuẩn Python](../../impact/golden.json). Tính thêm giá trị một lần mô phỏng trực tiếp theo từng chỉ báo và phí.
- Kiểm đủ năm bộ lọc, phân trang, tiêu điểm, chọn hồ sơ từ bảng hoặc biểu đồ, thay kích thước, quỹ bằng 0, quỹ tối đa và đưa quỹ về gốc. Kiểm CSV thực dưới dạng Blob, dấu BOM, mã hóa, tên tệp, giải phóng địa chỉ tạm, toàn bộ dòng sau lọc và từng chỉ tiêu sau chốt. Bản kế hoạch chỉ có 17 cột, bản sau chốt có thêm bốn cột. Chọn lại phải loại bốn cột đó.

## Phản ví dụ

1. Chốt hạt 8801, đổi sang kịch bản giảm hiệu quả rồi đặt lại. Bản đầu giữ số và nhãn trong bốn phần tử đã ẩn. Chốt rồi chuyển sang hạt 8802 gặp lỗi tải còn giữ cả bảng xếp hạng và tóm tắt. Bản sửa dọn nội dung và trạng thái nút. Đây là dữ liệu tồn trong DOM ẩn. Chưa có bằng chứng người dùng nhìn thấy số cũ trên màn hình.
2. Thay xác suất của kịch bản bất lợi bằng xác suất cơ sở trên mọi dòng trong bản sao kết quả. Bản đầu vẫn chốt, dù chú thích nói log-odds giảm 0,8. Bản sửa kiểm xác suất hai nhánh theo p / (p + (1 − p) exp(0,8)), với p là xác suất cơ sở và sai số tuyệt đối tối đa 10⁻¹⁴. Bản sao sai bị từ chối.

Không mở trình duyệt hay kết nối máy chủ. Kiểm thử này không chứng nhận bố cục, khả năng truy cập thực tế, tiêu điểm theo bàn phím, tải tệp xuống đĩa, chính sách trình duyệt hoặc vận chuyển mạng. Ẩn kết quả trước khi chốt là quy ước dạy học. Người dùng bản tĩnh vẫn có thể đọc tệp mô phỏng.
