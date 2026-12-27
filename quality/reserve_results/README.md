# P04 · Kiểm lại kết quả từ năm tệp công khai

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Cả hai cổng đã đăng ký đều đạt.** So với cách siết vốn đồng đều (`scalar`), cách dùng kỳ vọng có điều kiện (`conditional`) tăng điểm kinh tế trung bình **106,14 nghìn đồng** mỗi danh mục. Nhưng trong 679 danh mục có điểm tăng, **619** có mức thiếu vốn ở đuôi 5% cao hơn trong phép đo phụ. Đạt ngưỡng rủi ro riêng cho từng phương án chưa chứng minh hai phương án có cùng rủi ro.

Đơn vị tiền trong toàn bài là **nghìn đồng cho một danh mục 3.000 hồ sơ trong 12 tháng**. Mọi hiệu đều lấy `conditional − scalar`. Hạt là đơn vị ghép cặp. Ba thế giới kinh tế và 2.048 lượt chẩn đoán trong mỗi danh mục không làm tăng cỡ mẫu suy luận lên quá 1.000.

## Chạy trong chưa đầy một lần mô phỏng danh mục

Từ gốc kho với Python 3.10, chỉ cần thư viện chuẩn. Lệnh đầu hiện kết luận, lệnh thứ hai in JSON gồm sai số chuẩn cho từng hiệu, nhóm lùi và bảng độ nhạy.

```powershell
python -B -S -m quality.reserve_results --check
python -B -S -m quality.reserve_results --check --json
python -B -S -m unittest quality.reserve_results.test_results
```

Lệnh chỉ đọc, không nhận danh sách hạt hay đường dẫn thay thế. Mã 0 nghĩa là hồ sơ công bố khớp với phép tính lại. Lỗi đọc, sai dấu hay lệch kết quả trả mã 1. Cờ `verified` xác nhận phạm vi kiểm tệp. Kết quả khoa học nằm riêng trong `gates`. Phần `post_hoc` được tính **sau khi** đối chiếu xong toàn bộ báo cáo đã đăng ký.

## Hai cổng theo [giao thức đã khóa](../../research/reserve_trial/PROTOCOL.md)

Mỗi danh mục đóng góp đúng một biến cố mới cho mỗi phương án. Trên cùng một lượt nhiễu bao, biến cố xảy ra nếu có ít nhất một vị trí vùng nóng làm mức thiếu vượt 10⁻⁷. Điều kiện là cả hai đuôi trái nhị thức tại xác suất 5% đều ≤ 0,05. Với 1.000 danh mục, mỗi bên được tối đa 38 biến cố.

| Phương án | Biến cố | p một phía | Cận trên một phía 95% |
|---|---:|---:|---:|
| Siết đồng đều | 28 | 0,000391714 | 3,818887% |
| Có điều kiện | 33 | 0,005920605 | 4,387862% |

Có 965 cặp không bên nào vượt, 26 cặp cả hai vượt, 7 cặp chỉ bên có điều kiện vượt và 2 cặp chỉ bên đồng đều vượt. Phép kiểm này hỏi mỗi bên có nằm dưới ngưỡng 5% hay không. Nó không kiểm định chênh lệch 33 so với 28.

Sau khi cổng rủi ro mở, dùng ba thế giới `base`, `shift` và `reversal` với trọng số bằng nhau. Từ [sổ điểm](../../reports/reserve/evidence/scores.csv), tính lại phí bằng 0,02 × (165.000 − vốn kế hoạch). Điểm mỗi thế giới bằng thu ròng sau tổn thất kỳ vọng trừ phí và trừ mức thiếu. Trừ thêm cột `el_k` sẽ tính hai lần tổn thất. Tính hiệu trong từng thế giới trước khi lấy trung bình theo hạt.

| Thành phần | Hiệu trung bình | Đóng góp vào điểm |
|---|---:|---:|
| Thu ròng sau tổn thất kỳ vọng | +89,793809 | +89,793809 |
| Phí vốn chừa | −16,432167 | +16,432167 |
| Thiếu vốn khi chấm kinh tế | +0,087036 | −0,087036 |
| **Tổng điểm** | | **+106,138939** |

Cận dưới t ghép cặp một phía 95% bằng **88,584726** với 999 bậc tự do, SE 10,662307 và p ≈ 1,2664 × 10⁻²². Đây là phép kiểm xấp xỉ. Có **679 thắng, 0 hòa, 321 thua** theo ngưỡng 10⁻⁸. Trung vị +77,752676 và phân vị 10% −207,990976 cho thấy vẫn có danh mục thua đáng kể. Bỏ 10 hiệu lớn nhất theo trị tuyệt đối cho trung bình +117,167666 theo phân tích phụ đã định trước.

**Thử kiểm tay vị trí 260** trong CSV, hạt `1785909726`. Đây là cặp duy nhất có mức thiếu dương trong ba thế giới kinh tế của hai phương án chính. Bên có điều kiện thiếu 261,108208 ở `shift`, thua riêng thế giới này 68,922082. Trên cả ba thế giới, hiệu điểm là 163,442985 + 14,494796 − 261,108208/3 ≈ **+90,901712**. Các số đã làm tròn.

## Hậu kiểm riêng về đuôi thiếu vốn

Trên 2.048 lượt chẩn đoán của từng danh mục, `aux_union` là tần suất có thiếu theo luật bao. ES95 là trung bình 5% mức thiếu lớn nhất, tính 102 khoản lớn nhất cộng 0,4 lần khoản thứ 103 rồi chia 102,4. Báo cáo lấy trung bình ES95 **theo danh mục**, không gộp tất cả lượt để lấy một phân vị chung. Chỉ số này dùng luồng nhiễu riêng, nên khác mức thiếu đã trừ trong điểm kinh tế và biến cố duy nhất của cổng 1.

| Chỉ tiêu phụ | Đồng đều | Có điều kiện | Số cặp tăng | Trong 679 cặp thắng |
|---|---:|---:|---:|---:|
| Tần suất thiếu | 2,7766% | 3,3131% | 778 | 577 |
| ES95 | 853,0666 | 1.208,1486 | 832 | 619 |

Trong nhóm thắng, 571 cặp tăng đồng thời tần suất thiếu và số tiền thiếu trung bình trên các lượt phụ. Mức thiếu trung bình phụ tăng 17,757194 và ES95 tăng 355,082047. Cả hai chỉ tiêu tăng ở 619 cặp thắng khi xét riêng từng chỉ tiêu.

### Giá quy đổi nào làm đổi dấu lợi ích?

Giữ nguyên danh sách, đặt thêm phí λ cho mỗi đơn vị ES95 phụ, tính theo từng cặp trước khi lấy trung bình. Hiệu sau phí là Δđiểm − λ × ΔES95. Giá hòa vốn trung bình quan sát là 106,138939 / 355,082047 ≈ **0,29891384**. Đây là tỷ số hai trung bình trên mẫu này. λ là hệ số giả định dùng để khảo sát mức đánh đổi, không phải xác suất, giá thị trường hay mức phí khuyến nghị.

| λ | Hiệu sau phí | SE ghép cặp | Số cặp thắng |
|---:|---:|---:|---:|
| 0 | +106,14 | 10,66 | 679 |
| 0,20 | +35,12 | 8,93 | 583 |
| 0,25 | +17,37 | 8,57 | 547 |
| 0,30 | **−0,39** | **8,25** | **519** |
| 0,40 | −35,89 | 7,74 | 438 |

Ở 0,30, số cặp thắng vẫn quá nửa và trung vị +8,37, nhưng các khoản thua đủ lớn để kéo trung bình xuống dưới 0. Độ lớn 0,39 nhỏ so với SE 8,25. Đây chỉ là dấu của trung bình quan sát. Không dùng mức phí tìm sau khi xem dữ liệu để kết luận ưu thế đảo chiều hay thay hai cổng chính.

### Phần đóng góp của phương án lùi

Ở mức chính 5%, `scalar` không lùi. `conditional` chọn `saturation` 41 lần. Phương án này giới hạn vốn ngay cả khi xác suất sử dụng đạt 1. Cờ lùi chỉ cho biết kết quả lựa chọn, không phân biệt trường hợp hết phương án hợp lệ với trường hợp `saturation` tự thắng về giá trị dự báo.

| Nhóm có điều kiện | Số cặp | Thắng | Hiệu điểm nhóm | Đóng góp vào trung bình chung | Hiệu ES95 nhóm |
|---|---:|---:|---:|---:|---:|
| Không lùi | 959 | 679 | +147,1169 | +141,0851 | +385,2930 |
| Lùi | 41 | 0 | −852,3460 | −34,9462 | −351,5587 |

Mỗi đóng góp bằng hiệu trung bình nhóm nhân tỷ trọng nhóm. Trong 41 lần lùi, thu ròng giảm trung bình 770,9167 và phí tăng 81,4293. Hành vi lùi phụ thuộc danh mục và hiệu chỉnh. Không thể coi chênh lệch giữa hai nhóm là tác động nhân quả của việc lùi, hoặc bỏ 41 cặp khỏi phép kiểm chính.

## Những gì lệnh kiểm được

- [Bộ đọc](verify.py) kiểm SHA-256 từng tệp trước khi phân tích. [Kế hoạch](../../reports/reserve/evidence/reserve-plan.json) gồm 1.000 mã nguyên phân biệt, giữ thứ tự và dấu trong [manifest](../../reports/reserve/evidence/manifest.json). [Nhật ký](../../reports/reserve/evidence/reserve-execution.jsonl) có 40 lô liên tiếp, mỗi lô 25 vị trí với đủ thời gian từng hạt, mốc hoàn thành và dấu cuối. Tệp nhật ký giữ đúng 40 dòng CRLF. Bốn tệp còn lại chấp nhận LF hoặc CRLF đồng nhất và đối chiếu theo LF.
- [Bộ đọc sổ](ledger.py) kiểm đúng 15 phương án mỗi hạt, 45 trường số và dòng cảnh báo, tổng cộng 15.000 dòng. Kiểm miền, trần tổng kế hoạch, EL, số lượt, phí, ba điểm, trọng số và hệ số phạt phụ. So từng dòng có cờ lùi với `saturation` trên tất cả trường số còn lại. Kiểm bước tần suất 1/2.048, quan hệ hợp biến cố và các bất đẳng thức ES. Dung sai tuyệt đối cho đồng nhất thức tiền là 10⁻⁷.
- [Bộ suy luận](inference.py) dùng tổng nguyên cho đuôi nhị thức tại 1/20, đảo hàm phân phối để lấy cận trên và tính tích phân Student qua phép thế t = √999 tan θ. Với t ≥ 3 dùng chuỗi số hạng dương để tránh trừ hai số gần bằng nhau. Đối chiếu toàn bộ [báo cáo](../../reports/reserve/evidence/summary.json) bao gồm trung bình từng phương án, mọi hiệu ghép cặp và SE. Số nguyên và cấu trúc phải khớp. Số thực dùng dung sai tuyệt đối 10⁻¹⁰, riêng p và cận trên xác suất dùng sai số tương đối 10⁻¹⁰, không cho phép thay p nhỏ bằng 0.
- [Phân tích sau khi xem số](diagnostics.py) dùng lại 1.000 cặp đã đối chiếu. [Kiểm thử](test_results.py) thử biên 38/39, phương sai 0, sai thứ tự, thay phí, trừ tổn thất hai lần, làm tròn p về 0, đổi dòng có cờ lùi và các kiểu xuống dòng. Không đổi tệp trên đĩa.

Dấu SHA-256 của bản tổng kết theo LF là `8388e8c60439ee0d6ee81ac4119fd5a3a0b4410f1d79c49e68cb956df33ba04f`. Dấu đuôi do cả bản tổng kết và lô cuối ghi nhận là `acf167ddfe06e5e4a2da2087445be865a68ae9f3f509d056df36c21b35db0430`.

**Giới hạn.** Năm tệp không chứa từng đề xuất, giá đối ngẫu, ma trận nhiễu, vị trí từng khoản theo vùng hay thành phần thu của ba điểm `wide`. Lệnh không thể dựng lại bộ chọn, xác minh trực tiếp từng trần vùng, tái tính mức thiếu từ số dư, tính ES95 từ 2.048 giá trị thô hay nối lại 1.000 dấu bản ghi nén. Nó kiểm sự nhất quán giữa các tệp, các thành phần kinh tế đã lưu và kết luận, theo [lược đồ công bố](../../research/reserve_trial/SCHEMA.md). Dấu tệp không chứng minh thời điểm cam kết hoặc ai tạo dữ liệu.

Đã kiểm trên Windows, CPython 3.10.7, một luồng. Bộ kiểm chuẩn đạt 13/13, cùng kết quả khi chạy pytest. Một lượt đọc và tái tính sổ mất khoảng 0,8 giây trên máy kiểm. Đối chiếu riêng SciPy 1.15.3 cho các số đếm 0, 28, 33, 38, 39, 500, 999 và 1.000 cho sai lệch tuyệt đối dưới 10⁻¹² ở p và cận trên. Đuôi Student so thêm 15 giá trị từ −50 tới 40 cho sai lệch tương đối lớn nhất dưới 2,4 × 10⁻¹². CLI và bộ kiểm chuẩn không cần SciPy.
