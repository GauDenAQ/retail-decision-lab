# Lời giải P02 · Chốt biểu phí trước khi biết mức sử dụng

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Quay lại đề](../README.md) · [Thuật toán](solution.py) · [Thí nghiệm](experiments.py) · [Bộ chấm](../grading.py)

## Kết quả của đề 42

Có 500 khách giả lập, 481 người đủ điều kiện nhận lời mời. Danh mục hiện tại đóng góp **73.584.000 đồng** trong 12 tháng. Bảng ghi giá trị **tăng thêm** so với mốc đó. Mỗi hàng là một chính sách riêng.

| Biểu | Cơ sở (đồng) | Bất lợi (đồng) | Chi quỹ lớn nhất (đồng) | Kết luận |
|---|---:|---:|---:|---|
| KEEP | 0 | 0 | 0 | Giữ nguyên |
| A1+B1 | 75.050.520 | −18.285.080 | 56.431.880 | Biểu cố định có thể làm mất lãi |
| A3+B3+C3 | **193.351.800** | 30.667.000 | 52.252.200 | Tốt nhất ở cơ sở |
| A3+B3+C2 | 177.319.800 | **58.783.000** | 60.947.000 | Tốt nhất theo mức thấp hơn trong hai kịch bản |
| A3+B2+C1 | 165.898.200 | 66.845.080 | 83.177.720 | Vượt trần 78 triệu ở kịch bản bất lợi |

Tệp nộp đạt trọn điểm khi điền `base` bằng `A3+B3+C3` và `robust` bằng `A3+B3+C2`. Chuyển từ C3 sang C2 giảm 16.032.000 đồng ở cơ sở, đổi lại mức thấp nhất tăng 28.116.000 đồng. Kết quả không cho biết nên đánh đổi như vậy trong thực tế. Đó là hai tiêu chí khác nhau.

### Vì sao C2 và C3 đổi thứ hạng?

Xét nhóm K có 57 khách. Bình quân của họ thấp hơn cả hai ngưỡng miễn. Dịch vụ lẻ mang lại ích lợi 7. Ở cơ sở, ích lợi C3 là 96 − 76 × 0,95 = 23,8. C2 được 96 − 68 × 0,95 = 31,4. Trong hai **biểu khác nhau**, khách đều chọn bậc C. Phí C3 cao hơn nên ngân hàng thu thêm.

Khi nhạy phí tăng 30 điểm phần trăm, C3 chỉ còn 96 − 76 × 1,25 = 1, trong khi C2 vẫn có 96 − 68 × 1,25 = 11. Bậc A, B đều kém dịch vụ lẻ ở nhóm này. Nếu chào C3 thì khách quay về dịch vụ lẻ, còn với C2 họ chuyển sang gói mới. Số người nhận gói mới ở kịch bản bất lợi lần lượt là 163 và 220. Chênh lệch đúng bằng 57 người của nhóm K.

## Kiểm từng khoản

Với A3+B3+C3 ở kịch bản cơ sở, 288 người chuyển sang gói mới. Trong đó 85 người đang dùng gói cũ, 155 người dùng dịch vụ lẻ, 48 người trước đó không tham gia. Có 73 người được miễn phí.

| Khoản | Số tiền (đồng) | Cách kiểm |
|---|---:|---|
| Phí mới thực thu | +183.408.000 | Đã miễn 55.224.000 đồng so với giá niêm yết |
| Thu khác do sử dụng dịch vụ | +134.940.000 | Theo bậc **được chọn** |
| Mất phí đang thu | −47.340.000 | 12 × (85 × 30.000 + 155 × 9.000) |
| Tiết kiệm vận hành cũ | +11.700.000 | 12 × (85 × 6.000 + 155 × 3.000) |
| Vận hành theo người dùng mới | −37.104.000 | Chỉ người đổi gói |
| Quyền lợi thực dùng dự kiến | −43.729.200 | Nhân tỷ lệ sử dụng, tối đa 100% |
| Chi cố định | −7.080.000 | 12 × (100.000 + 180.000 + 310.000) |
| Tiếp cận | −1.443.000 | 481 × 3.000 một lần |
| **Giá trị tăng thêm** | **+193.351.800** | Danh mục sau mở đóng góp 266.935.800 đồng |

Tổng quỹ dùng là 43.729.200 + 7.080.000 + 1.443.000 = 52.252.200 đồng. Cả ba khoản đã có trong bảng. Trừ thêm tổng quỹ, tiền niêm yết đã miễn, hoặc riêng 30.600.000 đồng phí cũ trong 47.340.000 đồng sẽ làm sai sổ.

## Thuật toán và cách chứng minh

[solution.py](solution.py) duyệt mọi tập con 2 hoặc 3 gói của chín mức chào, giữ các biểu đúng thứ tự bậc và tăng nghiêm ngặt theo cả phí lẫn ngưỡng. Thêm KEEP. Với mỗi biểu, tính toàn bộ sổ cũ và sổ mới bằng phân số chính xác. Mỗi nhóm lấy một lựa chọn tốt nhất, phá hòa đúng thứ tự. Trừ hai sổ để ra giá trị tăng thêm. Loại biểu vượt quỹ ở một trong hai kịch bản, rồi tìm riêng cực đại ở cơ sở và cực đại của mức thấp nhất.

[grading.py](../grading.py) đi theo đường khác. Ghép trực tiếp biến thể từng bậc, gồm lựa chọn bỏ bậc C. Tổng cộng 3 × 3 × 4 = 36 cách. Loại 4 cách ghép A3 với B1 vì ngưỡng miễn giảm từ 24.000 xuống 20.000 nghìn đồng. Loại 3 cách ghép B3 với C1 vì phí giảm từ 54 xuống 50 nghìn đồng. Hai nhóm loại không giao nhau. Còn 29 biểu mới và KEEP. Trình chấm cộng thẳng các thay đổi theo người dùng, dùng số nguyên và không cần nhập mô-đun đáp án. Với đề 42, 28 trong 30 lựa chọn thỏa quỹ.

Mọi chính sách hợp lệ đều xuất hiện trong phép duyệt. Khi chốt chính sách và kịch bản, lựa chọn của từng khách đã xác định duy nhất. Không được thay khách chọn phương án lợi hơn cho ngân hàng. Vì vậy, giá trị lớn nhất trên tập còn lại đạt tối ưu cho mô hình này. Lời giải giữ biểu gặp đầu tiên khi đồng điểm. Bộ chấm nhận mọi biểu đạt cùng giá trị.

Gọi G là số nhóm, S là số kịch bản, M là số biểu đúng cấu trúc, T là số bậc tối đa, V là số biến thể trong bảng gốc. Tính các sổ tốn O(M × S × G × T) phép toán. Bộ chấm lưu sổ và lựa chọn nhóm, tốn O(M × S × G) bộ nhớ với T cố định. Lời giải phải sàng thêm các tổ hợp hai và ba phần tử, tối đa O(V³) với ba bậc. Có thể giữ duy nhất hai biểu tốt nhất nếu không cần in sổ của các ứng viên. Lưới nhỏ nên duyệt đủ giúp kiểm toán thuận tiện. Khi tăng số bậc, số biểu có thể tăng rất nhanh.

## Phản ví dụ và tự kiểm

~~~powershell
python -B -S -m training.labs.p02.answers.experiments
python -B -S -m training.labs.p02.answers.crosscheck
python -B -S -m unittest training.labs.p02.test_p02_lab
~~~

### Tăng phí có thể làm giảm lãi

Đề 42, cùng giữ B1, đổi A1 thành A2 tăng phí A từ 18 lên 28 nghìn, giữ nguyên ngưỡng miễn. Nhóm B ở ngay dưới ngưỡng, không được làm tròn lên. Ích lợi A1 là 27 − 18 = 9, cao hơn dịch vụ lẻ 3. Ích lợi A2 là −1. Nhóm này quay về dịch vụ lẻ.

Mỗi người nhóm B dùng A1 đem lại 18 + 11 − 4 − 4 = 21 nghìn mỗi tháng, trong khi dịch vụ lẻ cho 6 nghìn. Chi phí mời không đổi. Cả 65 người đổi lựa chọn làm mất 65 × 12 × 15.000 = 11.700.000 đồng tăng thêm. Lợi ích của biểu giảm từ 75.050.520 xuống 63.350.520 đồng.

### Tối ưu từng gói riêng có thể xếp sai thứ tự

Trong cùng đề, thử chào A1 một mình, rồi B1 một mình. Đây chỉ là phép chẩn đoán vì biểu một bậc không được nộp. Cộng hai lượt được 88.580.640 đồng. Hoàn lại khoản tiếp cận trùng thì thành 90.023.640 đồng. Với A2 và B1, con số tương ứng là 95.963.640 đồng. Cách này ưu tiên A2, ngược với kết quả khi khách chỉ được chọn một lần trong biểu chung. Một người có thể chọn A ở lần thử riêng A và chọn B ở lần thử riêng B. Không có quyền tính hai lần thu cho một người.

Ở đề 42, chính sách ghép các bậc tốt nhất riêng lẻ tình cờ cũng tối ưu cho cơ sở. Đổi sang đề 0, ghép riêng thu được A3+B2+C3 và 164.913.120 đồng. Tối ưu chung A3+B3+C3 đạt 197.053.920 đồng. Hai kết quả này do cùng [mã thí nghiệm](experiments.py) tính.

### Đổi giả định nghiệp vụ

Mỗi hàng bắt đầu lại từ đề 42. Không dùng bản đã sửa để nộp.

| Thay đổi | Số biểu vừa quỹ | Biểu theo mức thấp nhất | Mức thấp nhất (đồng) |
|---|---:|---|---:|
| Đề gốc | 28 | A3+B3+C2 | 58.783.000 |
| Kịch bản xấu cộng 65 điểm phần trăm nhạy phí | 30 | A3+B2+C1 | 30.533.080 |
| Kịch bản xấu cộng 65 điểm phần trăm dùng quyền lợi | 19 | A3+B3+C2 | 45.082.120 |
| Kịch bản xấu chỉ còn 10% thu sử dụng, cộng 80 điểm nhạy phí và 90 điểm dùng quyền lợi | 27 | KEEP | 0 |
| Tăng quỹ lên 90 triệu đồng | 30 | A3+B2+C1 | 66.845.080 |
| Giảm một nửa mọi ngưỡng miễn | 18 | A3+B3+C3 | 12.537.400 |

Khi nhân 1.000 lần số khách từng nhóm, chi phí cố định và quỹ, mọi số hạng tiền và cả hai vế bất đẳng thức quỹ cùng nhân 1.000. Cả 28 biểu khả thi vẫn giữ thứ hạng. Mức thấp nhất tối ưu thành 58.783.000.000 đồng. Đây là 12 dòng đại diện cho 500.000 khách lặp lại, không đo được hiệu năng xử lý 500.000 khách khác nhau.

### Bốn câu hỏi khi bảo vệ

1. **Sản phẩm.** Thay đổi cụ thể là gì? Ở đề 42, giữ A3 và B3, cân nhắc đổi C3 thành C2 nếu ưu tiên bảo toàn mức thấp nhất. Theo dõi cả khách chuyển từ gói cũ và dịch vụ lẻ.
2. **Rủi ro.** Điều gì làm phương án mất ý nghĩa? Trong hàng thu sử dụng còn 10% kèm hai cú sốc, A3+B3+C3 mất 49.217.000 đồng so với hiện tại. Giữ nguyên cho mức thấp nhất tốt hơn. Hai kịch bản gốc không bao phủ hết khả năng này.
3. **Kỹ thuật.** Dữ liệu nào phải có trước ngày chốt? Cần đủ 90 ngày, quy tắc miễn, phí, điều kiện nhận chào và giả định đã phê duyệt. Thiếu dữ liệu thì không tự miễn, không mở chính sách mới. [Bộ kiểm](../test_p02_lab.py) từ chối đề đã sửa dù được tính lại dấu.
4. **Tài chính.** Dấu hiệu nào cho thấy bị trừ trùng? Tiền tăng thêm phải khớp chênh lệch hai sổ. So lại các khoản giữ quỹ, phí đã miễn và phí gói cũ. Chỉ đo trên dữ liệu giả lập nên không suy ra tác động kinh doanh thật.
