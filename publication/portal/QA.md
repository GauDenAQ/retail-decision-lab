# Kiểm tra danh mục công khai

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Từ gốc kho, dùng Node.js có ICU tiếng Việt và Python trong môi trường dự án. Các lệnh chỉ đọc tệp trong kho.

```sh
python -B -m publication.portal
node --check publication/portal/test_directory.cjs
node --test publication/portal/test_directory.cjs
```

Đã chạy trên Windows với Node.js 24.11.1. Cả ba lệnh trả mã 0, Node đạt 15/15 ca, không bỏ qua ca nào. Lệnh Python đối chiếu bảng nhúng với [sổ kết quả](../evidence/index.json) và [danh mục](../../docs/catalog.json). Lệnh Node chạy [mã giao diện](../../docs/app.js) trong `node:vm` trên nội dung thật của [trang đầu](../../docs/index.html). Mọi phản hồi mạng đều do bộ kiểm cung cấp trong bộ nhớ.

## Số liệu và kết luận

- 16 đề tài dùng **100 cặp đề tài và hạt**. Bốn đề tài đầu có 10 lượt mỗi bài, 12 đề tài tiếp theo có 5 lượt mỗi bài. Tổng cộng chỉ có 10 giá trị hạt khác nhau, một số hạt xuất hiện ở nhiều bài. Không gộp chúng thành 100 quan sát độc lập để suy rộng.
- 335 quyết định gồm 100 đề xuất và 235 quyết định đối chứng. Bộ kiểm đi hết 37 lựa chọn đối chứng theo đề tài và 235 liên kết chi tiết. Với mỗi liên kết, kiểm hạt, đơn vị, điểm, phép trừ, thời gian, trạng thái, vi phạm lúc chốt, tham số chạy, thư mục gốc và ba mã SHA-256 đã ghi.
- Tính lại chênh lệch theo cặp, trung bình, độ lệch chuẩn mẫu, khoảng t 95%, cực trị và dải bỏ từng lượt. Hai giá trị tới hạn tương ứng bậc tự do 4 và 9. Chênh lệch tuyệt đối đến `1e-8` được tính là hòa. Phân loại lại cho kết quả 6 tốt hơn, 6 hỗn hợp, 2 hòa và 2 kém hơn. Chỉ 6 bài vượt **mọi đối chứng trên từng hạt**, trong khi 11 bài có trung bình cao hơn đối chứng mạnh nhất.
- So khớp 44 kết quả cỡ nhỏ riêng biệt với các tệp [bằng chứng minh họa](../../docs/evidence/). Những lượt này dùng hạt 42, không tính vào 100 cặp nêu trên.

## Hai ví dụ kiểm tra bằng tay

Mở `#evidence/P09` hoặc `#evidence/P13`, sau đó đổi đối chứng sang phương án gốc. Chênh lệch là điểm đề xuất trừ điểm đối chứng.

| Bài | So với đối chứng có trung bình cao nhất | So với phương án gốc | Đơn vị |
| --- | ---: | ---: | --- |
| P09 | −15,4 | +164,2 | hồ sơ / ngày |
| P13 | −1.822,8 | +4.383,4 | nghìn đồng / kỳ |

Ở cả hai bài, đổi đối chứng làm số lần thắng đổi từ 0/5 lên 5/5. Nhãn gốc vẫn là **Kém hơn** và trang cần báo rõ việc đổi đối chứng. Đối chứng mạnh nhất được chọn sau khi xem điểm. Khoảng t chỉ mô tả biến động mẫu. Với P04, cần đọc riêng [đối chiếu vốn sau biến động](../../research/p04_audit/README.md) vì số vi phạm khi chốt phương án không phản ánh tình huống về sau.

## Tình huống đã thử và giới hạn

- Tìm tên, mã, phương pháp hoặc chỉ tiêu bằng chữ không dấu, cả chữ đ, chữ hoa và dấu tổ hợp. Ghép truy vấn với từng bộ lọc, thử tập rỗng rồi quay về danh mục. Kiểm bốn biểu đồ ví dụ, cực trị, nhãn hạt, tên đối chứng, đường dẫn từng đề tài và 10 tệp Word hoặc PowerPoint trong kho.
- Chuyển đề tài, đối chứng và hạt. Kiểm chỉ báo `aria-current`, `aria-pressed`, thông báo lỗi, phần tử nhận tiêu điểm sau thay DOM. Đường dẫn như `#evidence/P13/999/baseline` phải báo lỗi và cho quay về danh mục. Lần đổi đối chứng đầu tiên từ URL rút gọn phải giữ tiêu điểm ở ô chọn đối chứng.
- Tạo dữ liệu lỗi trong bộ nhớ. Đảo hạt, sửa điểm, đổi đơn vị hoặc kích thước, xóa hay thêm bài, làm hỏng JSON nhúng và giả lập lỗi HTTP. Kiểm trang từ chối hiển thị kết quả ghép sai. Các lỗi về tiêu điểm, đơn vị và JSON nhúng từng được tái hiện trong lúc phát triển, đã kiểm lại sau sửa.
- Chuyển hai lần khi đang tải dữ liệu. Mở một bài mới trước khi yêu cầu giải bài cũ trả về. Kiểm lỗi và thử lại trên API mô phỏng. Đi qua các nhánh cũ `#lab`, `#P01` đến `#P12`, `#results`, `#practice`, `#flow`.
- Mô hình DOM chỉ kiểm mã sự kiện và trạng thái, với thay đổi URL tuần tự. Bố cục, thứ tự Tab vật lý, trình đọc màn hình, thời gian cuộn, lịch sử trình duyệt và máy chủ thật cần kiểm riêng. Tại máy cá nhân, dùng `python studio.py serve --port 0` để có đủ bốn ứng dụng. [Máy chủ điều phối](../../desk/web.py) chạy riêng bằng `python -m desk` chỉ phục vụ ba ứng dụng. Danh mục đọc các trang khả dụng từ `api/studio/status` và trỏ phần giữ chân sang bản công khai. Dùng `python -m pytest -q publication/portal` để kiểm qua máy chủ HTTP trên máy.
- Kiểm liên kết dựa trên đường dẫn và sự tồn tại của tệp trong kho. Không tải gói phát hành, không chứng nhận URL đã hoạt động bên ngoài, không giải lại mô hình. Để kiểm nguồn và chấm lại bản ghi thô, xem [quy trình kiểm bằng chứng](../evidence/README.md).
