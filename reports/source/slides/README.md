# Nguồn bản trình chiếu Retail Decision Lab

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mở [Retail_Decision_Lab.pptx](../../Retail_Decision_Lab.pptx) trong PowerPoint. Tệp có 17 trang, 11 bảng và ghi chú cho từng trang. Năm biểu đồ dùng bảng tính Excel nhúng, có nguồn dưới vùng dữ liệu. Có thể chọn **Edit Data** để xem. Khi sửa dữ liệu, hãy tính lại bảng tính, làm mới biểu đồ và kiểm tra phần diễn giải cùng số trong tiêu đề vì các đoạn văn không cập nhật theo biểu đồ.

Mười bốn trang đầu giữ nguyên nội dung và bố cục của bản v1.0.0. Phụ lục bắt đầu ở trang 15 với [bảng đối chiếu của cả 16 bài](https://gaudenaq.github.io/retail-decision-lab/#results). Trang 16 giải thích vì sao kết luận P13 đổi chiều khi thay đối chứng. Trang 17 so sánh cảnh báo nhầm và bỏ sót ở P15, sau đó phân tích lợi ích chậm nhận của P16.

## Kiểm tra không cần Office

Từ thư mục gốc, dùng Python 3.10 trở lên. Lệnh chỉ đọc, không truy cập mạng.

```powershell
python reports/source/slides/verify.py
```

Trình kiểm tra đọc từng trang, ghi chú, cảnh báo, địa chỉ liên kết, các bảng, dữ liệu biểu đồ nhúng và bảng đo tải. Với phần mở rộng, chương trình kiểm tra phiên bản, mẫu đánh giá và số liệu tóm tắt với bốn tệp JSON, sau đó đối chiếu chênh lệch, khoảng tin cậy và chỉ tiêu trình bày trên phụ lục. Đối chiếu này không phát hiện được mọi lỗi dàn trang.

## Phạm vi bằng chứng

- [Danh mục mô phỏng](../../../docs/catalog.json) cung cấp ví dụ ở mẫu nhỏ, seed 42. [Quy ước tích hợp](../../../docs/INTEGRATION.md) giải thích cách phân bổ giá trị trong 30 ngày.
- [Kết quả 12 bài gốc](../../evaluation.json) gồm 80 lượt ngoài mẫu, trong đó P01 đến P04 có 10 lượt mỗi bài, P05 đến P12 có 5 lượt mỗi bài.
- [Bảng mở rộng](../../extended/summary.csv) có thêm 20 lượt, mỗi bài 5 lượt, từ các tệp [P13](../../extended/P13.json), [P14](../../extended/P14.json), [P15](../../extended/P15.json) và [P16](../../extended/P16.json). Các chênh lệch dùng cùng quần thể cho hai phương án. Đối chứng có trung bình cao nhất được chọn sau khi xem số liệu để mô tả. Khoảng tin cậy mô tả biến thiên giữa các lượt mô phỏng. Dãy hạt giống được dùng lại giữa các bài nên 100 lượt này không phải 100 mẫu độc lập của cùng một bài toán.
- [Thử nghiệm biên vốn](../../../projects/P03/study.csv) và [ví dụ dời cao điểm](../../../projects/P09/README.md) là các thử nghiệm phát triển riêng.
- [Bảng đo tải](../../scale/) lưu riêng từng lượt, bao gồm so sánh chia khối và giải toàn bộ trên cùng mẫu nhỏ. Thời gian, dung lượng bộ nhớ và số đề xuất chỉ đại diện cho cấu hình thí nghiệm đã lưu.

## Dựng lại bản trình chiếu

Mã dựng thuộc công cụ biên tập, độc lập với môi trường Python của bộ giải. Tệp đã xuất không cần bộ công cụ này để mở. Bản đang phát hành dùng Node.js 24, `@oai/artifact-tool` 2.8.268, `sharp` 0.35.6, `jszip` 3.10.1, phông Segoe UI và các trình kiểm tra trong gói Presentations của môi trường biên tập. Thư viện và gói kiểm tra không đi kèm kho mã.

Trong môi trường có các thành phần trên, đặt `SKILL_DIR` tới gói Presentations, `RUNTIME_PYTHON` tới trình chạy Python của bộ kiểm tra. Dùng thư mục tạm bên trong kho có thể phân giải ba thư viện Node. Mỗi lần chạy chọn tên phiên mới, chỉ dùng chữ thường không dấu, chữ số, dấu gạch nối hoặc gạch dưới.

```powershell
$env:TMP_DIR = Join-Path $PWD ".cache/slides"
New-Item -ItemType Directory -Force -Path $env:TMP_DIR | Out-Null
Copy-Item -LiteralPath reports/source/slides/build.mjs -Destination $env:TMP_DIR
node --check .cache/slides/build.mjs
node .cache/slides/build.mjs review01
python reports/source/slides/verify.py .cache/slides/review01/output/Retail_Decision_Lab.pptx
```

Mã dựng đọc dữ liệu cục bộ, tạo các phần tử PowerPoint gốc và bổ sung chú thích nguồn vào năm bảng tính bằng API bảng tính. Mỗi lần xuất tạo một ứng viên, tệp kiểm tra và bản trình chiếu trong thư mục riêng. Không tự thay thế bản phát hành. Sau khi cập nhật dữ liệu, cần đối chiếu lại phần nhận định, mở PowerPoint, xem từng trang ở tỷ lệ trình chiếu và kiểm tra biểu đồ sau khi lưu rồi mở lại bản sao.
