# C17 · Khi nào nên để một khoản thu chờ đối soát?

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

Đây là bộ thử ghép một đơn với một khoản thu, tách khỏi [đề cương thực nghiệm A](../VIETINBANK.md). Không tự động ghi nhận doanh thu, chuyển tiền hoặc xử lý giao dịch. Ví dụ chỉ có một cửa hàng giả định. Các mã đơn và mã khoản thu phải duy nhất trong từng luồng.

## Thử từ thư mục gốc của kho

```sh
python -B -I -S -X utf8 atlas/receipts/match.py --minute 15
python -B -I -S -X utf8 atlas/receipts/match.py --minute 30
python -B -I -S -X utf8 atlas/receipts/match.py --minute 30 --margin 11
python -B -I -S -X utf8 atlas/receipts/check.py
```

Hai đơn A và B cùng 80.000 đồng phát sinh phút 1. Đơn C là 125.000 đồng. P thiếu mã, Q có mã A phát sinh phút 8 nhưng đến phút 22 mới nhận được. R có mã C. Kết quả theo ảnh chụp dữ liệu từng thời điểm như sau.

| Phút chốt | Biên chấp nhận | Điểm tối ưu | Cặp được gợi ý | Chờ rà soát |
|---:|---:|---:|---|---|
| 15 | 2 | 54 | C–R | A, B và P |
| 30 | 2 | 95 | A–Q, B–P, C–R | Không |
| 30 | 11 | 95 | A–Q, C–R | B và P |

Tại phút 15, điểm tối ưu 54 bao gồm 11 điểm từ P. Có hai cách ghép P tốt như nhau, nên hệ thống chỉ trả về cặp C–R có điểm 43. Điểm tối ưu của bài toán không phải tổng điểm các gợi ý. Ở phút 30, bỏ B–P làm giảm đúng 11 điểm. Khi biên là 11, nghiệm bỏ B–P vẫn được chấp nhận. Số thứ ba trong từng gợi ý là **mức giảm điểm khi cấm riêng cặp ấy**, có thể khác điểm của cạnh.

## Quy tắc và chứng minh

- [Mã tính](match.py) chỉ đọc bản ghi đã nhận ở phút chốt. Cùng mã và cùng nội dung tính một lần, xung đột nội dung báo lỗi. Không ghép khác cửa hàng, loại tiền hay số tiền. Chỉ xét khoản dương phát sinh từ 0 đến 15 phút sau đơn. Bản ghi có cờ cần kiểm thủ công bị loại khỏi lựa chọn. Đơn có tham chiếu lặp hoặc mâu thuẫn bị giữ lại.
- Điểm bằng 16 trừ số phút cách nhau, cộng 32 nếu có đúng mã. Bỏ ngỏ được 0 điểm. Đây là trọng số giảng dạy. Điểm và biên không cung cấp xác suất ghép đúng.
- Xét lần lượt đơn, nhớ tập khoản thu đã dùng, thử bỏ ngỏ hoặc chọn một khoản thu mới. Mọi phép ghép hợp lệ nằm trong đúng một nhánh ở mỗi bước. Gọi V là tối ưu. Với cạnh e trong một nghiệm tối ưu, giải lại khi cấm e, được U. Mọi nghiệm đạt ít nhất V − biên buộc dùng e khi và chỉ khi V − U lớn hơn biên. Cạnh không có ở nghiệm được chọn đã có một phản ví dụ ngay. Do đó cách phá hòa trong nội bộ không ảnh hưởng tập gợi ý.
- Với n đơn và m khoản thu, mỗi lần giải có tối đa (n+1) × 2^m trạng thái và m+1 lựa chọn mỗi trạng thái. Cần tối đa 1 + min(n,m) lần giải, chưa tính sao chép dãy mã. Giới hạn 10 bản ghi phân biệt mỗi phía. Khi tăng cỡ phải đo phương pháp ghép chi phí nhỏ nhất cho đồ thị thưa.

## Phạm vi đã kiểm

[Bộ kiểm độc lập](check.py) liệt kê các phép ghép từng phần trên đủ 19.683 ma trận 3 × 3 với các trọng số 0, 1, 3. Bổ sung ma trận 6 × 6 và trường hợp biên. Tổng 59.169 phép đối chiếu, ngoài các ca về thời gian nhận, đơn vị tiền, trùng mã và dữ liệu không hợp lệ.

Chưa xử lý trả góp, hoàn tiền, ngoại tệ quy đổi hay người duyệt thực tế. Phải đánh dấu các khoản tách, gộp và sự kiện cần kiểm thủ công từ đầu vào. Một khoản thiếu mã có thể khớp nhầm một đơn hợp lệ duy nhất dù điểm rất cao. Các ảnh chụp độc lập chưa tạo thành hệ thống lưu lịch sử. Chưa đo tỷ lệ sai trên giao dịch thực, chưa chạy thử nghiệm theo tuần trong đề cương A.
