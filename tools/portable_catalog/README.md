# Retail Decision Lab v2.4.1 · Danh mục ngoại tuyến

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Dùng bản mang theo

Giải nén **toàn bộ** `Lab-offline-v2.4.1.zip`. Mở `index.html` bằng trình duyệt hiện đại có bật JavaScript. Người xem không cần cài Python, Node.js hay thư viện. Giữ nguyên cấu trúc thư mục. Nếu hệ điều hành mở nhầm tệp JSON bằng trình soạn thảo, có thể đọc trực tiếp hoặc dùng trang HTML để tra cứu.

1. Tìm `hang doi` trong **Đề tài**, mở P09 rồi đổi đối chứng từ “Tối ưu ca, gần hạn trước” sang “Đến trước”. Chênh lệch đổi từ −15,4 sang +164,2 hồ sơ mỗi ngày. Nhãn lịch sử vẫn là **Kém hơn**, do phương án đề xuất thua đối chứng mạnh nhất cả năm lượt.
2. Trong **Dữ liệu**, mở bảng CSV rồi tìm `P09`, hạt `3127`. Lấy điểm của `solve` trừ điểm của `roster_edf`. So với hàng được chọn trên biểu đồ. Hiệu được tính trước khi làm tròn.
3. **Bản gốc** chuyển sang `classic.html`. **Danh mục mới** quay về trang đầu. Các bài tập cũng có thể mở trực tiếp. Xuất thông tin muốn giữ trước khi tải lại hoặc đóng trang.

| Tệp trong ZIP | Nội dung |
| --- | --- |
| `index.html` | 16 đề tài, 37 lựa chọn đối chứng tính theo đề tài, 235 cặp so sánh theo hạt |
| `portfolio.csv` | 335 hàng điểm, UTF-8 có BOM, phân cách bằng dấu phẩy, dấu thập phân là dấu chấm |
| `portfolio.json`, `portfolio/P01.json` đến `portfolio/P16.json` | Bảng tổng và hồ sơ từng đề tài, gồm đơn vị, cảnh báo, phương pháp, điểm và mã băm gốc |
| `classic.html`, `catalog.json`, `evidence/` | Giao diện cũ, 44 kết quả cỡ nhỏ và bài tập ba khách |
| `studio/index.html`, `studio/sandbox/index.html` | Sáu nghiên cứu và bài tập tự thay ngân sách |
| `adaptive/index.html`, `adaptive/protocols.html` | Độ bền trên 1.500 tình huống, giao thức chung và năm giao thức riêng |
| `desk/index.html`, `impact/index.html` | 12 tình huống đổi lịch, ba danh mục giữ chân với năm chính sách |
| `HUONG-DAN.txt`, `SHA256SUMS.txt` | Hướng dẫn sử dụng và danh sách mã kiểm tra 75 tệp còn lại |

**Phạm vi.** 100 cặp đề tài và hạt chỉ dùng 10 giá trị hạt phân biệt. Đối chứng mạnh nhất được chọn sau quan sát. Xếp loại gốc nằm ở cấp đề tài. Số vi phạm lúc chốt không bao gồm 6/10 lần vượt dự toán vốn P04 sau biến động. Mẫu 44 lượt nhỏ, Studio, Độ bền và các danh mục giữ chân là những đợt riêng. Không cộng gộp các đơn vị hay diễn giải thành lợi ích tại ngân hàng thật.

Tệp mang theo chứa bảng điểm và các bài tập chạy tại chỗ. ZIP không có tệp quyết định thô của 100 cặp, mã nguồn Python đầy đủ, Word hoặc slide. Tên tệp và lệnh trong JSON giúp tra ngược khi có kho mã và gói bằng chứng. Xem [quy trình kiểm chứng bản ghi](../../publication/evidence/README.md) khi làm việc trong kho. Bài tự luyện có kết quả ẩn trong gói để thuận tiện cho việc học.

## Dựng và kiểm từ kho mã

Chạy tại thư mục gốc đã có [danh mục](../../publication/portal/) và [bảng kết quả](../../publication/evidence/index.json) cùng phiên bản. Trình dựng chỉ cần thư viện chuẩn Python 3.10 trở lên. Bộ thử bổ sung cần pytest và Node.js có ICU tiếng Việt.

```sh
python -B -m publication.portal
python -B -m tools.portable_catalog --out .cache/Lab-offline-v2.4.1.zip
python -B -m tools.portable_catalog --out .cache/Lab-offline-v2.4.1.zip --check
python -B -m pytest -q tools/portable_catalog
node --test tools/portable_catalog/test_zip.cjs
```

Nếu đã có ZIP cùng tên, cả hai lệnh dựng và kiểm chỉ đối chiếu, giữ nguyên tệp cũ. Khi cần bản khác, chọn tên mới. Đích phải là tệp ZIP nằm ngoài `docs/`, dùng đường dẫn trực tiếp. Khi cài nhiều Python, đặt biến `PYTHON` thành đường dẫn trình thông dịch dùng cho bộ thử Node.

Mặc định Node đóng gói trong bộ nhớ, đọc các thành viên bằng thư viện chuẩn Python và chạy JavaScript lấy từ đó. Để kiểm ngay ZIP đã tạo trên Windows, mở PowerShell tại gốc kho.

```powershell
$env:PYTHON = (Resolve-Path .venv/Scripts/python.exe).Path
$env:RDL_CATALOG_ZIP = (Resolve-Path .cache/Lab-offline-v2.4.1.zip).Path
node --test tools/portable_catalog/test_zip.cjs
```

Trên Linux hoặc macOS, dùng `PYTHON=python3 RDL_CATALOG_ZIP=.cache/Lab-offline-v2.4.1.zip node --test tools/portable_catalog/test_zip.cjs`. Cần chạy lệnh `--check` trước phép thử Node. Chỉ dùng gói tự dựng hoặc gói đã xác định nguồn, vì phép thử thực thi mã JavaScript trong gói.

## Bảo trì

- [sources.py](sources.py) kiểm SHA-256 trên UTF-8 đã chuẩn hóa CRLF thành LF rồi so điểm với cả bảng nhúng và sổ nguồn. Phiên bản v2.3 được dựng riêng từ [portable_impact.py](../portable_impact.py) và kiểm theo mã của `SHA256SUMS.txt`. Không sửa hay giải nén ZIP cũ để lấy đầu vào.
- [directory.py](directory.py) gắn phần danh mục vào bộ đọc số liệu nội tuyến cũ. [chapters.py](chapters.py) thay liên kết Độ bền bằng giao thức nội bộ, đổi nút chép liên kết thành chép cấu hình JSON và lấy định danh SVG từ phần tử có sẵn. Địa chỉ bên ngoài bị loại cả trong chữ hiển thị. CSP chặn kết nối và chỉ cho chạy khối mã đã băm. [build.py](build.py) kiểm lại định tuyến tĩnh và nội dung trước khi đóng gói theo thứ tự cố định.
- Khi cập nhật, đọc phần thay đổi và kiểm lại nguồn, phiên bản, đường dẫn, giả định nghiệp vụ và mã JavaScript sinh ra. Sau đó cập nhật riêng từng dấu tương ứng trong `sources.LOCK`, điều chỉnh phép chuyển đổi nếu cần, dựng sang tệp mới và chạy lại toàn bộ lệnh kiểm. Không tự động ghi đè danh sách dấu khi kiểm thất bại.
- Bảng dấu trong ZIP giúp phát hiện sai khác khi đối chiếu với nguồn tin cậy. Nếu hai máy nén dùng thư viện khác nhau, byte ZIP có thể khác dù nội dung giải nén trùng. `--check` giữ yêu cầu nghiêm ngặt cả siêu dữ liệu và byte nén của lần dựng lại.

## Kết quả đã kiểm

Trên Windows, mã dựng Python 3.10.7 và 3.13.17 cho cùng 76 tệp và cùng byte ZIP. Bản thử 1.806.491 byte có SHA-256 `760c50498f52a23650a6f5abda4f20b12ed8360e0a3ee290edaa59b51733401a`. Mã SHA-256 của `SHA256SUMS.txt` là `10efa14f7b97205735657f0b1d67f80d7d28eadce70d7543837ddd7d2a80a832`.

15 ca pytest kiểm nguồn, thứ tự ghép, dấu băm, thay đổi dữ liệu, bảng CSV và tệp ZIP. 7 ca Node.js 24.11.1 kiểm vị trí liên kết, 235 đường dẫn chi tiết, 44 kết quả cỡ nhỏ trên cả hai lối vào, 8.700 dòng điểm Độ bền, 12 hồ sơ điều phối, ba bộ giữ chân và bài tập xếp lịch. Trình giả lập DOM được dùng chung từ [bộ kiểm danh mục](../../publication/portal/test_directory.cjs). Kiểm này không bao trùm hiển thị thực tế, thao tác tải xuống, quyền bộ nhớ tạm hay tương thích trình duyệt trên các hệ điều hành khác.
