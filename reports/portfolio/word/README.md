# Báo cáo điều hành về thử nghiệm có giới hạn

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Đọc bản Word 8 trang](Portfolio_Review.docx).** Đề nghị trưởng nhóm cho diễn tập nội bộ trên hồ sơ giả lập. Ưu tiên xem quyết định P07, kiểm quỹ và cận P01, sau đó truy nguyên máy 65 trong P13. P04 minh họa lý do giữ nguyên quy tắc dự phòng dù có kết quả thuận lợi về điểm trung bình. Chưa có thí điểm với khách hàng.

Các đoạn văn, 9 bảng và 2 biểu đồ đều sửa được trong Word. Mỗi biểu đồ có trang tính `Data` nhúng riêng. Chọn biểu đồ rồi chọn **Chart Design → Edit Data** trên bản sao. Khi phát hành lại, hãy sửa nguồn văn bản trong [content.py](content.py) và kiểm tra lại các căn cứ thay vì lưu đè tệp chuẩn bằng Word.

## Kiểm trên bản tải về

Chạy từ thư mục gốc của kho mã. Hai lệnh đầu chỉ dùng thư viện chuẩn Python 3.10 trở lên. Lệnh cuối in bảng số chưa làm tròn. Không cần mở Word, kết nối mạng hay chạy bộ giải.

```powershell
python -B -S -X utf8 -m reports.portfolio.word.check
python -B -S -X utf8 -m unittest reports.portfolio.word.test_checks -v
python -B -S -X utf8 -m reports.portfolio.word.evidence
```

Lệnh `check` trả mã 0 khi nội dung, nguồn và bản Word khớp. Khi thiếu tệp, sai số liệu hoặc lệch dấu, lệnh dừng với mã khác 0. Các ca kiểm cố tình thay đầu vào trên bản sao trong bộ nhớ. Có thể chạy bằng pytest với `python -B -m pytest reports/portfolio/word/test_checks.py -q`.

| Trang | Nguồn đọc trước | Câu hỏi đối chiếu |
| --- | --- | --- |
| 1–2 | [Sổ 16 bài](../../../runs/summary.csv), [12 bài gốc](../../evaluation.json), [P13](../../extended/P13.json) đến P16 | Khi đổi từ quy tắc gốc sang đối chứng mạnh cố định theo bài, rồi sang đối chứng tốt nhất từng lượt, số bài cao hơn, hòa và thấp hơn thay đổi thế nào? |
| 3–4 | [Đợt dừng](../../appointment/incident/README.md), [giao thức đợt mới](../../../research/appointment_trial/PROTOCOL.md), [số liệu từng ca](../../appointment/trial/observations.csv) | Đối chiếu riêng 1.024 ca R30, hai cận một phía, 54 ca tăng điểm kèm thêm hẹn lỡ và ca 824. Không gộp lịch của đợt đã dừng. |
| 5 | [Bảng 34 ca](../../../quality/scale_claims/extended_cases.csv), [sổ tải](../../scale_study/scale-10m.json), [kiểm tra độc lập](../../scale_study/10m-independent.json) | Phân biệt 30 ca kiểm chính ở 100.000 hồ sơ và một lần đo 10 triệu. Tính riêng thay đổi giá trị dự báo của lịch và thay đổi khoảng cận. |
| 6 | [Sổ máy 65](../../../atm_view/sample.json), [tổng hợp diễn tập](../../../quality/contingent_review/findings.json), [quy tắc dừng](../../../research/contingent_refill/PILOT.md) | Cộng tồn, nạp, giao, thiếu từng ngày. Đối chiếu tỷ lệ phục vụ của mạng với máy đơn lẻ. Tách 32 kỳ phát triển khỏi 5 lượt nghiệm thu ban đầu. |
| 7 | [Điểm từng danh mục](../../reserve/evidence/scores.csv), [thống kê](../../reserve/evidence/summary.json), [độ nhạy](../../../quality/reserve_results/README.md) | Ghép cùng danh mục cho hai cách dự phòng. Đối chiếu tần suất, điểm, mức thiếu ở đuôi, số trường hợp cùng tăng và độ nhạy khi thêm chi phí. |
| 8 | [Ca phát triển P07](../../../quality/appointment_cost/README.md), [P01](../../scale_study/README.md), [P13](../../refill/README.md) | Thử thay trọng số ở ca 19710, rà quỹ từng khối và truy nguyên hai ngày thiếu tiền. Năm lệnh kiểm ở cuối trang đọc các sản phẩm công khai. |

[Mã đối chiếu dữ kiện](evidence.py) tính lại các đại lượng dùng trong báo cáo. [Bộ kiểm](check.py) so văn bản, bảng, đích liên kết, trục, dãy số, vùng tham chiếu và các ô trong từng tệp XLSX nhúng. [Danh sách dấu](manifest.json) lưu SHA-256 trên đúng byte DOCX, cùng dấu 26 tệp đầu vào và 6 tệp mã sau khi chuẩn hóa CRLF thành LF. Mở rồi lưu lại bằng Word có thể làm thay đổi byte. Các liên kết được đối chiếu với đường dẫn trong kho, không truy cập Internet để thử máy chủ. Chưa giải lại từng lịch, xác thực các sổ gốc dung lượng lớn hoặc kiểm tra khả năng áp dụng trên dữ liệu thật. Dấu tệp hỗ trợ so với bản chuẩn đã biết, không phải chữ ký của bên thứ ba.

## Dựng lại khi thay đổi nguồn

Bản tham chiếu được dựng bằng CPython 3.12.16 với `python-docx==1.2.0`, `openpyxl==3.1.5` và `lxml==6.1.1` trong môi trường tạo tài liệu riêng. Bộ dựng dùng [kiểu trình bày chung](../../dispatch/word/layout.py). Kiểm nội dung bằng `check` độc lập với phiên bản của các gói dựng.

```powershell
python -B -X utf8 -m reports.portfolio.word.build --draft
python -B -X utf8 -m reports.portfolio.word.build --check
```

Lệnh `--draft` chỉ ghi `.qa/Portfolio_Review.docx` cạnh mã nguồn. Lệnh `--check` dựng trong bộ nhớ rồi so đúng byte. Khác bộ nén ZIP hay phiên bản thư viện có thể làm khác byte. Khi có thay đổi đã duyệt, dùng `python -B -X utf8 -m reports.portfolio.word.build --write` để thay cả Word lẫn danh sách dấu, sau đó kiểm lại từ đầu.

## Kiểm tra bản in trên Windows

Dùng Microsoft Word, phông Times New Roman và môi trường Python có `pdfplumber==0.11.9`, `pypdfium2==5.13.0`, `Pillow==13.0.0`. Từ thư mục gốc, chạy trong PowerShell.

```powershell
./reports/portfolio/word/render.ps1
python -B -X utf8 -m reports.portfolio.word.proof --png
```

`render.ps1` mở bản chuẩn chỉ đọc trong phiên Word riêng rồi xuất `.qa/final.pdf` và dấu của DOCX. Thêm `-Draft` để xuất riêng bản dự thảo. `proof` kiểm bản chuẩn 8 trang, dòng cảnh báo, số trang, tiêu đề, đoạn văn, nội dung từng cột bảng, liên kết và 15 nhãn số kèm vị trí theo trục. Mỗi lần đổi DOCX cần xuất lại PDF. Kiểm vị trí được thiết kế cho Word 16.0 trên Windows, khổ Letter của mẫu chung. Phiên bản dàn trang khác có thể cần kiểm tra trực quan riêng.

Mở lần lượt `.qa/final-1.png` đến `.qa/final-8.png` để soát dấu tiếng Việt, nhãn cột, ngắt trang, dấu gạch dưới trong các lệnh và khoảng trống quanh bảng. Trên hai bản sao riêng, đổi ô `Data!B2` của biểu đồ trang 2 từ 15 thành 14 và của biểu đồ trang 6 từ 20 thành 19. Xuất từng bản sao và xem nhãn đã đổi, sau đó kiểm lại dấu của bản gốc. Thư mục `.qa/` chỉ dành cho kiểm thử cục bộ, không đưa lên bản phát hành.
