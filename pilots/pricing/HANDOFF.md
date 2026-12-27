# RDL-43 · Bàn giao P02

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Ngày 27/12/2026 giờ Hà Nội. Giao thức [PROTOCOL.md](PROTOCOL.md) lưu trước đo. SHA-256 tệp gốc `df35166e38ab125f15100f495a55d4b52ffc7e699ba68181903da6c1c225b556`, chuẩn LF `2d0054730a8914cdf1e965a68a197b251da5c2c8ea2c09c1eb797468286ac415`. Chỉ dùng 4601–4630 trong phát triển. Không chạm tập xác nhận. Chờ kiểm tra độc lập.

## Trạng thái bàn giao

Khóa mã nghiên cứu RDL-43.1 sau phát triển. Không sửa P02 cũ, sáu nghiên cứu Studio, mã điều phối hoặc bằng chứng xác nhận. Tệp [summary.json](summary.json) ghi mã băm từng nguồn Python và giao thức, chuẩn LF. Leader có thể khóa thêm đường dẫn mã liên quan khi đưa vào tập mới.

Ghi bổ sung sau khóa mã. Khi xác nhận theo [quy ước cấp chương trình](../CONTRACT.md), dùng trung bình ba chênh lệch trong mỗi hạt làm phép chính. Phép ở cơ sở bên dưới chỉ mô tả thiết kế phát triển tại P02. Lấy trung bình ba dòng delta mỗi hạt trong [bảng phát triển](by_seed.csv) cho −1.269,21 nghìn đồng, thắng 6/30 hạt. Không đổi mã, hạt, giao thức P02 hoặc tham số để thêm đối chiếu này.

- Từ gốc kho, `import lab` trước rồi `from pilots.pricing.api import run, audit`. Cỡ mẫu 1.000, ba tên tình huống chính xác là `base`, `shift`, `reversal`. Đơn vị nghìn đồng / 12 tháng. Bản ghi có khóa `seed`, `scenario`, `unit`, `n`, `input_hash`, `version`, `explanation`, `disclaimer`, `methods`, `decisions` và `certificate`. Giá trị cao hơn tốt hơn.
- Năm phương án `baseline`, `reference`, `candidate`, `guard`, `worst` có cùng thông tin, chung lưới P02. Hai phương án đầu lần lượt là biểu cố định và tối ưu danh nghĩa. So chính là `candidate − reference` ở `base`. Đối chứng giữ điều kiện có thêm trần, được chỉ rõ trong báo cáo.
- Mỗi quyết định là danh sách 2–3 hàng `tier, fee, waiver, benefit` áp dụng chung. Chứng nhận gồm số danh mục, số danh mục qua trần, chỉ số từng chính sách, cận và lãi của phương án đã chốt trong sáu trạng thái. Trình kiểm đọc lại hồ sơ, tính mọi điều kiện bằng [ledger độc lập](audit.py) và đối chiếu cả cận. Trạng thái `OPTIMAL_GRID` chỉ nói về tiêu chí lập kế hoạch đã làm tròn trong lưới và các ràng buộc của chính sách. `FIXED` dành cho biểu cố định.
- Kiểm chéo ba tình huống cùng hạt phải thấy cùng mã băm đầu vào, quyết định và chứng nhận. Tách lỗi ràng buộc cứng `violations` khỏi lãi âm hoặc nguy cơ phí cao sau chốt. Mốc không mở gói và cận biết trước chỉ xuất hiện trong phân tích, không phải phương án dự thi. Hạt phát triển không được dùng làm xác nhận.

## Lệnh và bằng chứng

Chạy tại gốc kho trong môi trường dự án. Mọi lệnh dưới đây đã trả mã 0 trên phiên bản cuối.

```powershell
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider pilots/pricing -q
.\.venv\Scripts\python.exe -B -m pilots.pricing.experiment --write
.\.venv\Scripts\python.exe -B -m pilots.pricing.experiment --check
```

Có 17 phép thử qua. Toàn bộ 90 lượt của 30 hạt được kiểm khi ghi và khi tái lập. Lần đo lại `--check` chạy qua cùng hàm chính với đồng hồ ngoài mất 11,839 giây, bộ nhớ làm việc đỉnh 85,79 MiB. Hai thư viện OpenBLAS đều ghi nhận mỗi thư viện một luồng. Thời gian là quan sát trên một máy, không cam kết hiệu năng. Rà thêm bằng cách đọc lại CSV, tính trung bình từng phương án, đối chiếu bảng báo cáo, khoảng t, danh mục từng hạt, đường dẫn cục bộ và mã băm nguồn.

| Tệp phát triển | SHA-256 trên bản đã ghi |
|---|---|
| `by_seed.csv` | `e729fd48a56c5d4cc87abb1ac5e2fc0d370764e7814f1ec882b023e8116a07a1` |
| `summary.json` | `e09301543433108355ff3c1fdf56f904543d79caf196454d7297368c65287953` |

## Lỗi đã gặp và sửa

1. Lần đầu kiểm 16/17, mã 1. Phép thử một hồ sơ giả định độ lệch do cộng riêng lớn hơn 1, trong khi trị tuyệt đối thật là 0,55331. Thay điều kiện tùy ý bằng kiểm đẳng thức đại số của chênh lệch mẫu số và kiểm dấu. Không sửa mô hình theo kết quả.
2. Lần gọi ghi đầu dừng trước hạt đầu tiên, mã 1. Mã băm gốc chứa một kết dòng CRLF ở cuối còn bộ kiểm chuẩn hóa toàn bộ về LF. Đối chiếu byte, lưu cả hai giá trị trên đầu biên bản và dùng chuẩn LF cho bộ kiểm. Nội dung [giao thức](PROTOCOL.md) giữ nguyên. Sau đó chạy đầy đủ, không loại hạt thua.

## Kết luận và việc cần phản biện

Chênh lệch chính −1.044,71 nghìn, khoảng t mô tả 95% từ −1.728,36 đến −361,06. Khi thị trường xấu đi, giảm bỏ lỡ hơn danh nghĩa 2.849,79 nhưng lỗ 30/30. Khi đảo chiều, chênh −5.612,71. Trong 29/30 hạt bất lợi, ngay cả cận biết trước cũng âm. Chưa có bằng chứng xác nhận độc lập. Đề nghị rà phép đổi trọng số phân khúc, ngưỡng miễn bằng đúng số dư, sai phí theo tháng và năm, giới hạn của chỉ báo thu nhập giả lập, điều kiện hoãn mở gói trong một thí nghiệm khác và giả định logit đối với gói thay thế gần nhau. Không tuyên bố kết quả vận hành hoặc bảo đảm công bằng.

