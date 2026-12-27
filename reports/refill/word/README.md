# P13 · Tiếp quỹ ATM khi cầu đổi chiều

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Báo cáo Word](Refill_Review.docx) gồm 12 trang. Bắt đầu ở trang 2 với máy 65. Trang 4 phân biệt hai cặp lịch. Trang 7–8 giải thích tiền phải chi thêm, trang 10 phân tích cận khi biết trước, trang 11 nêu phạm vi kiểm chéo. [Bản đồ nguồn](manifest.json) ghép mỗi trang với tệp nguồn, trường dữ liệu, phép tính, nội dung bảng và giá trị biểu đồ. Dấu nguồn tính trên văn bản chuẩn LF hoặc nội dung sau giải nén của kho lịch.

## Dựng lại từ gốc kho

Dùng bản sao đầy đủ của kho, gồm các mô đun kiểm và dữ liệu phát triển. Các lệnh dựng chạy trong môi trường làm tài liệu có Python, NumPy, python-docx, lxml và openpyxl. Bản bàn giao dùng lần lượt 3.12.16, 2.3.5, 1.2.0, 6.1.1 và 3.1.5. Kiểm PDF tùy chọn dùng pdfplumber 0.11.9. Giao diện dùng lại [bố cục Điều phối](../../dispatch/word/layout.py).

```console
python -B -X utf8 -m reports.refill.word.build --check
python -B -X utf8 -m reports.refill.word.build
```

Lệnh đầu chỉ đọc và so với bản dựng trong bộ nhớ. Lệnh sau thay DOCX cùng manifest. Nếu đã sửa trực tiếp trong Word, giữ riêng bản sửa trước khi dựng. Khi thay phiên bản thư viện hoặc lưu lại bằng Word, XML hoặc dấu tệp có thể đổi dù con số vẫn giống. Không tự đổi dấu để bỏ qua khác biệt.

Để kiểm thêm bản in, xuất toàn bộ từ Microsoft Word với phông Times New Roman, khổ Letter, lưu PDF trong thư mục tạm rồi truyền đường dẫn. Ví dụ dùng đường dẫn tương đối sau khi xuất.

```console
python -B -X utf8 -m reports.refill.word.build --check --pdf ".cache/refill-word200/final/Refill_Review.pdf"
```

[Chương trình đọc nguồn](evidence.py) ghép CSV theo kỳ, hướng cầu và lịch, đối chiếu kho quyết định, kiểm bảo toàn tồn, từng khoản phí, mức đạt trước làm tròn, cặp so sánh, thứ hạng, bảng 4/28/32 kỳ, số máy yếu và cận theo mốc. [Chương trình dựng](build.py) kiểm Word, bảng, tiêu đề, sổ Excel nhúng và dữ liệu biểu đồ. Chế độ PDF kiểm thông báo, tiêu đề, số trang, ô số và nhãn cột. Kiểm tự động không thay cho đọc trực quan.

## Kiểm riêng số liệu và lịch

Dùng Python của dự án với môi trường đã khóa, một luồng. Các lệnh sau chỉ dùng mẫu phát triển đã công bố, không đưa dữ liệu khách hàng vào. Mã thoát 0 nếu đạt. Lệnh cuối mất nhiều thời gian hơn do giải lại toàn bộ chín lịch mới.

```console
python -B -X utf8 -m quality.contingent_review.case
python -B -X utf8 -m quality.early_review --check
python -B -X utf8 -m research.contingent_refill.limits
python -B -X utf8 -m quality.contingent_review --solve --verbose
```

- [Thí nghiệm cũ](../../../research/early_service/README.md) tính hiệu **menu-72-150 trừ locked-72-150**. Kiểm lại 2.880 lượt và 768 cận theo [biên bản cũ](../../../quality/early_review/README.md).
- [Thí nghiệm mới](../../../research/contingent_refill/PILOT.md) lấy **p180-w75-c1-s1 trừ p180-w75-c0-s0**. Ba hướng theo thứ tự gốc, bật tăng, giảm kéo dài. Số kỳ đạt đi từ 20/20/32 lên 26/23/32. Cả hai lịch dùng hết 604 chuyến ở hai hướng đầu. Riêng bảng dưới trang 6 giữ định giá tồn rồi so với c1-s0 để đo phần ghép hướng. Giá phạt khi chấm vẫn là 12 nghìn đồng mỗi bó thiếu.
- [Kiểm chéo nội bộ](../../../quality/contingent_review/README.md) đã chạy lại đủ 2.208 lượt, 5.564.160 ngày-máy, 8.832 mốc và 3.456 đoạn của chín lịch mới, tương ứng 1.984 bài phân biệt. 14 lịch cũ được chấm lại theo hồ sơ, không tối ưu lại. Lệnh tính lại [cận hậu kiểm](../../../research/contingent_refill/diagnostics.json) khớp 1.248 phép tính. Ở ngày 10 khi cầu bật tăng, 31 kỳ còn lịch đạt nếu biết trước, chỉ 23 kỳ đạt khi thực hiện. Chênh 8 trên 9 ca trượt chưa phải số kỳ có thể cứu trong thực tế.

Các lệnh dựng Word không tự chạy lại quy hoạch động cho cả lô. Dùng các lệnh kiểm riêng ở trên để xác minh độc lập. Những kết luận này chỉ cho 32 kỳ phát triển đã biết, gồm bốn kỳ đầu dùng chỉnh thiết kế. Chưa có xác nhận ngoài mẫu, chưa kiểm tuyến vận chuyển hoặc tính khả thi trên mạng thật.

## Kiểm bản bàn giao

Đã mở bằng Word 16.0, xuất PDF và đọc từng trang qua 12 ảnh ở 96 dpi. Có 17 bảng Word và hai biểu đồ cột. Trên hai bản sao, đã thay ô B2 trong sổ nhúng từ 5 thành 16 tại trang 2 và từ 20 thành 25 tại trang 4. Sau khi lưu, sổ và nhãn cột trên bản in đều cập nhật. Bản gốc giữ nguyên. Dựng lại trong bộ nhớ khớp từng byte ở môi trường trên.

SHA-256 DOCX `04d0b22f25b1f965baa0125649fc64e4da1b50f7cd2e37f46c91ac0614b1c71c`.
