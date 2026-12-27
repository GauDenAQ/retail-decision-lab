# Thực hành bảo vệ quyết định P05–P16

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Mở tập phiếu Word](Defense_Workbook.docx) hoặc xem [nguồn dựng](build.py). Các tình huống dùng để tập trình bày và phản biện. Khi phỏng vấn, hãy nêu giả định, đối chứng và giới hạn của phép tính. Không gán kết quả cho ngân hàng hay coi buổi diễn tập là kinh nghiệm vận hành thực tế.

## Phát phiếu

In A4 một mặt. In thêm trang 2 nếu cần chấm nhiều lượt. Trong Word, có thể dùng Ctrl và nhấp số trang ở mục lục. Nếu gõ trực tiếp, hãy lưu một bản riêng trước khi mở thêm dữ kiện.

| Trang | Ai giữ | Cách dùng |
|---|---|---|
| 1–2 | Cả hai | Chọn bài, thống nhất cách chốt và thang tự chấm. Gợi ý 10 phút cho một lượt. |
| 3–14 | Người trình bày | Mỗi bài một tờ. Ghi quyết định, lập luận, số đúng đơn vị và giờ chốt. |
| 15–18 | Người hỏi | Chỉ đưa tờ đúng mã sau khi chốt. P08 khóa 4 ô, P09 khóa quy tắc và cách đếm, P10 khóa hai danh sách cùng 2 ô, P13 khóa lịch cùng 4 ô. |
| 19–30 | Giữ riêng đến cuối | So với phương án chuẩn và giải thích lựa chọn khác. Mỗi bài có các góc nhìn sản phẩm, kỹ thuật, tài chính và rủi ro. |

Ví dụ với P10, phát trang 8 trước. Sau khi chốt mới đưa trang 17. Đến cuối dùng trang 24 để tách sai số dự báo xác suất khỏi lãi của danh sách đã chọn.

Tập phiếu có **62 kết quả số của phương án chuẩn**, gồm 46 ô lúc chốt và 16 ô sau khi mở. Người học tự chấm lập luận theo thang 100 ở trang 2. Mức 80 là gợi ý. Giữ câu trả lời đầu để giải thích vì sao có hoặc không đổi quyết định. Tách phiếu khi in là cách kiểm soát trình tự. Tệp Word có thể chỉnh sửa và cho phép người đọc lật trước.

## Nguồn và cách dựng lại

Bộ dựng đọc [dữ liệu bài tập](../../../docs/practice/exercises.js) dưới dạng JSON, không thực thi JavaScript. Trước khi dựng, bộ kiểm yêu cầu dữ liệu khớp từng byte sau chuẩn hóa CRLF về LF với bản xuất từ [đề](../../../training/defense/questions.md), [phiếu mở](../../../training/defense/reveal.md), [lời giải](../../../training/defense/answers.md) và [quy tắc chia lượt, đơn vị](../../../training/defense/publish.py). Thang điểm lấy từ [hướng dẫn gốc](../../../training/defense/README.md). Dấu SHA-256 của dữ liệu đã chốt là `4f0942a873bec4f37f0e25c11bc37739b49348e809a24b3e021cd5b774ec85c6`.

Chạy từ gốc kho. Hai lệnh đầu dùng Python 3.10 trở lên và thư viện chuẩn. Hai lệnh cuối cần thêm `python-docx` và `lxml`. Môi trường dựng đã kiểm dùng Python 3.12.16, python-docx 1.2.0, lxml 6.1.1. Lệnh dựng ghi lại tập phiếu ở cùng thư mục. Chỉ dùng lệnh cuối nếu muốn kiểm mà giữ nguyên tệp.

```powershell
python -B -X utf8 -m training.defense.publish
python -B -X utf8 -m training.defense
python -B -X utf8 reports/practice/word/build.py
python -B -X utf8 reports/practice/word/build.py --check
```

Lệnh thứ hai hiển thị cả đáp số. Dùng sau buổi tập. Các lệnh trả mã 0 khi đạt. Khi thay dữ liệu, cần rà lại nội dung và dấu phiên bản, sau đó kiểm lại phân trang và mục lục.

## Phạm vi kiểm chứng

- Bộ kiểm đọc ngược 15 bảng dữ kiện từ Word, ghép thêm bảng mở cho P09, P10 và P13, rồi tính lại 62 giá trị bằng [phép tính gốc](../../../training/defense/proofs.py). Bộ kiểm so từng nhãn, đơn vị, lượt, số, chỗ trống và nội dung lời giải. Các giả định ghi bằng lời được quy định trong phép tính gốc. Đây là phép kiểm chuyển dữ liệu sang Word, không phải một mô hình độc lập thứ hai.
- Lệnh `--check` còn so nội dung XML chính, đầu trang, chân trang và quan hệ liên kết với bản dựng mới trong bộ nhớ. Dùng trên bản phát phiếu chưa điền. Bản người học đã sửa hoặc lưu lại bằng Word có thể khác XML dù nội dung nhìn giống nhau.
- Đã thử sửa riêng trên bốn bản sao trong bộ nhớ. Bộ kiểm từ chối dữ kiện P07 sai, đáp số P10 sai, ô P12 đã điền sẵn và đơn vị P09 sau mở bị đổi.
- Đã mở bản cuối bằng Microsoft Word 16.0 trên Windows với Times New Roman, kiểm 30 dấu trang đúng vị trí và 45 bảng Word. Đã xuất PDF kiểm nội bộ, đối chiếu ký tự, nhãn mô phỏng và số trang, xem đủ 30 ảnh ở 96 dpi. Mỗi đề, phiếu mở và lời giải nằm trọn trên một trang. Đã kiểm 86 liên kết nội bộ và 27 liên kết nguồn theo đường dẫn trong kho. Chưa kiểm khả năng truy cập trực tuyến, bản in giấy hoặc phân trang trên phần mềm khác.
- SHA-256 bản Word đã kiểm là `7738305f7cc376697e7f3be3dcb73829bc48b94e05550ae7a39870b0fa3d69a6`. Dấu tệp có thể khác khi thay phiên bản thư viện hoặc cơ chế nén.
