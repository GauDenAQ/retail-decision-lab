# Kiểm quyết định P01 giữa các nền tảng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đây là **kiểm tra hậu nghiệm** trên 15 ca công khai, tách khỏi mọi kiểm thử gốc. Nó không thay thế phép phát lại chính xác, không đổi kho chứng thư cũ, không mở hoặc cho phép nhập mẫu xác nhận. Ba hạt phát triển 17, 42, 59 xuất hiện lặp lại ở năm cỡ lồng nhau. Không coi các ca là mẫu độc lập.

Chạy tại gốc kho với Python trong môi trường dự án.

```sh
python -B -X utf8 -m unittest quality.scale_equivalence.test_equivalence -v
python -B -X utf8 -m quality.scale_equivalence
```

Lệnh thứ hai in một JSON duy nhất. Máy kiểm tra cần quyền tạo thư mục tạm trong gói này cho các sổ phát lại. Một luồng tính toán. Không gửi dữ liệu hoặc tải mô hình. Để kiểm tra bản dấu đầu vào bổ sung trên Windows tham chiếu có thể chạy `python -B -X utf8 -m quality.scale_equivalence.capture`. Tùy chọn khởi tạo một lần từ máy gốc không ghi đè tệp. Dấu SHA-256 LF mong đợi đã ghi cứng trong `check.py`.

- `EXACT` và mã 0 khi mọi trường hồ sơ RDL126 hoặc đầu chuỗi RDL134 và các dấu khối khớp trên cả 15 ca. Không yêu cầu thời gian thực thi hoặc byte gzip mới trùng lịch sử.
- `EQUIVALENT_DECISIONS` và mã 0 khi quyết định, tick và cận đều khớp tuyệt đối, mọi khác biệt được khoanh vùng bên dưới. Cần công bố riêng trạng thái này, cùng báo cáo sai khác. Không quy thành đạt tiêu chí phát lại nguyên bản.
- `DIFFERENT` hoặc `ERROR` và mã khác 0 khi sai lệch ngoài phạm vi, thiếu bằng chứng, lỗi nguồn hoặc thất bại kiểm toán. Khác biệt ở bất kỳ số nguyên nào cũng không được bù trừ.

## Quy trình

1. Kiểm dấu LF của kê khai, mã P01, dữ liệu, báo cáo RDL132 và RDL139, hồ sơ gốc và chuỗi nén của sáu ca lớn, trước và sau lượt chạy. Không trộn mốc 20.000 và 50.000 của RDL134 với 1.000, 5.000 và 10.000 của RDL126. Chứng cứ về thời gian gốc chỉ được đọc và kiểm định dạng. Không dùng thời gian làm tiêu chí đồng nhất lịch.
2. Dựng từng khối ở máy hiện hành từ `projects/P01/stream.py` và phép liệt kê độc lập `quality/stream_scale_review/offers.py`. Hai cách dùng cùng bộ sinh hồ sơ. Yêu cầu khớp từng byte tại chỗ, gồm thứ tự đề xuất, kiểu dữ liệu, kích thước và tất cả mảng quan sát. Không dùng kết quả ẩn để chọn.
3. Với sáu ca lớn, dựng sổ mới trong thư mục tạm bằng pipeline gốc. Đối chiếu lại mỗi liên kết dấu, kiểm số học tác giả trên sổ mới rồi kiểm RDL139 độc lập trên các hàng ấy. Theo dõi mã trả về, số lời gọi, số biến ít nhất và các lần tìm giá dừng bất thường so với dấu vết gốc. Ghi cả hai đầu sổ. Chỉ dấu của dữ liệu quan sát được so riêng. Mọi trường khác trong các hàng đều tham gia phép so.
4. Với chín ca nhỏ, kiểm chứng thư cũ và hiện hành bằng bộ kiểm tác giả. Cả ba lần đọc bị giới hạn vào phần quan sát. Dựng lịch với `trial.run`, so JSON dòng ứng với điều kiện gốc và kiểm RDL132 trên hồ sơ vừa dựng, gồm tái giải v0. Dấu hai dòng này tính trên UTF-8 không kèm xuống dòng. RDL126 không lưu dấu đầy đủ mảng quan sát và trạng thái gọi bộ giải trong từng dòng. Lớp bổ sung ở đây không thể biến dữ liệu tái dựng sau này thành chứng cứ tại thời điểm phát sinh.
5. Đối chiếu đúng kiểu và giá trị của mọi trường cấu trúc, chỉ số chọn theo thứ tự, giá nguyên, đích tài nguyên, hạn tiền và mức dùng, cận, lịch thắng, khoảng mở, tick, vi phạm tiền tố và kết quả kiểm độc lập của từng ca. Bao gồm cả cận thư giãn chỉ còn ràng buộc tiền từ RDL132 và RDL139. Không hạ ngưỡng để cứu một lần chạy khác.

## Phân biệt dấu đầu vào và giá trị quyết định

`windows.json` là **dấu bổ sung dựng sau** trên máy Windows gốc. Tệp không chứa từng hồ sơ. Với 21 khối RDL134, dấu đầy đủ của dữ liệu Windows phải khớp dấu lưu trong sổ lịch sử. Với 57 khối RDL126 chỉ có thể so với dấu dựng bổ sung. Một bit thay đổi trong một phần tử dấu phẩy động đủ đổi dấu RDL139. Không suy từ đó rằng lựa chọn đổi hoặc riêng BLAS là nguyên nhân.

- Kiểu, hình dạng, dữ kiện vô hướng và mọi mảng ngoài `risk, base, response, value` phải trùng theo SHA-256. Kiểm nguyên giá cam kết từng cạnh và cả hai số nguyên làm tròn xuống, lên của **mọi** giá trị cạnh, kể cả cạnh không chọn. Một tick bằng 10⁻⁶ đồng. Mọi thay đổi dấu của `value` chỉ được ghi nhận nếu cặp tick còn trùng tuyệt đối.
- Ba mảng xác suất giữ trong [0, 1]. Tính số thứ tự ô trên bốn lưới dịch sẵn 0, 1/4, 1/2, 3/4 bước. Ít nhất một lưới phải khớp cả mảng theo từng phần tử, tức sai khác tuyệt đối nhỏ hơn 2⁻³². Đây là kiểm cận qua dấu cả mảng. Không suy ra số phần tử đổi hoặc độ lệch thật từng phần tử từ một dấu khác. Không chấp nhận đổi dấu toàn khối mà không nhận diện được mảng thay đổi.
- `float_changes` lưu đường dẫn, hai giá trị thực, chênh lệch tuyệt đối và khoảng cách theo số bước binary64 (ULP, gộp ±0). Chỉ cho phép các đại lượng phụ sau khi phán xét tương đương. Tổng v0, giá trị cột LP, mục tiêu khối và phần dư thực phải đồng thời lệch tối đa 8 ULP và 10⁻⁷ nghìn đồng. Giá thô v0 hoặc giá khối phải đồng thời lệch tối đa 64 ULP và 10⁻¹² theo đơn vị của chính giá, vẫn làm tròn ra đúng giá nguyên cũ. Đây là ngưỡng chẩn đoán riêng, không phải quy định trong thử nghiệm gốc. Giá ba kênh ghi nghìn đồng mỗi liên hệ. Giá ngân sách là tỷ số. Các trường ngoài danh sách phải trùng.

## Bằng chứng đã chạy

[Windows tham chiếu](windows-report.json) dùng CPython 3.10.7, NumPy 2.2.6 và SciPy 1.15.3. Cả 15 hồ sơ và 78 dấu khối đều khớp, mã 0. Sáu kiểm thử đơn vị đều qua, gồm cố tình thay lựa chọn, số tick, giá nguyên, đích, dấu, trường cấu trúc và kiểu dữ liệu. Kết luận trên Windows không dự đoán kết quả máy khác. Khi kiểm Linux hãy giữ cả JSON của lệnh thất bại để xác định phần nào đã chạy. Trường hợp từ chối sớm có thể chưa đến bước giải hoặc chưa đủ dữ kiện để kết luận về từng lịch. Không tái tạo dấu Windows từ máy đang cần đối chiếu.

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận
