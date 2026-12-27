# Thẩm định sản phẩm và kỹ thuật 2.1

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Báo cáo Word 10 trang](Adaptive_Review.docx) trình bày năm nghiên cứu theo quy tắc xác nhận chung. Đọc trang 1–2 để phân biệt hiệu chính, mức thấp nhất và bất định. Trang 3–8 nêu rủi ro từng quyết định, trong đó trang 5 là biên bản loại mẫu đầu của P03. Trang 9 thay trọng số để kiểm độ nhạy. Trang 10 có lệnh chạy một ca thắng nhưng vẫn lỗ.

## Nguồn và giới hạn

[Thống kê xác nhận](../../../adaptive/summary.json) và [kết quả tái chấm độc lập](../../../quality/crosscheck/verified.json) phải khớp trước khi dựng. [evidence.py](evidence.py) đọc [8.700 dòng điểm](../../../adaptive/observations.csv), kiểm 1.500 bản ghi theo mã băm, đối chiếu danh mục hạt và kiểm P03 đã thay toàn bộ mẫu, bốn bài khác giữ nguyên. Trình dựng tính lại hiệu chính, chênh điểm thấp nhất, các phân vị, khoảng t, p hai phía và hiệu chỉnh Holm. Sai số tuyệt đối khi đối chiếu tiền không vượt 10⁻⁷ nghìn đồng. Biểu đồ và bảng lấy dữ liệu từ kết quả tái chấm đã đối chiếu.

[Ca P03 bị loại](../../../pilots/round1/README.md), [thử nghiệm quyền chờ](../../../research/menu_option/README.md), phép thay trọng số và [ví dụ phát triển 4601](../../../pilots/pricing/by_seed.csv) được trình bày riêng. Các phần này không đóng góp vào phép kiểm chính. [Giao thức](../../../pilots/CONTRACT.md) định nghĩa một cụm là ba phép chấm cùng hạt. Không gộp tiền giữa các bài khác đơn vị và kỳ hạn.

## Dựng và kiểm lại

Từ thư mục gốc, dùng môi trường tài liệu riêng có Python 3.12.16, python-docx 1.2.0, lxml 6.1.1 và openpyxl 3.1.5. Mã bố cục ở [layout.py](layout.py) kế thừa thiết kế của báo cáo Studio. Mã nội dung ở [build.py](build.py) và kiểm tệp ở [check.py](check.py). Không cần cài gói dựng Word vào môi trường mô phỏng.

```powershell
python -B reports/adaptive/word/build.py
python -B reports/adaptive/word/check.py
& ./reports/adaptive/word/render.ps1
python -B reports/adaptive/word/check.py --render-text .cache/word3/final.txt
```

Đóng bản DOCX trước khi dựng lại. [render.ps1](render.ps1) yêu cầu Microsoft Word trên Windows, phông Times New Roman và hai công cụ Poppler `pdftotext`, `pdftoppm` trên PATH. Script mở tài liệu chỉ đọc bằng phiên Word riêng, ghi bản in và ảnh vào `.cache/word3/` rồi đóng phiên vừa mở. Kiểm lần lượt ảnh `final-01.png` tới `final-10.png`. Chỉ tạo lại số liệu báo cáo cho một bộ nghiên cứu mới sau khi xem lại khóa dữ liệu trong `evidence.py`, diễn giải, ví dụ, phép kiểm và ngưỡng đổi dấu. Mã dừng nếu tệp nguồn khóa đã thay đổi.

Với môi trường mô phỏng của dự án, có thể tái hiện lỗi cũ, ca thua và kiểm gói lưu trữ. Đặt đúng gói ZIP bên cạnh thư mục `adaptive` ở gốc kho. Thư mục đầu ra của lệnh `run` phải chưa tồn tại.

```powershell
python -m pilots.round1.diagnose
python -m workbench.revision run pricing --seed 4601 --scenario shift --out runs/p02-4601
python -m workbench.revision verify
python -m workbench.revision verify --archive adaptive-1500.zip
```

## Kiểm tra bản bàn giao

- Dựng và kiểm trong môi trường tài liệu nêu trên, mã thoát 0. SHA-256 của Word là `a002b242524fa0476b8947db76e9d4de6c96d56558efde931e8567921924b0be`.
- Đã mở bằng Word 16.0, kiểm trực quan đủ 10 trang tại 108 dpi. Đã đọc lại 11 bảng, 2 biểu đồ gốc Word, 2 bảng tính nhúng, nguồn dữ liệu và bộ nhớ đệm. Trường tác giả, công ty và người sửa trống. Không có liên kết đến tệp bên ngoài. Chưa kiểm bố cục trên LibreOffice.
- Đã thử sửa ô B2 của từng bảng tính nhúng trên các bản sao độc lập. Nhãn cột đầu đổi từ 5 lên 12 và từ 619 lên 626 tương ứng. Bản chính vẫn giữ mã băm cũ. Đã đóng các phiên Word và Excel dùng để thử.
- Đã chạy chẩn đoán P03 và lệnh chạy hạt 4601 ở trên bằng `.venv`, chuyển đường dẫn đầu ra sang `.cache/word3/menu-4601`. Cả hai lệnh trả 0. Ở P03, bộ kiểm từ chối nghiệm mặc định cũ, đúng mục đích tái hiện lỗi.
- Đã kiểm bảng và gói bằng `verify --folder adaptive` và `verify --archive .cache/adaptive-1500.zip`, mã thoát 0. Cả 8.700 điểm qua kiểm gói có SHA-256 `3a3e3d02df59454751101fc9ec3da8632a41f3727314b99e4c5328d85ca0b1c6`. Không bật `--resolve` trong lượt kiểm tài liệu này. Tham số đó dành cho bước giải lại độc lập.
