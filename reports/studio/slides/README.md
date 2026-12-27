# Bản trình chiếu Decision Studio

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Mở [Decision_Studio.pptx](../Decision_Studio.pptx) trong PowerPoint. Tệp gồm 15 trang có ghi chú thuyết trình, 8 bảng và 5 biểu đồ chỉnh sửa được. Mỗi biểu đồ có bảng tính Excel nhúng và dẫn nguồn dưới vùng dữ liệu. Phần mềm trình chiếu không cần kết nối mạng. Ba liên kết ở trang cuối trỏ đến mã nguồn, Studio và phòng thực hành trên web.

## Trình bày và chất vấn

- Trang 2–5 phân biệt số lần thắng với mức tăng điểm trung bình. So sánh chính dùng 100 cặp cho mỗi nghiên cứu, có hiệu chỉnh Holm trên sáu giá trị p hai phía. Khoảng t 95% báo riêng từng bài. Mỗi hạt ghép tình huống cơ sở với tình huống thay đổi. Hai tình huống cùng hạt không được tính như hai mẫu độc lập. Trong 600 cặp, cột `input_hash` trùng nhau ở 400 cặp. 200 cặp còn lại khác dấu đầu vào vì [P09 đổi thời điểm đến](../../../studies/queueing/inputs.py) và [P01 + P07 đổi số chuyên viên](../../../studies/coordination/api.py). Trong từng lượt, các chính sách vẫn nhận cùng thông tin và giới hạn.
- Trang 6–11 phân tích sáu bài. Nên hỏi vì sao P08 tăng điểm dù lợi nhuận giảm, vì sao P09 cần so với cả lịch có cùng quyền đổi ca và tại sao P10 vẫn nên dừng hỗ trợ khi giá trị kỳ vọng âm. P13 hiển thị chi phí dương ở trang 10. Khi so điểm, dùng số đối của chi phí.
- Trang 12 lấy đúng dòng có `delta` nhỏ nhất khi `scenario=shift` trong từng nhóm P04, P10 và P13. Nếu đồng hạng lấy dòng xuất hiện trước. Đây là ví dụ để kiểm tra quyết định. Trang 13–15 nêu cách tái lập, phân công và một đề xuất thử tiếp trên mô phỏng.
- Dùng **Edit Data** để sửa biểu đồ trên một bản sao. Sau khi tính lại bảng tính, làm mới biểu đồ và kiểm tra cả lời dẫn. Các cột dùng số làm tròn tới đơn vị, chênh lệch trong phần diễn giải tính từ dữ liệu chưa làm tròn. Đoạn văn và tiêu đề không tự thay đổi theo bảng tính.

## Nguồn và kiểm tra

Dùng [giao thức](../../../studies/CONTRACT.md), [kế hoạch xác nhận](../../../evidence/confirmation-plan.json), [cam kết kế hoạch](../../../studies/plan-v2.sha256) và [phiên bản mã](../../../evidence/freeze.json). Chỉ lấy kết quả từ [bảng cuối](../../../evidence/summary.json) và [1.200 lượt chấm](../../../evidence/paired.csv). Xem [bảng đầy đủ](../../../evidence/REPORT.md) để đối chiếu độ lệch chuẩn, trung vị, phân vị 10%, cực trị, số thắng, hòa và thua. Không dùng lượt phát triển hoặc lần chạy bị thay thế để kết luận.

Chạy từ gốc kho, với Python 3.10 trở lên. Lệnh sau chỉ cần thư viện chuẩn, không cần Office hoặc mạng.

```powershell
python reports/studio/slides/verify.py
```

Bộ kiểm tra đối chiếu dấu vân tay dữ liệu, 600 hạt rời nhau giữa sáu bài, hai dấu đầu vào theo từng cặp bài và hạt, điểm ba chính sách, thống kê theo cặp và khoảng tin cậy. Giá trị p được tính lại bằng tích phân Simpson của phân phối t với 99 bậc tự do, sau đó áp dụng Holm. Chương trình kiểm tra các bảng số, ghi chú, dòng cảnh báo, địa chỉ liên kết, nhãn, công thức và số liệu trong từng biểu đồ và bảng tính. Chỉ tiêu phụ được đối chiếu với bảng tổng hợp. Để tính lại từ quyết định cần đúng môi trường của dự án và gói bản ghi tương ứng.

```powershell
python -m workbench.publication verify --archive decisions-1200.zip
```

## Dựng lại

Thiết kế kế thừa bìa, phông chữ, bảng màu và bố cục chung của [Retail Decision Lab](../../Retail_Decision_Lab.pptx), dùng [biểu trưng dự án](../../../docs/mark.svg). Bản trước giữ nguyên. Mã dựng cần Node.js 24, `@oai/artifact-tool` 2.8.268, `sharp` 0.35.6, `jszip` 3.10.1, Segoe UI và gói Presentations của môi trường biên tập. Gói dựng và công cụ kiểm tra bố cục không đi kèm kho.

Trong môi trường có các thành phần này, đặt `SKILL_DIR` tới thư mục Presentations và `RUNTIME_PYTHON` tới Python của gói dựng. Thư mục tạm cần phân giải được ba thư viện Node ở trên. Chọn một tên lượt dựng chưa tồn tại, gồm tối đa 24 chữ thường không dấu, chữ số, dấu gạch dưới hoặc gạch nối.

```powershell
$env:PYTHONUTF8 = "1"
$env:TMP_DIR = Join-Path $PWD ".cache/slides2"
New-Item -ItemType Directory -Force -Path $env:TMP_DIR | Out-Null
Copy-Item -LiteralPath reports/studio/slides/build.mjs -Destination $env:TMP_DIR
node --check .cache/slides2/build.mjs
node .cache/slides2/build.mjs review01
python reports/studio/slides/verify.py .cache/slides2/review01/output/Decision_Studio.pptx
```

Bản dựng mới và biên bản `validation.json` nằm trong thư mục lượt dựng. Chương trình không ghi đè tệp bàn giao. Kiểm tra lại hiển thị trong PowerPoint trước khi dùng. Tên nội bộ và siêu dữ liệu gói có thể khác giữa hai lần dựng.

## Phạm vi kiểm tra bản bàn giao

SHA-256 của bản giao là `09a74f6511461c1028c4b59080a4581923ab8cc0d86e735ba0ff89be9d2f4df1`. Đã mở bằng Microsoft PowerPoint 16.0 trên Windows và xem đủ 15 ảnh 1.280 × 720. Chỉ trang 3 thay đổi nội dung và ghi chú. 14 ảnh còn lại khớp từng byte với bản cũ. Không phát hiện chữ bị cắt hay khung chữ có nội dung cao hơn khung quá 3 điểm. Đã soát 8 bảng, 5 biểu đồ và các bảng tính nhúng. Trên bản sao, đã sửa ô đầu và ô cuối phần dữ liệu của cả 8 bảng, lưu rồi mở lại. Cả 16 ô giữ thay đổi.

Mã kiểm trả 0 cho bản mới và loại bản cũ do nhầm đơn vị ghép cặp. Đã kiểm các đích liên kết trong tệp, chưa kiểm trạng thái trang web. Trình xem khác và máy thiếu phông có thể hiển thị khác.
