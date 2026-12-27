# Kiểm tra danh mục công khai

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Từ gốc kho, dùng Node.js có ICU tiếng Việt và Python trong môi trường dự án. Các lệnh chỉ đọc tệp trong kho.

```sh
python -B -m publication.portal
python -B -X utf8 -m publication.portal.commands --check-inputs
node --check publication/portal/test_directory.cjs
node --test publication/portal/test_directory.cjs
```

Đã kiểm trên Windows với Node.js 24.11.1 và Python 3.10.7. Bộ Node đạt 18/18 ca. Lệnh Python đầu đối chiếu bảng nhúng với [sổ kết quả](../evidence/index.json) và [danh mục](../../docs/catalog.json). Lệnh Node chạy [mã giao diện](../../docs/app.js) trong `node:vm` trên nội dung thật của [trang đầu](../../docs/index.html). Mọi phản hồi mạng đều do bộ kiểm cung cấp trong bộ nhớ.

## Tái tạo các mẫu cỡ nhỏ

Lệnh trên màn hình từng biến `pd_shock=1.0` thành `pd_shock=1` rồi thêm cả các tham số mặc định. Giá trị số bằng nhau nhưng cách ghi làm đổi dấu cấu hình ở 33/44 mẫu và dấu dữ liệu ở 9/44 mẫu. Ở [P04 mặc định](../../docs/evidence/P043.json), cả ba quyết định và điểm của mẫu thử lại vẫn khớp.

- [Bộ tạo](commands.py) đọc trực tiếp 44 tệp JSON đã lưu. Kiểm tiền tố lệnh, từng khóa, thứ tự, giá trị và cách viết số của mỗi lượt. Bảng nhúng chỉ chứa tên tham số và dạng ghi số đã kiểm. Trang tự tạo câu lệnh từ thành phần cố định. Với lượt chạy trực tiếp, trang đối chiếu hạt và giá trị của từng trường trước khi hiển thị lệnh.
- [Kiểm giao diện](test_directory.cjs) so từng chuỗi sao chép và từng đối số với `manifest.command` mà không cắt khoảng trắng. Khi đối chiếu lần lượt 44 đầu vào dựng lại trên Windows, **44/44 dấu cấu hình và 44/44 dấu dữ liệu** khớp. Lệnh `--check-inputs` chỉ tạo dữ liệu, không giải lại hoặc thay thế hồ sơ. Cần dùng đúng [môi trường phụ thuộc](../../requirements.lock). Một nền tảng số khác có thể tạo sai khác ở byte cuối và bộ kiểm sẽ dừng.
- Để chỉ kiểm bảng tham số bằng thư viện chuẩn, dùng `python -B -S -X utf8 -m publication.portal.commands`. Nếu nhóm chủ động cập nhật mẫu, rà hồ sơ trước rồi mới dùng `--write` trên bản làm việc để cập nhật riêng khối `SNAPSHOT OPTIONS`. Các bản dựng ngoại tuyến cũ dùng [phép chuyển có kiểm dấu](../../tools/offline/lab_variants.py) để giữ đúng mã của lần phát hành đó. Không bỏ qua lỗi dấu khi có thay đổi.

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
- Mô hình DOM chỉ kiểm mã sự kiện và trạng thái, với thay đổi URL tuần tự. Bố cục, thứ tự Tab vật lý, trình đọc màn hình, thời gian cuộn, lịch sử trình duyệt và máy chủ thật cần kiểm riêng. Tại máy cá nhân, dùng `python studio.py serve --start home --port 0` để mở giao diện đầy đủ. [Máy chủ điều phối](../../desk/web.py) chạy riêng bằng `python -m desk` chỉ phục vụ ba ứng dụng. Danh mục đọc các trang khả dụng từ `api/studio/status` và trỏ các trang còn thiếu sang bản công khai. Dùng `python -m pytest -q publication/portal` để kiểm qua máy chủ HTTP trên máy.
- Kiểm liên kết dựa trên đường dẫn và sự tồn tại của tệp trong kho. Không tải gói phát hành, không chứng nhận URL đã hoạt động bên ngoài, không giải lại mô hình. Để kiểm nguồn và chấm lại bản ghi thô, xem [quy trình kiểm bằng chứng](../evidence/README.md).
