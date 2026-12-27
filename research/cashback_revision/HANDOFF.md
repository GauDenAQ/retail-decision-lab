# Bàn giao RDL-79 · P06

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Đọc kết luận, công thức và các ca thua](README.md). Bản phát triển hậu kiểm, chờ phản biện riêng. Không có mẫu xác nhận mới. Chỉ thêm nội dung trong thư mục này. Không đổi nguồn hay tái tạo bằng chứng của RDL-56 và RDL-72.

## Các mốc đã kiểm

1. Đọc [RDL-56](../cashback_cycles/PROTOCOL.md), [RDL-72](../../quality/cashback_review/README.md) và [P06](../../projects/P06/README.md). Chốt [giao thức](PROTOCOL.md) trước lượt tính mới. Khắc phục sai lệch cắt số thực ở tọa độ dự báo của phương pháp mới, giữ nguyên đối chứng gốc. Bổ sung hạch toán năm mốc và kiểm độc lập nhánh chưa đi, kể cả khi thay lại mã băm.
2. Thử tích hợp ở 5107. Ghi [khóa](development/source.json) trước quét phát triển. Chạy 120 hồ sơ, 1.080 sổ và tích phân hữu hạn, khớp sổ gốc cho cả năm đối chứng kế thừa. Mốc tạo 19,252 giây, đỉnh 51,28 MiB. Tệp quyết định nén có SHA-256 `c532e915c234504e3279d051ee1a4c311d0b7d613bc4ecac39251beb22c34565`.
3. Thấy chỉ hai luật được chọn nên chốt chẩn đoán [EXTRA](EXTRA.md) rồi so với lặp ngưỡng một triệu và lịch tĩnh tối ưu cũ. Phần này tách khỏi bằng chứng chính. Tệp [extra.json](extra.json) được tính lại khi kiểm phụ lục.
4. Đã đọc lại tệp kết quả, tính lại cả lãi tạm và lãi quyết toán hạt 5109, kiểm ca chống sửa, bất biến tiền tố và vét cây nhỏ. Các lệnh dưới đều đã trả 0. Trên Windows dùng Python 3.10.7 trong môi trường kho, NumPy theo bản khóa, một luồng. Lượt kiểm chính 11,485 giây, đỉnh 42,30 MiB. Pytest qua 39 ca trong 17,43 giây. Các thời gian chỉ để tham khảo. Mã dùng pathlib, UTF-8 và cú pháp Python 3.10. Chưa chạy thực tế Linux hoặc Python 3.11–3.13. Không xác nhận hiệu năng các nền tảng đó.

```powershell
$env:PYTHONUTF8 = $env:PYTHONDONTWRITEBYTECODE = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
.venv/Scripts/python.exe -B -m research.cashback_revision.cli verify
.venv/Scripts/python.exe -B -m research.cashback_revision.cli run 5107 reversal
.venv/Scripts/python.exe -B -m research.cashback_revision.extra
.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider research/cashback_revision --tb=short
```

Lượt đầu tạo bằng `cli create development`. Thư mục đã tồn tại nên lệnh đó hiện trả 1 đúng thiết kế. Để dựng riêng, đặt tên mới như `cli create rerun`. Kiểm thử đã xác nhận không ghi đè thư mục cũ. Không cần tạo lại để kiểm chứng.

## Điểm cần phản biện

- Đuôi tương đối tốt hơn lõi cũ khi đảo chiều, nhưng thua lịch phẳng 26/30 hạt. Ưu thế trung bình ở base so với lịch phẳng chỉ 232.215 đồng, còn thua lõi cũ 1.913.751 đồng. Không dùng mô phỏng này làm căn cứ duy nhất để đổi lịch.
- Chỉ tiêu chính dùng ba hạt tệ nhất ở mỗi lịch, có thể khác hạt. Đánh giá riêng mức lỗ tuyệt đối, trường hợp dừng hẳn và chi phí lấy tín hiệu. Trường hợp 5125 base chứng minh mức hụt nhỏ so với phẳng vẫn có thể đi kèm lỗ lớn.
- Bằng chứng phát triển có dấu vân tay nhằm phát hiện thay đổi cục bộ. Không có cơ chế chứng thực bên ngoài. Việc lập lại nghiệm độc lập bao gồm cả các điều khoản tối ưu ở nhánh chưa xảy ra. Sổ vận hành chỉ là mô hình giả định.

## Bài tự kiểm cho kỹ sư

1. Giả sử mỗi kỳ được lấy tín hiệu có phí, trả ba lần. Tại base, nếu dùng chênh trung bình so với luật lặp ngưỡng một triệu, mức phí hòa vốn mỗi lần cho cả nhóm là bao nhiêu? Kiểm tra độ chắc của kết luận.
2. Tại hạt 5109 shift, nếu nhầm lấy truy thu cuối làm toàn bộ điều chỉnh cuối, số lãi bị nâng bao nhiêu?
3. Giải thích tại sao chia quỹ thành hai khối không đủ bảo vệ khi tín hiệu sai hướng. Tìm con số minh họa từ split. Nếu muốn cho phép dồn từ kỳ 3 sang kỳ 2, cần thêm gì vào trạng thái?

Đối chiếu sau khi làm. Phí hòa vốn mô tả bằng 127.111,4/3 ≈ 42.370 đồng, khoảng chênh chứa 0 và phép so được chọn sau khi xem cây. Mốc quyết toán sai làm lãi tăng giả 1.971.970 − (−690.272) = 2.662.242 đồng. Split còn hụt trung bình 16,463 triệu ở ba hiệu tệ nhất trong đảo chiều. Khi dồn qua ranh giới, cần giữ trạng thái hóa đơn đã chuyển theo từng thẻ hoặc đại diện tương đương và tính ảnh hưởng đến khối tiếp. Không còn được cộng hai tối ưu độc lập.
