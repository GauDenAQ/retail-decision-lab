# P01. Khi nào cần lập lại lịch liên hệ?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Báo cáo Word](Scheduling_Review.docx) có thể đọc độc lập. Để thuyết trình ngắn, dùng trang 3 để chứng minh một lần giảm quỹ làm đổi lịch, trang 4 để giải thích vì sao tăng thời gian có thể chỉ làm chặt cận, rồi trang 7 để phản biện kết luận về tốc độ. Các khoản tiền là đồng dự báo cho 30 ngày. Bài tập diễn ra trước khi thực hiện lịch và không liên hệ người thật.

## Đường đến bằng chứng

| Trang | Tệp gốc | Câu hỏi kiểm lại |
|---|---|---|
| 1–2 | [Ba hồ sơ ứng dụng](../../../scheduling_app/examples), [dữ liệu giao diện](../../../docs/scheduling/cases.js), [hợp đồng](../../../dispatch/CONTRACT.md) | Xác định danh sách bị chặn và lịch cũ. Đối chiếu 13 giữ nguyên, 2 đổi, 3 bị chặn và 4 bổ sung. Chỉ hai lần đổi chịu phí. |
| 3 | [Đề exchange](../../../scheduling_app/examples/exchange/result.json), [quy tắc](../../../scheduling_app/rules.py) | Duyệt từng tin và từng cặp trên cùng 1.000 mã. Lượt kênh 99% làm tròn xuống còn 0 cuộc gọi và 989 tin. Hàng no_calls trong lần kiểm khác dùng 80 mã nên không dùng thay cho phép tính ở đây. |
| 4 | [Kiểm CLI](../../../quality/scheduling_cli_review/evidence.json), [phép loại ngưỡng](../../../quality/scheduling_cli_review/audit.py) | Ghép examples.open với generated.closed theo dấu đề. Cận giảm 141 đồng, lịch chọn v0 giữ 1.400.954 đồng. Kiểm thêm hậu nghiệm không đổi mã 3 của mẫu open. |
| 5–6 | [Bảng 63 đề](../../../quality/scheduling_release/comparison.csv), [nguồn v3](../../../research/portfolio_components/development.json), [ví dụ hai khách](../../../research/certificate_engine/example/problem.json) | Giữ riêng 30 đề chiến dịch và 33 đề dựng tay. Phân biệt 47 chứng minh khi lập lịch với 61 lịch v3 đạt mức tối ưu sau đối chiếu. |
| 7 | [Từng lần đo](../../../research/certificate_engine/followup/timings.json), [kiểm độc lập trong dự án](../../../quality/certificate_review/review.json) | Hai lịch mỗi đề chiến dịch, bốn chế độ mỗi lịch. Cộng proof_s và verify_s. Bốn lịch của hai đề còn mở ở chuẩn được tách sau khi đo. Lợi thế 74,921 giây ở bốn lịch này bù cho 0,155 giây tăng ở 56 lịch còn lại. |
| 8 | [Cú pháp ứng dụng và mã kết thúc](../../../scheduling_app/README.md) | Tên thư mục đầu ra phải mới. Mốc 0 giây vẫn lập lịch. Kiểm tra trường exit_code của từng hồ sơ. |

## Tái tạo và kiểm

Chạy từ thư mục gốc của kho. Ba lệnh sau chỉ đọc hồ sơ. Đã chạy trên Windows, CPython 3.10.7, mỗi thư viện số dùng một luồng. Cả ba lệnh kiểm trả mã 0. Lệnh cuối kiểm lại 60 chứng thư và 240 lượt bổ sung.

```powershell
python -B -S -X utf8 -m quality.scheduling_release --check
python -B -S -X utf8 -m quality.scheduling_cli_review --check
python -B -S -X utf8 -m quality.certificate_review --check --followup
```

Để chạy ví dụ ở trang 8, dùng môi trường có [các gói của dự án](../../../requirements.lock). Đã thử năm cấu hình bằng PowerShell, chỉ đổi nơi lưu sang thư mục kiểm riêng. Ba lượt exchange với quỹ và lượt kênh lần lượt 100/100, 99/100, 100/99 đều trả 0 và đạt 10.075.000, 5.200.001, 10.074.999. Hai lượt 13603 với 0 và 5 giây trả 3 và 0. Chạy verify kèm --bundle, kể cả khi thêm --rebuild cho lượt 0 giây, vẫn nhận 3 như dự kiến. Không đo lại thời gian lịch sử, không thử giao diện trong trình duyệt và không sinh lại toàn bộ 63 đề.

Dùng môi trường dựng tài liệu riêng. Phiên bản đã kiểm gồm CPython 3.12.16, python-docx 1.2.0, lxml 6.1.1 và openpyxl 3.1.5. [Mã đối chiếu](evidence.py) đọc lại bảng và so dữ liệu, [mã dựng Word](build.py) dùng [bố cục Điều phối](../../dispatch/word/layout.py). Chạy lệnh đầu để tạo lại và ghi thay bản Word cùng tên. Chỉ chạy lệnh thứ hai khi kiểm bản hiện có. Nếu số liệu, dấu tệp hay bố cục không khớp, chương trình dừng với mã khác 0.

```powershell
python -B -X utf8 -m reports.scheduling.word.build
python -B -X utf8 -m reports.scheduling.word.build --check
```

## Kiểm bản cuối

Microsoft Word 16.0 trên Windows đã xuất PDF từ bản sao trùng dấu của báo cáo. Đã xem đủ 8 trang PNG ở 96 dpi, kiểm tiêu đề, chân trang, ngắt dòng, 8 bảng và 2 biểu đồ. Bảng tính của biểu đồ nằm trong tệp Word. Đã thay giá trị ô B2 của từng biểu đồ trên bản sao riêng qua Word ChartData, xuất lại và kiểm nhãn mới ở trang 5 và 7. Tệp bàn giao giữ nguyên. Khi đổi môi trường, cần xem lại bản kết xuất vì bộ kiểm cấu trúc không tự xác nhận phân trang.

SHA-256 của bản đã xem là `0bd835b01d12ce42f9d4d108e1b239e7598480f888f33be0e41b0cf89fac861c`.
