# C24 · Nếu cùng một bên mua chậm trả, ai được lợi?

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

Hai cách chấm cho hai kết luận khác nhau. Ở hạt 74123, phương án phòng ngừa nâng mức điểm thấp nhất thêm **28 nghìn đồng**. Nếu bên mua số 2 chậm 30 ngày trong cả hai danh mục, chính phương án đó lại **mất thêm 602 nghìn đồng** so với tối ưu danh nghĩa.

Đây là phép kiểm bổ sung sau khi xem [kết quả ban đầu](README.md). [Giao thức](PROTOCOL.md) chọn chênh lệch giữa hai điểm thấp nhất làm thước đo chính. Giữ nguyên chỉ tiêu, đối chứng và kết luận **STOP**.

## Tự tính trước khi chạy mã

Lấy hai danh sách ở ngân sách 24 đơn vị, tương ứng 240 triệu đồng. Một đơn vị vốn bằng 10 triệu đồng. Các cột điểm và chênh lệch tính bằng nghìn đồng cho toàn danh mục.

- **Danh nghĩa** chọn các hóa đơn `3 8 10 14 19 23`. Điểm khi đúng hạn là 4335.
- **Phòng ngừa** chọn `6 10 14 17 19 23`. Điểm khi đúng hạn là 4273.

Nếu cùng bên mua j trễ 30 ngày, trừ 3 × 30 = 90 nghìn đồng trên mỗi đơn vị vốn đã cấp cho j. Giữ nguyên tất cả hóa đơn và cho ba bên còn lại thanh toán đúng hạn.

| Bên trễ | Vốn ở j, danh nghĩa | Vốn ở j, phòng ngừa | Điểm danh nghĩa khi trễ | Điểm phòng ngừa khi trễ | Chênh lệch |
|---:|---:|---:|---:|---:|---:|
| 0 | 5 | 0 | 3885 | 4273 | +388 |
| 1 | 10 | 9 | 3435 | 3463 | +28 |
| 2 | 3 | 9 | 4065 | 3463 | −602 |
| 3 | 6 | 6 | 3795 | 3733 | −62 |

Đọc **dọc** từng cột điểm rồi lấy hai giá trị thấp nhất để so. Danh mục danh nghĩa chạm đáy 3435 ở bên 1. Danh mục phòng ngừa chạm đáy 3463 ở cả bên 1 lẫn bên 2. Hiệu 3463 − 3435 = 28.

Đọc **ngang** dòng bên 2 để giữ cùng danh tính người mua. Phương án phòng ngừa hy sinh 62 điểm khi đúng hạn và tăng vốn ở bên này từ 3 lên 9. Khi họ trễ, chênh lệch là −62 − 90 × (9 − 3) = −602. Đây là mức kém hơn tương đối, cả hai điểm khi trễ vẫn dương.

## 64 bộ hóa đơn, mỗi bộ giữ lần lượt một trong bốn danh tính

Với cùng bên trễ, có 39 chênh lệch dương, 136 bằng 0 và 81 âm. Khoảng chênh từ −809 đến +522 nghìn đồng.

Trong 30 lượt cải thiện điểm xấu nhất, 30 lượt có ít nhất một bên mua mà nếu chính họ trễ thì phương án phòng ngừa kém hơn.

Có 256 phép so có điều kiện dùng lại 64 bộ. Một bên có thể không có hóa đơn được chọn trong một hoặc cả hai danh mục. Không coi 256 phép so là mẫu độc lập, không gán xác suất trễ bằng nhau và không suy ra lợi ích kỳ vọng. Phép thử chỉ cho thấy nâng mức sàn không bảo đảm thắng ở từng tình huống.

## Kiểm lại độc lập

Từ thư mục gốc, chạy trên Python 3.10 trở lên với thư viện chuẩn.

```sh
python -B -I -S -X utf8 atlas/invoices/oracle.py --check
python -B -I -S -X utf8 atlas/invoices/oracle.py --check --json
```

Trên Windows đã cài bộ nhúng, thay `python` bằng `.\.local\win313\python.exe`. Lệnh đầu in bảng và kết luận. Lệnh sau in JSON gồm dấu SHA-256 sau chuẩn hóa xuống dòng LF, thống kê từng đối chứng và phần `post_hoc` tách riêng. Cả hai chỉ đọc tệp cạnh chương trình, không tạo tệp kết quả mới. Mã thoát 0 xác nhận phép đối chiếu đạt. Chữ `STOP` nghĩa là tiêu chí nghiên cứu tiếp chưa đạt.

[Bộ kiểm](oracle.py) được viết riêng trong cùng nhóm dự án, có đọc mã gốc khi phản biện. Nó không nhập `study.py` hay `check.py`. Nó kiểm dấu văn bản đăng ký, sinh lại dữ liệu và tính toàn bộ quyết định trước khi mở [sổ CSV](outputs.csv).

1. Tách bốn bên mua thành hai cặp. Với sáu nhà cung cấp mỗi nửa, duyệt đủ 3⁶ = 729 lựa chọn. Loại phần vượt trần từng bên. Hai nửa không có người mua hay nhà cung cấp chung nên loại sớm như vậy vẫn giữ mọi nghiệm hợp lệ.
2. Ghép tất cả cặp còn khả thi rồi chấm trực tiếp bốn tình huống một bên trễ. So nghiệm theo đúng thứ tự phá hòa đã đăng ký. Phương pháp này tránh dùng bảng quy hoạch động và phép quét trần của bộ giải gốc. Với tham lam, nhân chéo số nguyên để so điểm trên vốn và giữ mã nhỏ hơn khi bằng nhau.
3. Cộng lại điểm trên từng hóa đơn theo tất cả tổ hợp bên trễ. Đối chiếu cả dãy mã và từng trường còn lại của 576 dòng theo bộ ba hạt, ngân sách, chính sách. Từ chối dòng thiếu, lặp, sai khóa hay sai giá trị. Trong bộ nhớ, thử bỏ một dòng, lặp một dòng và đổi lần lượt 15 trường ở dòng đầu, tổng cộng 17 bản lỗi. Đảo thứ tự dòng vẫn phải khớp.
4. Tính lại bốn dòng bảng trên từ từng hóa đơn, so với công thức theo vốn và so trực tiếp bảng cùng hai câu thống kê với tài liệu này. Phép thử bổ sung không tham gia quyết định dừng.

Đây là kiểm chéo nội bộ mô hình rời rạc và sổ đã công bố. Nó không chứng minh thời điểm đăng ký trên dịch vụ bên ngoài hay tính phù hợp của giả định chi phí với doanh nghiệp thật.
