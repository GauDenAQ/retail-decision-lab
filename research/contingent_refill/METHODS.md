# Quyết định tiếp quỹ trong bốn đoạn cố định

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Một bó ở cuối ngày 3 đáng giá bao nhiêu?

Xét một máy đang hết tiền, còn một chuyến trong hai ngày. Nhu cầu dự báo là 1 bó hôm nay và 1 bó ngày mai. Dùng các hệ số của P13, chưa tính phạt sàn cuối kỳ. Nếu chốt riêng hôm nay, bỏ chuyến tốn 12, nạp một bó tốn 25, nạp hai bó tốn 26 do giữ lại một bó. Nếu nhìn cả hai ngày ở cùng giá 12, bỏ cả hai vẫn rẻ nhất với giá 24. Bây giờ giữ giá chấm cuối ở 12 nhưng dùng giá tìm 72 để ưu tiên phục vụ trong lập lịch. Chốt chỉ hôm nay sẽ nạp một bó với giá 25. Ngày mai không còn chuyến, phải chịu thêm 72 trong giá tìm. Nạp hai ngay hôm nay tốn 26 và không thiếu. Ví dụ cho thấy cả lý do cần định giá tồn qua mốc sửa và khả năng đánh đổi giữa mức phục vụ với chi phí thực chấm.

Trong mạng lớn, lượng còn lại sau ngày 3 thay đổi số chuyến cần cho ngày 4–13. Mỗi máy có nhiều mức tồn khả dĩ, mỗi mức cần một giá trị tiếp diễn riêng. Chúng được tính bằng quy hoạch động lùi trên tồn. Chỉ đoạn trước mắt được đưa ra thực hiện, sau đó lấy quan sát mới để giải tiếp. Bài toán thật còn có hạn mức chung cho 180 máy. Mô hình dự báo dùng một phụ phí khan hiếm để tạm tách các máy. Lịch chốt luôn qua kiểm số nguyên theo hạn mức thật.

## Dữ liệu thật sự có ở từng mốc

Ngày đánh số từ 0. Đầu ngày ghé nếu có chuyến. Với tồn trước ngày s, đích y, khả dụng a = max(s,y), lượng cấp thêm a − s. Khách yêu cầu D và nhận min(a,D). Lượng còn lại là (a − D)⁺, thiếu là (D − a)⁺. Dùng y = 0 nếu không ghé. Chỉ cho phép đích nguyên từ 1 đến sức chứa khi có chuyến. Trả 25 nghìn đồng cả khi a = s.

| Lúc chọn | Cửa sổ đã đóng | Ngày buộc thực hiện | Lập luận |
|---|---|---|---|
| 0 | Chưa có ngày nào trong kỳ | 0–3 | Một lịch cho mọi hướng |
| 4 | 0–3 | 4–6 | Nhận diện tuần đầu thấp từ giao dịch đã qua |
| 7 | 0–3 và 4–6 | 7–9 | Chưa có dữ liệu tuần sau. Đường giảm và bật tăng phải có lịch giống hệt nhau |
| 10 | Thêm 7–9 | 10–13 | Ước lượng lại sau khi quan sát ba ngày của tuần thứ hai |

Đầu vào gồm hồ sơ ngày −1 của P13, số chuyến còn lại, các ma trận khả dụng và đã giao trong từng cửa sổ đã đóng. Cầu chưa đáp ứng ẩn hoàn toàn. Cạn tiền chỉ cho cận dưới D ≥ a, kể cả trường hợp D = a. Chỗ a = 0 không giúp phân biệt mức cầu. Hàm ước lượng có kiểm duyệt của [nghiên cứu trước](../../pilots/refill/policy.py) dùng xác suất đuôi Poisson khi a > 0 và đã giao đủ a. Thông tin nhập phải phù hợp luồng tồn. Số chuyến đã dùng nằm giữa số ô khả dụng tăng so với tồn đầu ngày và số ô có khả dụng dương. Khi kiểm lịch, còn đối chiếu chính xác từng chuyến đã đặt.

Ba giả thuyết dự báo trong [policy.py](policy.py) gồm N theo mức gốc từ [42 ngày lịch sử](../../studies/inventory/forecast.py), Q lấy 40% và H lấy 40% tuần đầu, 160% tuần sau. Dùng hệ số ước lượng từ toàn bộ phần tuần đầu đã qua. Nếu hệ số dưới 0,75 thì đưa Q và H vào bài toán đầu ngày 4 hoặc 7. Biến thể chỉ bảo vệ hướng cao đưa riêng H vào mốc 7 khi có tín hiệu thấp. Đầu ngày 10, sau tín hiệu tuần đầu thấp, dùng hệ số ba ngày 7–9 để ước lượng Q nếu nhỏ hơn 1, ngược lại ước lượng H. Nếu không có tín hiệu tuần đầu thấp, dùng N.

Ngày 0 cho N trọng số 50%. Phần còn lại chia cho Q và H theo tham số w, tức tỷ trọng có điều kiện của H bằng w/100 trong cặp. Đây là giá trị thử do người thiết kế chọn. Quy tắc biết trước hình dạng khả dĩ của cú sốc và ngày đổi theo thiết kế thí nghiệm. Nó không biết đường cầu đã được chọn. Chưa kiểm khả năng phát hiện cú sốc ở ngày khác, hoặc khi nhiều máy đổi chế độ khác nhau.

## Chuyển tồn bằng phân phối rời rạc

Dự báo chỉ cần một phân phối theo máy và ngày. Để phản ánh độ phân tán, dùng phân phối nhị thức âm có trung bình m và tham số hình dạng r = 12, giả định độc lập theo ngày khi đã cho hướng. Đây là mô hình tính chi phí gần đúng. Trình mô phỏng thực tế có cả biến động chung theo ngày và biến động kéo dài theo máy. Không hiệu chỉnh r bằng kết quả kỳ chấm.

Đặt q = m/(m + r). Xác suất cầu bằng 0 là (1 − q)ʳ. Các giá trị dương lấy từ tỉ số pᵢ/pᵢ₋₁ = q(r+i−1)/i. Nếu khả dụng a, xác suất sang tồn j > 0 là pₐ₋ⱼ khi j ≤ a. Tất cả xác suất còn lại dồn vào j = 0. Nhờ đẳng thức E[thiếu] = m − a + E[tồn], vẫn giữ phần kỳ vọng của yêu cầu lớn hơn sức chứa mà không cắt đuôi cầu. [test_kernel.py](test_kernel.py) đối chiếu với phân phối hình học có kỳ vọng thiếu đúng 2⁻ᵃ.

## Một mục tiêu chung trước khi biết hướng tuần sau

Xét trước một máy và một mẫu ngày ghé cố định. Mỗi đoạn dài 3 hoặc 4 ngày nên có 8 hoặc 16 mẫu. Không ấn định rằng cứ vào buổi sáng là được chọn lại. Lịch ứng viên gồm **cả ngày và mức nạp cố định** cho toàn đoạn.

Gọi Pʳₜ(a,j) là xác suất chuyển từ lượng khả dụng a sang tồn cuối j cho hướng r ở ngày t. Với chi phí tiếp diễn Vʳₜ₊₁ và mức phạt tìm pʳ, đặt

```text
Fʳₜ(a) = E[tồn] + pʳ E[thiếu] + Σⱼ Pʳₜ(a,j) Vʳₜ₊₁(j).
```

Nếu không ghé, lấy Fʳₜ(s). Nếu ghé với mức y, lấy 25 + λʳ + Fʳₜ(max(s,y)). Cùng phép nhân ma trận theo dõi số chuyến kỳ vọng, cộng một khi có ghé. Ngày 14 còn chi phí hụt tồn cuối tính ở 12. Ở N và H dùng giá tìm p và phụ phí λ. Ở Q dùng 12 và phụ phí 0. Đây là cách ưu tiên rủi ro thiếu khi cầu cao. Giá tìm và λ không đi vào sổ quyết toán.

**Tạo ứng viên.** Khi đi lùi từng ngày, mỗi lịch phần đuôi được nối bằng hai cách, không ghé hoặc ghé. Nếu ghé, khởi tạo y tối thiểu hóa tổng Fʳₜ(y) có trọng số, giả sử máy trống khi tới. Sau đó phát lại với max(s,y) cho mọi s, bao gồm cả trường hợp không thêm bó nào. Tại ranh giới đoạn, chọn mẫu rẻ nhất theo tổng có trọng số cho từng tồn quan sát được. Ghi giá trị và số chuyến kỳ vọng theo từng hướng nhưng cùng mẫu đã chọn. Không lấy riêng min của từng hướng còn chưa thể phân biệt.

**Giá tiếp diễn.** Khi ước tính tương lai cho mốc 0, dự kiến tại mốc 4 sẽ nhận ra tuần đầu bình thường hay thấp. Nếu thấp, cả mốc 4 lẫn 7 giữ chung một lịch Q/H trong từng đoạn. Mốc 10 giả định có thể phân biệt Q/H khi tính giá tiếp diễn. Khi thực hiện, các mốc này phân loại theo tín hiệu thực nêu trên, có thể sai. Chi phí tiếp diễn chưa tính xác suất nhận diện sai. Trong thí nghiệm tách tác động, cả hai cách xử lý ngày 7 đều dùng **chung** bài dự tính trước mốc 7. Quyết định chỉ tách ở đúng mốc đó.


## Sửa lượng nạp trước khi cho xe đi

Nếu máy thường còn nhiều tiền khi xe tới, giả định trống sẽ đánh giá kém chi phí tồn. Với một lịch ngày đã chọn và một hướng r, dùng ma trận chuyển để tính xuôi phân phối πʳₜ(s) của tồn trước từng lần ghé. Để sửa riêng mục tiêu y ngày t trong lịch, giữ nguyên mục tiêu những ngày khác. Chi phí liên quan đến y trong hướng r là

```text
Pʳ(S ≤ y) Fʳₜ(y) + Σₛ>ᵧ πʳₜ(s) Fʳₜ(s).
```

Phần đầu xét các máy có tồn không quá y. Phần thứ hai giữ nguyên lượng lớn hơn y. Phí chuyến không đổi. Cộng theo trọng số các hướng và thử tất cả mức nguyên từ 1 đến sức chứa. Các tổng tích lũy cho phép thử tất cả mức trong thời gian tuyến tính theo sức chứa.

Quét ngày từ cuối về đầu. Tại ngày t, các ngày trước đó chưa thay nên phân phối đến t đã tính xuôi vẫn đúng. Các ngày sau có thể đã đổi và được phản ánh trong F mới tính ngược. Chọn mức cũ khi hòa hoặc cải thiện dưới 10⁻⁸ đơn vị giá tìm. Vì có mức cũ trong các lựa chọn, giá trị dự báo không tăng sau mỗi lần sửa. Thực hiện hai lượt quét cho **đoạn đang chốt**, các bảng giá trị tiếp diễn vẫn lấy từ ứng viên ban đầu. Không khẳng định hội tụ tối ưu toàn cục. Nếu tồn thực khác dự báo, không được dùng nó để sửa giữa đoạn.

## Áp trần chuyến trên lịch thật

1. Với một phụ phí λ, chọn ứng viên rẻ nhất theo giá tìm và cộng số chuyến kỳ vọng tới hết kỳ riêng từng hướng. Dùng số lớn nhất làm chỉ báo áp lực. Bắt đầu λ = 0, nếu quá quỹ thì thử p/4 rồi gấp đôi đến tối đa 4p. Thu hẹp khoảng ba lần, lấy phương án đã thử gần nhất với quỹ, hòa thì ưu tiên không vượt rồi λ nhỏ. Đây là phép tìm gần đúng do danh sách ứng viên thay theo λ. Không cần giả định chỉ báo luôn đơn điệu và không diễn giải λ thành cận đối ngẫu.
2. Lấy số chuyến của đoạn hiện tại từ lựa chọn đó. Nếu chỉ báo vượt ngân sách, co số chuyến theo tỷ lệ ngân sách trên chỉ báo, làm tròn gần nhất với nửa lên. Chặn bởi số chuyến còn. Mốc 10 dùng toàn bộ quỹ còn làm giới hạn và không thêm phụ phí. Trong phép thử bỏ giá trị tồn mốc 4, vẫn lấy cùng hạn mức và phụ phí mở đầu từ bài dự tính đầy đủ, sau đó thay giá trị tại mốc 4 bằng 0. Số chuyến thực dùng có thể khác.
3. Chỉ xét các ngày ở đoạn chốt. Cố định mức nạp qua hai lượt quét, làm tròn chi phí dự báo của mỗi ứng viên tới 10⁻⁶ nghìn đồng. Với mỗi máy và số chuyến, giữ ứng viên rẻ nhất. Ghép bằng quy hoạch động nguyên [P13](../../projects/P13/model.py). Mọi lịch từ danh sách phân tích được theo lựa chọn máy cuối nên phép ghép tối ưu trên danh sách sau làm tròn, với hạn mức của đoạn này. Mỗi ứng viên chỉ lệch tối đa 0,5 × 10⁻⁶, do đó chi phí kỳ vọng của lựa chọn không vượt tối ưu chưa làm tròn trên chính danh sách đó quá 180 × 10⁻⁶ nghìn đồng, nếu bỏ qua sai số tính số thực trong mô hình.
4. Ghi danh sách đã chốt rồi mới lấy lượng có thể phục vụ. Mỗi ngày chỉ có một mục tiêu trên một máy. Khi chuyển đoạn, trừ đúng số chuyến đã thực hiện kể cả chuyến trống. Lịch trống luôn có sẵn, mọi đoạn sau có thể chốt trong ngân sách còn. Bằng quy nạp, không vượt trần 604 trên bất cứ đường cầu nào.

Độ phức tạp của một bảng đoạn với n máy, tối đa m mức tồn, T ngày, r hướng và L = 2ᵀ mẫu ngày là O(r n T m² L) cho nhân ma trận dày. Ghép trong giới hạn b chuyến tốn O(n b (T+1)) sau khi lọc ứng viên. Ở đây T ≤ 4, r ≤ 3. Các ma trận lịch sử được dùng lại trong cùng hồ sơ. Lịch và dấu chốt được giữ trong kho để kiểm tra độc lập.


## Khi nào sửa lượng nạp có tác dụng?

Ví dụ đối nghịch trong [test_kernel.py](test_kernel.py) có một máy sức chứa 39, ban đầu đầy, hai ngày, một chuyến tối đa. Hướng thấp không rút bó nào, trọng số 0,945. Hướng cao rút 39 mỗi ngày, trọng số 0,055. Đơn giá thiếu 12, giá chuyến 25, không phạt sàn. Các trọng số này chỉ dành cho kiểm thử tay.

Nếu không ghé, hướng thấp giữ 78 bó-ngày và hướng cao mất 39 bó. Chi phí bình quân dự báo là 0,945 × 78 + 0,055 × 12 × 39 = 99,45. Nếu giả định máy trống khi ghé ngày cuối, tăng y thêm một bó đội phí giữ theo trọng số thêm 0,945 nhưng chỉ bớt phí thiếu 0,66. Mục tiêu khởi tạo vì thế là 1 và chuyến không đáng đặt.

Tính lại theo phân phối tồn. Hướng thấp vẫn đầy nên đặt y = 39 không làm tăng phí giữ. Hướng cao nhờ ghé mà không hụt. Chi phí mới là 0,945 × 78 + 25 = 98,71. Phép quét sửa đúng đích 39, và bộ phân bổ thay lịch trống bằng một chuyến.

Trong dữ liệu phát triển, ở `p180-w75-c1-s1` giá dự báo sau hai lượt sửa bằng giá trước khi sửa ở mọi mốc sau làm tròn. Có giảm giá ở một số mốc của `p72-w50-c1-s1`, `p180-w25-c1-s1` và `p180-w50-c1-s1`. Chưa so sánh riêng hai nhánh có và không quét trên kết quả thực hiện nên không gán mức tăng số kỳ đạt cho bước này. Các trường `before_micro_k` và `projected_micro_k` là giá tìm có trọng số, đã gồm phụ phí khan hiếm và định giá tương lai khi áp dụng. Chia cho 10⁶ để đưa một giá về nghìn đồng. Không cộng bốn giá tìm, vì các kỳ dự báo sau mỗi mốc chồng lấn nhau.
