# Tra cứu 94 câu hỏi về ngân hàng

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

Mở [Banking_Atlas.html](Banking_Atlas.html) bằng trình duyệt. Mọi câu hỏi và phiếu tải xuống có sẵn trong một tệp. Biểu tượng ↗ mở tài liệu trên mạng ở bản dữ liệu cố định. Trang không tự gửi phiếu hay dữ liệu ra ngoài.

- Gõ `hoa don` hoặc chọn nhóm nghiệp vụ để lọc. Mã C17 minh họa trường hợp nên giữ giao dịch chờ kiểm. O14 phân biệt tiền mới với chuyển nội bộ. O32 đặt điều kiện dừng khi trợ lý có dẫn nguồn nhưng nội dung sai. C24 đã dừng ở ngưỡng định trước.
- Chọn **Tải phiếu phân công** để nhận một tệp Markdown gồm nhiệm vụ cho ba vai trò và tiêu chí của trưởng nhóm. Có thể mở thẳng một câu bằng cách thêm `#B09` sau tên tệp trên thanh địa chỉ.
- [Hồ sơ nghiệp vụ](../atlas/README.md) · [Đọc số liệu VietinBank](../atlas/VIETINBANK.md) · [Khi nào phải dừng dù tiết kiệm thời gian](../atlas/REVIEW.md)

## Kiểm tra nguồn và dựng lại

Chạy từ thư mục có cả `atlas` và `atlas-reader`, dùng Python 3.10 trở lên. Bộ tra cứu và các bài kiểm bên dưới chỉ dùng thư viện chuẩn.

```sh
python -B -I -S -X utf8 atlas/team.py --check
python -B -I -S -X utf8 atlas/check_team.py
python -B -I -S -X utf8 atlas-reader/build.py --check
```

Khi đã chỉnh giao diện và muốn viết lại tệp HTML, bỏ `--check` ở lệnh cuối. Nguồn là [mẫu HTML](reader.html.in), [mã tương tác](reader.js), [trình dựng](build.py) và [công cụ giao việc](../atlas/team.py). Bộ kiểm khóa bốn tài liệu đầu vào và CSV của thí nghiệm C24 sau khi chuẩn hóa xuống dòng. Nếu thay nội dung cần kiểm và duyệt lại toàn bộ tài liệu có liên quan trước khi cập nhật dấu trong mã.

Bản tra cứu bổ sung tình huống riêng cho O14, O17 và O32 cùng kiểm tra các bảng đã khóa. Trang liên kết về [bộ nguồn dùng làm căn cứ](https://github.com/GauDenAQ/retail-decision-lab/tree/85a9c9fe5805a4273250d902611afc8729b6f970/atlas) ở phiên bản trước phần bổ sung. Khi tái tạo phiếu, dùng mã trong cùng gói với trang.

## Kiểm tra giao diện

Từ môi trường Node có Chrome và playwright-core 1.56.1, chạy `node atlas-reader/browser.cjs atlas-reader/Banking_Atlas.html`. Chế độ kiểm mở Chrome thử nghiệm tách biệt, ngắt mạng, đi qua 94 câu ở bốn kích thước, 26 bộ lọc nhóm, tìm kiếm, liên kết theo mã và bốn lượt tải. Ảnh kiểm được lưu ở một thư mục tạm mới và đường dẫn được in khi chạy. Không cần Node để sử dụng trang.

[Phạm vi sử dụng](https://github.com/GauDenAQ/retail-decision-lab/blob/85a9c9fe5805a4273250d902611afc8729b6f970/NOTICE.md) · [Phòng thực hành 16 bài](https://gaudenaq.github.io/retail-decision-lab/)
