# P04 · Chừa bao nhiêu vốn dự phòng?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Trang thực hành](index.html) đối chiếu các lịch đã tính của [P04](../research/reserve_trial/PROTOCOL.md). Mở trực tiếp tệp HTML hoặc phục vụ năm tệp tĩnh cùng thư mục. Mọi phép so và bài tính ranh giới đều chạy trên máy người xem. Trang không nhận hồ sơ, không dùng thư viện ngoài, không gọi máy chủ và không lưu lựa chọn sau khi tải lại.

## Bắt đầu với kết quả đã kiểm

Mặc định trang đọc 1.000 danh mục đã chốt. Giữ cặp chính và chọn **Thử 0,30 đồng**. Khi trừ thêm 0,30 lần mức thiếu ở đuôi, hiệu điểm từ +106,14 còn −0,39 nghìn đồng. Đổi phí không làm thay đổi kết quả hai phép kiểm đã định trước. Xem [dữ liệu và biên bản](../reports/reserve/README.md). Để làm bài dưới đây, đổi nguồn sang 10 danh mục diễn tập.

## Bài thực hành trong năm phút

1. Chọn **10 danh mục diễn tập**, **Cặp chính** và **Đều ba thế giới**. Phương án Theo vùng có điểm cao hơn Đệm đều 103,51 nghìn trên mỗi danh mục nhưng thiếu ở đuôi cao hơn 349,84 nghìn. Mở bảng phân tích để giải thích chênh lệch điểm bằng thu ròng, phí và phần thiếu. Đừng trừ tổn thất kỳ vọng thêm lần nữa.
2. Bấm **So với đệm 5%**. Với cặp này, Theo vùng hy sinh điểm để giảm mức thiếu trong 5% lượt xấu nhất. Con số ở đuôi là trung bình của 10 mức đuôi riêng từng danh mục. Đổi thế giới chỉ thay phần kinh tế. Thử chọn **Không hành động** làm đối chứng và giải thích vì sao điểm bằng −3.300 dù không có khoản tăng mới.
3. Chọn **Danh mục 01**. Ở phần hiệu chỉnh, đặt **Theo vùng** và α = 5%. Hai mức đầu có 32 rồi 52 lần vượt trên 1.024 lượt. Mức hai trượt vì ngưỡng 37, nên không được nhảy qua nó. Thử α = 2% để thấy lịch lùi. Dùng Tab đến dãy, phím trái hoặc phải để xem từng cận. Home và End lần lượt tới mức đầu và phương án lùi. Lựa chọn xem cận không sửa lịch đã chốt.
4. Ở phần **Hai cổng**, thử 38 rồi 39 lần vượt, giữ bên còn lại ở 38. Một lần thay đổi đóng cổng điểm. Thử độ lệch chuẩn bằng 0 hoặc hiệu trung bình âm. Bài tính này độc lập với sổ diễn tập. Không suy ra kết quả xác nhận từ các ô minh họa.

Đơn vị tiền trên web là nghìn đồng cho 12 tháng. Mỗi danh mục có 3.000 hồ sơ tổng hợp và được chấm theo cùng nhiễu giữa các phương án. Trục dọc là điểm của thế giới đang chọn, trục ngang là mức thiếu vốn ở đuôi. Tám phương án cốt lõi luôn có trên biểu đồ. Các biến thể được thêm khi chọn, kể cả phương án không hành động. Điểm trùng nhau có thể che nhau, nên mở bảng đủ 15 phương án để xem số cụ thể. Độ dài hai thanh rủi ro trong mỗi hàng luôn dùng thang 0–100%. Tỷ lệ từ các lần thử phụ không thay thế biến cố ở cổng chính.

## Dựng và kiểm

Chạy ở gốc kho bằng Python 3.10 trở lên và Node có `node:test`. Bộ dựng chỉ cần thư viện chuẩn.

```sh
python -B -S -X utf8 -m reserve_view.build --approved-summary reports/reserve/evidence/summary.json --summary-sha256 8388e8c60439ee0d6ee81ac4119fd5a3a0b4410f1d79c49e68cb956df33ba04f --tail-sha256 acf167ddfe06e5e4a2da2087445be865a68ae9f3f509d056df36c21b35db0430
python -B -S -X utf8 -m reserve_view.publish
python -B -S -X utf8 -m unittest reserve_view.test_build -v
node --test reserve_view/test_model.cjs reserve_view/test_dom.cjs
```

Mặc định chỉ so byte UTF-8 LF. Sai dữ liệu hoặc tệp khác bản dựng trả mã 1. `--write` tạo lại `data.js` sau khi kiểm. Khi đã thêm bản xác nhận, cần truyền lại ba tham số bên dưới cho cả lệnh dựng và lệnh đối chiếu. Không ép lệnh diễn tập ghi đè bản đã thêm kết quả. Chỉ sao chép **index.html, app.css, data.js, model.js, app.js** sang thư mục ngang với các trang khác, chẳng hạn `docs/reserve/`. Liên kết trở về dùng `../`. Không cần sao chép sổ gốc.

### Nguồn và giới hạn

- [Bộ dựng](build.py) khóa dấu đuôi của mười sổ công khai và SHA-256 tệp tổng hợp theo [biên bản](../research/reserve_trial/DRY_RUN.md). Nó kiểm chuỗi bản ghi, dấu danh sách, 43 cận so với mục tiêu khả thi mỗi danh mục, 80 lần chọn theo tiền tố, lựa chọn lùi, 15 cách phân bổ, quy tắc tính điểm từng thế giới, thiếu toàn danh mục và vùng, phí, số đếm và số tổng hợp đưa lên trang. Ngưỡng đuôi trái dùng tổng tổ hợp nguyên. Bài tính trên web chỉ làm tròn khi hiển thị. Thông tin chuyển sang JS không chứa hạt, giao dịch, danh sách hồ sơ, hay đường dẫn máy.
- Bộ dựng không tái giải LP hoặc sinh lại nhiễu. Các cận và số đếm lấy từ sổ được ghim. Cần dùng bộ kiểm số học và quy trình kiểm nguồn gốc kèm trong [nghiên cứu](../research/reserve_trial/README.md) để thẩm định lại toàn bộ. Dấu tệp chỉ có ý nghĩa khi giữ bản ghim đáng tin cậy riêng.
- Các kiểm thử mô phỏng DOM kiểm kết nối nút, phím, lỗi và nội dung động. Chúng không đo bố cục thật. Khi nghiệm thu bằng trình duyệt, kiểm độ rộng điện thoại 360 px và máy tính 1.280 px. Kiểm riêng biểu đồ, cách cuộn bảng bằng bàn phím, đổi nguồn và cặp, phép thử 38/39, đổi mức hiệu chỉnh, tiêu điểm trên dãy và trang khi thiếu `data.js`.

## Cách dựng lại từ bản đã duyệt

Sử dụng duy nhất JSON tổng hợp từ `statistics.outputs` của RDL106/v1 và hai dấu do người phê duyệt giao riêng. Không nạp chuỗi bản ghi, hạt, tệp nén, đường dẫn thư mục lô hoặc số liệu tạm. Tệp cần là JSON chuẩn của giao thức có một LF cuối, chứa phiên bản, ghi chú mô phỏng, manifest ở chế độ `trial` có đúng 1.000 danh mục, `tail_sha256`, `gates`, `primary`, `methods` đủ 15 nhánh, `paired` và `fallback_counts`.

```sh
python -B -S -X utf8 -m reserve_view.build --write --approved-summary "<tệp JSON đã duyệt>" --summary-sha256 "<SHA-256 của tệp có LF>" --tail-sha256 "<dấu cuối chuỗi đã duyệt>"
```

Bỏ `--write` để so lại. Bộ dựng tái kiểm quan hệ giữa các trung bình, sai số chuẩn, hai đuôi nhị thức, cận trên một phía, thứ tự mở cổng và điều kiện cận dưới kiểm t. Chỉ các trường tổng hợp được phép mới đi vào trang. Người vận hành chịu trách nhiệm xác minh thẩm quyền cung cấp dấu và kết quả kiểm từng danh mục. Không thể tự xác minh các bước đó chỉ từ tệp tổng hợp.

Khi có bản đã duyệt, vùng so sánh mặc định dùng **1.000 danh mục đã duyệt**. Các mục diễn tập vẫn là 10 danh mục cũ, tách riêng khỏi kết luận chính. Phần thử ngưỡng chỉ là bài tính giả định trong cả hai chế độ. Trạng thái không mở hoặc không qua cổng kinh tế không được thay bằng cách xếp hạng theo điểm chẩn đoán.

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận
