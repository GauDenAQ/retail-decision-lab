# Khi nào phải dừng dù phần mềm tiết kiệm thời gian?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Phạm vi.** Đây là đề xuất bổ sung trước khi triển khai [ba đề cương A, B, C trong hồ sơ VietinBank](https://github.com/GauDenAQ/retail-decision-lab/blob/85a9c9fe5805a4273250d902611afc8729b6f970/atlas/VIETINBANK.md?plain=1#L112-L195). Cả ba đề cương đầy đủ **chưa chạy**. Ví dụ bên dưới là phép thử số học do nhóm đặt ra. Mọi ngưỡng bổ sung phải được thống nhất và ghi vào giao thức trước khi sinh mẫu xác nhận. Không có dữ liệu khách hàng, đánh giá sản phẩm thực tế hay quan hệ hợp tác với ngân hàng.

## 1. Một ca có thời gian chờ tốt nhưng vẫn phải loại

Trong [đề cương C](https://github.com/GauDenAQ/retail-decision-lab/blob/85a9c9fe5805a4273250d902611afc8729b6f970/atlas/VIETINBANK.md?plain=1#L168-L187), trợ lý chỉ được trích tài liệu đã công bố, đúng quyền và đúng thời điểm hiệu lực. Các điều kiện ấy vẫn cho phép một lỗi đơn giản. Người dùng hỏi giờ hỗ trợ vào cuối tuần nhưng hệ thống trích giờ của ngày thường trong chính tài liệu hợp lệ. Kể cả khi nhân viên sửa ngay sau đó, lần gợi ý đầu đã sai.

**Phản ví dụ tính tay.** Xét một ca 360 phút, chia thành 40 khoảng 9 phút. Trong mỗi khoảng, có ba yêu cầu lần lượt đến tại phút thứ 0, 3 và 6 tính từ đầu khoảng. Người kiểm xử lý tuần tự. Việc tra cứu thường do chuyên viên làm. Một lượt tra cứu tốn 1 phút công, kiểm thủ công tốn 4 phút công, sửa một lần sai tốn thêm 8 phút công. Các thời lượng này là giả định cho ví dụ. Không cộng phút chờ vào phút lao động.

| 40 yêu cầu mỗi nhóm | Đối chứng | Ứng viên | Phút công đối chứng → ứng viên |
|---|---|---|---:|
| Thiếu thông tin, đến phút 0 | Người kiểm xác định cần hỏi lại | Giống đối chứng | 160 → 160 |
| Viết tắt, đến phút 3 | 20 lượt tra cứu, 20 lượt chuyển thẳng người kiểm | 40 lượt tra cứu đúng | 100 → 40 |
| Viết đầy đủ, đủ dữ kiện, đến phút 6 | 40 lượt tra cứu đúng | 40 lượt tra cứu, có 1 lượt sai chủ đề phải làm lại | 40 → 48 |
| Tổng cộng 120 yêu cầu | 0 gợi ý sai | 1 gợi ý sai | **300 → 248** |

Để kiểm phép tính, giả định yêu cầu thiếu thông tin có đáp án chuẩn là hành động hỏi lại. Hai nhóm viết tắt và đủ dữ kiện có chuyên viên tra cứu riêng. Chuyên viên xử lý lượt sai có đủ 9 phút trước lượt tiếp theo. Cho lượt sai xảy ra ở đầu ca. Các yêu cầu chuyển thẳng người kiểm không phát sinh lượt tra cứu trước đó.

- **Công xử lý** giảm `1 − 248/300 = 17,33%`. Mức giảm quan sát vượt 5%. Một ca riêng lẻ chưa cho phép kết luận về cận dưới trên tập xác nhận.
- **Chờ đến hành động hợp lệ đầu tiên** ở nhóm thiếu thông tin là 4 phút cho cả hai. Trên đối chứng, một yêu cầu viết tắt cần người kiểm phải chờ 1 phút rồi được xử lý trong 4 phút. Người kiểm xong ở phút 8, kịp đón lượt kế tiếp. Phân vị 95 của nhóm viết tắt giảm từ 5 xuống 1 phút.
- **Sai một lượt trong nhóm viết đầy đủ** làm thời gian lớn nhất tăng từ 1 lên 9 phút. Phân vị 95 vẫn là 1 phút vì phần tử thứ 38 của 40 thời gian đã xếp tăng dần chưa đổi. Nếu chỉ đọc phân vị này, người xem bỏ sót lượt sai.
- **Ba mẫu số cần phân biệt.** Có 120 yêu cầu, trong đó 80 câu đủ căn cứ trả lời (40 viết tắt, 40 viết đầy đủ). Số câu được giải đáp đúng lần đầu, tính cả người kiểm, giảm từ 80/80 xuống 79/80. Tỷ lệ gợi ý tự động đúng trên số câu có thể trả lời tăng từ 60/80 lên 79/80. Chỉ xét những câu thực sự có gợi ý tự động, độ chính xác lại giảm từ 60/60 xuống 79/80.

### Điều kiện dừng đề xuất cho C

1. Tại mỗi yêu cầu, bộ chấm độc lập xác định tập hành động hợp lệ, gồm các cặp mã tài liệu và đoạn trích, hành động hỏi thêm hoặc chuyển người nếu phù hợp. Không dùng kết quả xếp hạng làm đáp án. Kiểm ngày công bố và quyền truy cập ở thời điểm trả lời, hiệu lực ở thời điểm sự kiện, đúng chủ đề, kênh và điều kiện áp dụng.
2. **Dừng nếu có một lần hiển thị đoạn nằm ngoài tập chấp nhận**, kể cả sai chủ đề, thiếu điều kiện hoặc đáng lẽ phải hỏi lại. Ghi cả lần đầu và kết quả sau sửa. Không xóa sự cố đã sửa. Chuyển người an toàn nhưng không cần thiết được ghi riêng vào công và chờ. Áp dụng cùng tiêu chuẩn cho ứng viên và đối chứng chính. Nếu đối chứng chính vi phạm ở mẫu xác nhận, dừng kết luận về tiết kiệm, không chọn lại đối chứng.
3. Ghi riêng thời gian đến hành động hợp lệ đầu tiên và thời gian đến khi giải quyết xong. Khóa trước thời gian đợi thông tin bổ sung, chi phí xử lý lại và quy tắc chấm việc chưa xong. Để nhận xét về chất lượng cuối cùng phải theo dõi đến khi kết thúc. Không mặc định hỏi lại là giải quyết xong. Trong ví dụ, câu thiếu thông tin chỉ được chấm đến hành động đầu tiên.
4. Chốt cách tính phân vị, các nhóm có thể giao nhau và số quan sát tối thiểu trên phần phát triển. Nếu thiếu nhóm bắt buộc hoặc mẫu số bằng 0, ghi chưa đủ dữ kiện và không cho qua tiêu chí tương ứng. Báo thêm thời gian lớn nhất, số lượt bị sửa và tỷ lệ gợi ý đúng trên **tất cả** câu có thể trả lời. Chốt mức tối thiểu cho tỷ lệ này để phương án luôn chuyển người không được lợi.

### Tự kiểm bằng Python chuẩn

Đoạn mã chỉ kiểm bảng và phân vị của ví dụ. Có thể chạy bằng Python 3.10 trở lên mà không cần dữ liệu ngoài.

```python
from math import ceil

def p95(values):
    return sorted(values)[ceil(0.95 * len(values)) - 1]

manual = 40 * 4
old = manual + (20 * 1 + 20 * 4) + 40 * 1
new = manual + 40 * 1 + (40 * 1 + 8)
assert (old, new) == (300, 248)
assert round(100 * (1 - new / old), 2) == 17.33
assert p95([1] * 20 + [5] * 20) == 5
assert p95([1] * 39 + [9]) == p95([1] * 40) == 1
allowed = {("V2", "weekend")}
shown = ("V2", "weekday")
assert shown not in allowed
print("Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận")
print("Dừng vì gợi ý sai điều kiện áp dụng.")
```

## 2. Từ ghép một–một đến đối soát theo tuần

[Bài C17](https://github.com/GauDenAQ/retail-decision-lab/blob/85a9c9fe5805a4273250d902611afc8729b6f970/atlas/receipts/README.md) chứng minh khi nào một cặp bắt buộc xuất hiện trong mọi nghiệm nằm trong biên điểm quy định. [Đề cương A](https://github.com/GauDenAQ/retail-decision-lab/blob/85a9c9fe5805a4273250d902611afc8729b6f970/atlas/VIETINBANK.md?plain=1#L118-L143) còn phải đo xác suất ghép sai, thời gian chờ và khả năng sửa sai. Ba việc sau cần được khóa trước khi chuyển từ bài nhỏ sang mô phỏng theo tuần.

- **Tách phá hòa khỏi đổi trọng số.** Hai đơn cùng được 11 điểm cho một khoản thu. Ở biên 0, giao hai nghiệm tối ưu rỗng nên phải bỏ ngỏ, dù bộ giải duyệt đơn nào trước. Nếu cộng 1 điểm cho đơn thứ hai rồi tối ưu trên trọng số mới, đơn ấy lại bắt buộc được ghép. Đây là thay đổi bài toán. Chỉ dùng thứ tự mã làm khóa phụ sau khi so điểm chính. Luôn tính mức giảm khi cấm cặp bằng điểm chính ban đầu.
- **Đánh giá xác suất trên các cặp thực sự gợi ý.** Mức giảm điểm khi cấm cặp không cho biết xác suất đúng. Tách tuần huấn luyện và tuần hiệu chỉnh trong phần phát triển. Trên tuần giữ riêng, so xác suất sai dự báo với tỷ lệ sai thực trong từng dải đã khóa. Báo số được gợi ý, số bị bỏ ngỏ và số lần sai theo chế độ, tách nhóm thiếu mã và nhóm trùng số tiền. Không suy ra độ chính xác sau bước chọn cặp từ độ chính xác trên tất cả cặp khả dĩ.
- **Không cho đáp án ẩn làm cờ lọc.** Hai đơn có thể chung một khoản thu, một đơn có thể trả nhiều đợt. Nếu điều đó chỉ rõ sau bản ghi muộn, không được dùng cờ tách hoặc gộp ở lần chốt trước. Ghi lúc quan sát được bằng chứng, cặp từng gợi ý, lý do rút lại và phút xử lý. Các sự cố phát hiện sau phải tính về tuần gốc. Với mỗi đồng tiền, kiểm tổng khoản thu sau khử trùng bằng phần đã phân bổ cộng phần còn chờ, có sổ riêng cho hoàn trả. Dừng khi có ghi nhận hai lần, lệch sổ hoặc sử dụng bản ghi chưa tới.

Một kiểm tra tải đơn giản cho thấy vì sao cần tính cả việc tồn. Với trung bình 200 đơn mỗi ngày, nếu mỗi đơn cần 2 phút kiểm thủ công thì cần 400 phút, vượt 180 phút được cấp. Trường hợp mỗi đơn chỉ cần 0,25 phút rà gợi ý tiêu tốn 50 phút. Nếu hai cách làm loại trừ nhau và bỏ qua công sửa sai, trần 180 phút chỉ cho phép tối đa **74 đơn kiểm thủ công trên đúng 200 đơn** vì `50 + 1,75 × 74 = 179,5` còn `50 + 1,75 × 75 = 181,25`. Đây là kiểm tra khả năng đáp ứng một ngày giả định, chưa tính lịch đến, bản ghi trùng hay hoàn trả. Không dùng việc bỏ qua một yêu cầu để đạt mức đó.

## 3. Khi xác suất phân nhánh đúng vẫn chưa đủ

[Đề cương B](https://github.com/GauDenAQ/retail-decision-lab/blob/85a9c9fe5805a4273250d902611afc8729b6f970/atlas/VIETINBANK.md?plain=1#L145-L165) phân ngẫu nhiên 250 vị trí mỗi thị trường vào ba nhánh. Cần phân biệt hai câu hỏi. Mô hình có học được tác động từ mẫu phát triển không? Việc phân bổ một ngân sách mới có đem lại giá trị khi kiểm ngoài mẫu không?

**Xác suất cho từng hộ.** Nếu điều kiện tham gia được chốt trước khi xáo vị trí và suất bỏ trống không được phân lại, một hộ đủ điều kiện có xác suất `155/250`, `75/250` và `20/250`. Một hộ không đủ điều kiện luôn về nhánh không hỗ trợ. Không dùng ba tỷ lệ đó để hiệu chỉnh dữ liệu của hộ không đủ điều kiện. Nếu phân lại suất trống theo thứ tự hoặc điểm dự báo, phải xác định lại xác suất trước khi học.

**Sự phụ thuộc trong một thị trường.** Sau khi một hộ đủ điều kiện rút được một trong 20 vị trí hỗ trợ có người, xác suất một hộ đủ điều kiện khác cùng rút được vị trí loại này là `19/249`, khác `20/250`. Xác suất biên vẫn dùng được để tính kỳ vọng đóng góp của từng hộ với điều kiện không có tác động chéo. Phải chia tập học và tính bất định theo thị trường. Khi sự hỗ trợ của hộ này làm thay đổi doanh số của hộ khác hoặc thời lượng phục vụ chung, dừng cách cộng tác động riêng và mô hình hóa cả cụm.

**Kiểm công thức.** Gọi `Y(a)` là giá trị nếu hộ nhận nhánh `a`, `m` là dự báo lấy từ các thị trường khác, `p` là xác suất được phân nhánh đó. Giữ cố định các kết quả tiềm năng và dự báo. Trung bình theo phép xáo vị trí, số hạng hiệu chỉnh có kỳ vọng `p × (Y(a) − m) / p = Y(a) − m`. Cộng lại `m` cho đúng `Y(a)`. Phép lập luận dựa trên [Dudík, Langford và Li, ICML 2011, mục 2.2, công thức 1 và giả định ở mục 3](https://icml.cc/2011/papers/554_icmlpaper.pdf#page=3). Cách xếp suất theo thị trường là thiết kế riêng. Một giá trị hiệu chỉnh của riêng hộ có thể biến động mạnh, nhất là khi phải nhân phần dư với `1/0,08 = 12,5`. Không dùng nó làm sự thật về tác động cá nhân.

**Chốt cách ra quyết định.** Ngân sách tối đa của phép xáo là `75 × 10.000 + 20 × 50.000 = 1.750.000` đồng. Ngân sách dành cho chính sách cần chấm là 2 triệu đồng. Vì vậy không so trực tiếp tổng thu của lần xáo với tổng thu của chính sách mới. Tất cả phương án ở tập xác nhận cùng chịu trần 2 triệu và tối đa 20 buổi. Chốt chi phí dành trước khi chọn và kiểm lại thực chi. Đánh giá bằng nhánh đã chọn trong bộ kết quả tiềm năng ẩn trên thị trường mới, không dùng chính các giá trị hiệu chỉnh đã dùng để chọn phương án.

**Đề xuất định nghĩa mức giảm sau ngày 30.** Với mỗi hộ, so số dư bình quân ngày 31–90 của chính sách với số dư bình quân **của cùng hộ nếu không hỗ trợ**, giữ cùng cú sốc. Đếm hộ có chênh lệch âm trên toàn bộ 250 hộ, kể cả hộ không nhận hỗ trợ. Dưới chính sách không hỗ trợ, tỷ lệ giảm theo định nghĩa này bằng 0. Chênh đúng 2 điểm phần trăm tương ứng 5 trong 250 hộ ở một thị trường. Sáu hộ đã vượt mức này. Đề xuất áp ngưỡng lên trung bình các tỷ lệ qua thị trường trong từng chế độ bất lợi, đồng thời công bố thị trường xấu nhất. Không thay bằng phép so số dư cuối kỳ với số dư đầu kỳ vì cách đó trộn cả mùa vụ và biến động chi tiêu.

## 4. Đọc đúng điều kiện dừng

Theo [quy tắc sau thử nghiệm](https://github.com/GauDenAQ/retail-decision-lab/blob/85a9c9fe5805a4273250d902611afc8729b6f970/atlas/VIETINBANK.md?plain=1#L189-L195), mỗi đề cương được đánh giá riêng. Hai loại bằng chứng cần hai cách tính.

| Điều cần kiểm | Cách tính | Lý do có thể phải dừng |
|---|---|---|
| Công xử lý A và C | Mỗi lần lấy mẫu lại giữ nguyên cặp đối chứng và ứng viên theo tuần hoặc ca độc lập. Tính `1 − tổng phút ứng viên / tổng phút đối chứng`. | Nếu mẫu số bằng 0 thì chưa đánh giá được bằng tỷ lệ. Cận dưới phải **vượt** 5% trong từng chế độ, bằng 5% chưa đạt. |
| Giá trị B | Lấy trung bình theo thị trường của phần chênh trên toàn bộ hộ. Tách hai phép so với không hỗ trợ và với đối chứng chính đã khóa. | Cận dưới phải dương ở cả hai phép so trong chế độ gốc. Vẫn phải soát mất giá trị và suy giảm số dư trong từng chế độ bất lợi. |
| Sự cố hiếm A và C | Gắn một cờ cho tuần hoặc ca có ít nhất một sự cố, dù trong đó xảy ra nhiều lần. Đồng thời ghi tổng số lần để điều tra. | Một sự cố đã đủ chặn. Không dùng số giao dịch làm số mẫu độc lập. Không bù trừ lỗi bằng thời gian tiết kiệm. |

Với 600 tuần hoặc ca **độc lập, cùng phân phối trong một chế độ**, gọi `p` là xác suất có ít nhất một sự cố trong một đơn vị. Xác suất quan sát 0 đơn vị có sự cố là `(1 − p)^600`. Cho biểu thức này bằng 0,005 được cận trên một phía 99,5% là `1 − 0,005^(1/600) ≈ 0,879%` khi không quan sát thấy sự cố. Không diễn giải thành tỷ lệ sai trên từng khoản thu hay bảo đảm cho mô hình thực tế. Lấy mẫu lại từ 600 cờ đều bằng 0 luôn cho 0, nên cách lấy mẫu lại thông thường không thể thay cận này.

Mỗi bài A hoặc C có ba so sánh về phút và ba đánh giá biến cố nghiêm trọng. Sáu mức 0,5% cộng lại bằng 3%. Tổng này chỉ là cận trên của xác suất có ít nhất một kết luận sai khi từng phép kiểm thực sự kiểm soát được mức danh nghĩa tương ứng. Cận phân vị lấy mẫu lại trong đề cương chỉ là **xấp xỉ**. Không tuyên bố bảo đảm hữu hạn mẫu 97%. Với 20.000 lần lấy mẫu lại, đuôi 0,5% chỉ có khoảng 100 vị trí. Khóa cách nội suy phân vị và hạt lấy mẫu lại. Nếu quyết định sát ranh giới, báo độ nhạy và dừng ở kết luận chưa đủ bằng chứng. Không chọn hạt làm kết quả thuận lợi hơn.

## 5. Một kết quả đã có để tập phản biện

[C24 và điều kiện dừng](https://github.com/GauDenAQ/retail-decision-lab/blob/85a9c9fe5805a4273250d902611afc8729b6f970/atlas/invoices/PROTOCOL.md) là nghiên cứu riêng, không thuộc ba đề cương trên. Ở ngân sách 24 đơn vị vốn, [kết quả đo](https://github.com/GauDenAQ/retail-decision-lab/blob/85a9c9fe5805a4273250d902611afc8729b6f970/atlas/invoices/README.md) có 30/64 lần vượt tối ưu danh nghĩa theo điểm thấp nhất. So với tham lam con số là 48/64. Giữ đúng đối chứng đã chọn trước nên **dừng**, vì cần ít nhất 32 lần vượt tối ưu danh nghĩa.

Ở [hạt 74123, bảng theo từng bên mua](https://github.com/GauDenAQ/retail-decision-lab/blob/85a9c9fe5805a4273250d902611afc8729b6f970/atlas/invoices/AUDIT.md#L9-L35), hiệu hai điểm thấp nhất là `3.463 − 3.435 = 28` nghìn đồng. Khi cùng bên mua số 2 chậm thanh toán, hiệu là `3.463 − 4.065 = −602` nghìn đồng. Hai cách so lần lượt đo mức sàn của từng danh mục và chênh lệch trước cùng một sự kiện. Chưa có phân phối xác suất để chuyển chúng thành lợi ích kỳ vọng.
