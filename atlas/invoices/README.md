# C24 · Khi nào nên đổi danh sách hóa đơn?

**Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận**

**Dừng theo [điều kiện đã đăng ký](https://github.com/GauDenAQ/retail-decision-lab/commit/208d5374eeabe4b3964f1373202effece5f9768c).** Khi một bên mua chậm 30 ngày ở ngân sách 240 triệu đồng, phương án phòng ngừa tăng bình quân 38.750 đồng trên kịch bản bất lợi nhất của mỗi danh mục. Có 30 lần tăng và 34 lần hòa so với tối ưu danh nghĩa, thiếu hai lần tăng để qua ngưỡng. Chọn tham lam làm đối chứng sẽ cho 48 lần tăng. Thay đối chứng sau khi xem số sẽ đổi ấn tượng về chất lượng.

[Giả định và nguồn](PROTOCOL.md) · [Mã tính](study.py) · [Thử nghiệm vét cạn](check.py) · [576 dòng kết quả](outputs.csv) · [Kiểm độc lập trên toàn lô](AUDIT.md)

## Thử phản biện với seed 74123

So hai danh mục cùng 6 nhà cung cấp và cùng 24 đơn vị vốn. Mỗi dòng bên dưới là số nghìn đồng mô phỏng, trừ cột số đơn vị vốn.

| Cách chọn | Vốn theo bên mua | Đúng hạn | Một bên trễ 30 ngày | Hai bên trễ 30 ngày |
|---|---|---:|---:|---:|
| Tối ưu danh nghĩa | 5, 10, 3, 6 | 4.335 | 3.435 | 2.895 |
| Phòng ngừa | 0, 9, 9, 6 | 4.273 | 3.463 | 2.653 |
| Chênh lệch | | −62 | +28 | −242 |

Giảm mức cao nhất từ 10 xuống 9 tiết kiệm 90 nghìn đồng khi đúng một bên trễ. Hai mức lớn nhất cộng lại tăng từ 16 lên 18. Phần tổn thất tăng 180 cộng với 62 đã bỏ ở điểm danh nghĩa giải thích đủ 242. Người kiểm tra nên hỏi thêm bên nào trễ cùng nhau. Điểm thấp nhất của mỗi danh mục có thể đến từ **các bên mua khác nhau**. Muốn dự báo diễn biến chung phải đặt cùng cú sốc lên cùng danh tính rồi ước lượng xác suất riêng.

Nếu cùng bên mua số 2 trễ 30 ngày trong cả hai danh mục, phương án phòng ngừa kém 602 nghìn đồng. [Tự tính từng bên và kiểm cả 64 bộ hóa đơn](AUDIT.md) để phân biệt chênh hai điểm thấp nhất với chênh trên cùng một cú sốc. Phân tích bổ sung này không thay đổi điều kiện dừng.

## Kết quả ghép cặp

Mỗi dòng có 64 bộ hóa đơn. Ba ngân sách dùng lại các bộ này. Δ là phòng ngừa trừ tối ưu danh nghĩa, đơn vị nghìn đồng mỗi lượt. Cột tỷ lệ tính phần tổng điểm đúng hạn mất đi. Bốn cột Δ giữ nguyên danh mục đã chọn. Mỗi cú sốc lấy trường hợp bất lợi nhất trong các bên mua.

| Vốn (triệu đồng) | Mất danh nghĩa | Δ một bên 10 ngày | Δ một bên 30 ngày | Δ một bên 60 ngày | Δ hai bên 30 ngày | Thắng / hòa / thua ở 30 ngày, một bên |
|---:|---:|---:|---:|---:|---:|---:|
| 160 | 1,95% | −13,39 | +62,55 | +176,45 | +73,80 | 28 / 36 / 0 |
| 240 | 1,46% | −22,19 | +38,75 | +130,16 | +69,69 | 30 / 34 / 0 |
| 320 | 0,32% | −6,22 | +8,78 | +31,28 | +14,41 | 13 / 51 / 0 |

- Với 240 triệu đồng, Δ một bên trễ 30 ngày chạy từ 0 đến 293. Δ hai bên trễ trải từ −242 đến +473, hai lần giảm. Lúc đúng hạn, điểm bình quân giảm 52,65625 nghìn đồng. Số nhà cung cấp trung bình giảm từ 5,53125 xuống 5,421875. Sáu lượt thêm nhà cung cấp, 47 giữ số lượng, 11 giảm.
- **Ngưỡng mô tả sau thí nghiệm.** Ở mức 240 triệu đồng, tổng điểm danh nghĩa bỏ ra trên 64 lượt là 3.370 nghìn đồng. Tổng mức cấp cao nhất mỗi lượt giảm 65 đơn vị. Với cùng một độ trễ d và mỗi lần đều trễ ở bên có số vốn cao nhất, tổng chênh lệch bằng 195d − 3.370. Hai phương án đảo hạng giữa ngày 17 và 18. Nếu không biết phân phối độ trễ, không thể coi con số này là chính sách triển khai.
- Ba tỷ lệ mất đều dưới 5% và ba Δ trung bình hai bên trễ đều dương. Quy tắc về số lượt thắng vẫn không đạt. Không dùng lại 64 mẫu để xác nhận một đề xuất sửa đổi.

## Vì sao lời giải đúng trên mô hình này?

Với một bên mua, liệt kê ba lựa chọn cho mỗi nhà cung cấp (bỏ qua hoặc lấy một trong hai hóa đơn), nên mỗi bên có 27 tổ hợp. Tại từng mức vốn giữ tổng danh nghĩa cao nhất rồi chọn dãy mã nhỏ nhất khi hòa. Ghép bốn bảng bằng quy hoạch động theo tổng vốn đã dùng. Các nhóm nhà cung cấp rời nhau nên một lựa chọn có điểm kém ở cùng mức vốn không thể giúp các nhóm sau. Trọng số đều dương nên khi hòa vốn không có dãy nào là tiền tố thực sự của dãy kia.

Gọi M là số vốn lớn nhất theo bên mua của một nghiệm phòng ngừa tối ưu. Khi áp trần M, nghiệm tối ưu danh nghĩa của bài con có điểm danh nghĩa ít nhất bằng nghiệm đó và phạt không cao hơn. Thử đủ M từ 0 đến 10 rồi chấm theo mức vốn thực tế lớn nhất sẽ tìm thấy tối ưu. Cách phá hòa theo [đăng ký](PROTOCOL.md) được bảo toàn vì tại M nghiệm thay thế cũng phải đạt cả điểm xấu nhất và điểm danh nghĩa tối ưu. Thuật toán này phụ thuộc vốn rời rạc, nhóm độc lập và đúng một bên bị chậm. Không suy ra nó tối ưu khi có hai bên trễ.

Với K bên mua, S nhà cung cấp mỗi bên, ngân sách W và trần H theo đơn vị nguyên, số phép duyệt tổ hợp cục bộ là K × 3^S. Ghép bảng tốn O(KWH²) phép so trạng thái, chưa tính chi phí sao chép dãy mã. Không dùng liệt kê cục bộ với S lớn. Bài toán mạng có nhà cung cấp dùng chung cần ràng buộc liên nhóm.

## Tự kiểm trong thư mục gốc của kho

```sh
python -B -I -S -X utf8 atlas/invoices/study.py --check
python -B -I -S -X utf8 atlas/invoices/check.py -v
python -B -I -S -X utf8 atlas/invoices/oracle.py --check
```

Không cần thư viện ngoài. Lệnh đầu so lại nội dung CSV, in cho mỗi đại lượng mức chênh trung bình, nhỏ nhất, lớn nhất và số lần tăng, bằng, giảm. Với số nhà cung cấp, tăng chỉ mang ý nghĩa đếm. Dòng cuối `STOP` là kết luận kinh doanh giả lập. Nếu sai bản lưu, chương trình dừng với mã lỗi. Lệnh thứ hai thử cả 3^12 lựa chọn ở seed 74123, 18 ca thu nhỏ, trường hợp hòa, thiếu vốn, trùng bên bán, quá hạn mức và tính lại mọi kịch bản theo từng tổ hợp bên mua.

Lệnh thứ ba dùng [bộ kiểm riêng](oracle.py) để dựng lại 576 danh sách, so từng trường, thử 17 bản ghi lỗi trong bộ nhớ và kiểm ví dụ giữ nguyên bên trễ. Bộ kiểm chỉ dùng các tệp cạnh nó.

Trong CSV, `ids` là dãy mã hóa đơn từ 0 đến 23, `b0` đến `b3` là vốn theo bên mua. Trường `nominal` là điểm khi đúng hạn, `late10`, `late30`, `late60` chấm một bên trễ, `two30` chấm hai bên. `robust` là phòng ngừa, `nominal` trong cột policy là tối ưu danh nghĩa, `greedy` là tham lam. Không suy rộng đến hiệu quả tài trợ ngoài mô hình.
