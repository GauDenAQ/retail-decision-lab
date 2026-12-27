# Phương pháp và giới hạn của phép so lịch

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Tách tác động của ngày bắt đầu

Một kỳ có 180 máy, 14 ngày và 604 suất cho toàn mạng. Một bó tương ứng 5 triệu đồng giả định. Các hệ số tiền dưới đây tính bằng **nghìn đồng**. Đầu ngày còn S, đặt mức Y nếu ghé và 0 nếu bỏ qua, thấy A = max(S,Y) rồi phục vụ B = min(A,D) khi có cầu D. Tồn cuối H = A − B và lượng không phục vụ U = D − B. Đặt một chuyến đến mức thấp hơn tồn vẫn tốn phí và không được rút bớt số bó. U mất ngay.

Bộ lập lịch chỉ nhận dữ liệu đầu kỳ từ bộ sinh P13, lịch sử 42 ngày có ô thiếu, dự báo học từ lịch sử, tồn còn lại và quan sát A, B của cửa sổ vừa qua. Khi A = B, chỉ biết D ≥ A. Bộ ước lượng Poisson dùng xác suất đuôi thay vì coi B là đủ cầu. Quan sát A = 0 không cho thêm thông tin về cầu. Kế hoạch đầu của mỗi phương pháp được cam kết trước khi sinh cầu. Các đề xuất phần còn lại được xem lại vào đầu ngày 4, 7, 10. Khi sửa, lịch mới thay toàn bộ phần chưa làm. Kể cả khi không thay đổi chuyến, mỗi lần sửa vẫn tốn 100 cho cả mạng.

**So sánh công bằng nhất** là cùng quy tắc sửa và cùng giá tìm, chỉ thay đoạn 0–3. Khi sửa, các lịch mới đều bắt đầu việc chọn lại từ phương án trống, tránh đưa một lịch dự phòng cũ của riêng một nhóm vào bộ chọn sau mốc 4. Số chuyến đã dùng, tồn và quan sát sau ngày 3 có thể khác, đó là hệ quả của lựa chọn đầu kỳ. Đồng thời giữ các lịch cũ để xem kết quả chỉ do một đối chứng yếu hay còn có giá trị so với phương án đã dùng.

Mô hình cầu giả lập có yếu tố ngày chung và hệ số máy. Ở cùng hạt, tuần đầu của cảnh giảm liên tục và cảnh bật lại trùng chính xác. Do cả hai chỉ nhìn dữ liệu đến hết ngày 6 khi chốt lần thứ ba, đề xuất lúc đó và các quyết định thực hiện tới hết ngày 9 cũng phải trùng. Dù dự phòng không đọc nhãn, việc chọn mốc tuần và mức 150% phản ánh hiểu biết của nhà thiết kế về cấu trúc bài thử. Không xem đây là dự báo sớm một cú sốc thật.

## Tối ưu đoạn bốn ngày trong một danh sách hữu hạn

Đánh số từ 0 đến 3. Có 16 mẫu đặt hoặc bỏ qua chuyến. Với mỗi mẫu có chuyến, xét lượng cầu cần từ lần ghé tới sát lần ghé tiếp, hoặc tới ngày 3 nếu đó là lần cuối. Xếp 128 tổng cầu của khoảng này, lấy hạng chung cho các khoảng của một máy, chặn vào [1, sức chứa]. Chọn lần lượt tám hạng đã công bố và một phương án nạp đầy mọi chuyến. Cộng thêm mẫu trống và mẫu tham chiếu được 15 × 9 + 2 = 137 ứng viên trên mỗi máy, có thể trùng nhau.

Tổng giá tìm cho máy i và một lịch x là Jᵢ(x). Mỗi ứng viên được chấm với đúng chuyển tồn, trên 128 đường từ lịch sử và 128 đường được co quanh dự báo về mức 40%. Phí chuyến 25, phí giữ cuối ngày 1, phạt thiếu trên đường gốc p, trên đường co là 12. Dùng tổng trên 256 đường. Không áp giá sàn cuối kỳ ở ngày 3. Trọng số hai nhóm bằng nhau chỉ là lựa chọn thiết kế, không phải ước lượng xác suất thị trường. Ở ba lần sửa, cả năm kiểu mở đầu dùng chung bộ giải sau mốc theo mức p và quy tắc dự phòng tương ứng. Chúng vẫn tính phí thiếu 12 và hụt sàn cuối kỳ 12 khi chấm thực nghiệm.

Với k chuyến, chỉ cần giữ lịch x của máy i có Jᵢ nhỏ nhất, ký hiệu giá tương ứng là Mᵢ(k). Lịch còn lại có cùng số chuyến và chi phí lớn hơn không thể cải thiện tổng, vì giới hạn duy nhất giữa máy là số chuyến. Gọi Vᵢ(b) là chi phí nhỏ nhất cho i máy với đúng b chuyến. Đặt V₀(0) = 0, các giá trị còn lại ban đầu bằng vô cực. Khi thêm máy thứ i, thử k từ 0 đến min(4,b).

```text
Vᵢ(b) = minₖ [ Vᵢ₋₁(b−k) + Mᵢ(k) ].
```

Mỗi nhánh ghép là một lịch hợp lệ. Mọi lịch hợp lệ trong danh sách cũng tách được theo số chuyến của máy cuối, nên không mất phương án. Lấy min từ 0 đến số chuyến bốn ngày của lịch tham chiếu. Vì từng máy đều có đoạn cũ trong danh sách, tổng J không thể tăng so với đoạn cũ. Giới hạn chi phí này chỉ bảo vệ **giá tìm bốn ngày trên các đường dự báo**. Nó không đảm bảo tốt hơn sau khi biết nhu cầu 14 ngày. Việc cắt tại mốc sửa còn có thể làm lịch thiếu tồn chuyển tiếp, phải nạp dồn sau mốc 4.

Giá tìm p không thay giá chấm. Bộ chấm tính D₀ = 25V + H + 100J, với V là số chuyến và J là số lần sửa. H cộng dồn bó tồn cuối từng ngày. Chi phí chính C = D₀ + 12U. Chỉ tiêu bổ sung là C + 12G với G là thiếu mục tiêu tồn kết kỳ. Cả ba tính cho toàn mạng, đủ 14 ngày, kể cả kỳ hụt phục vụ. Đơn giá thiếu hòa vốn của phương án mới so với cũ là chênh bình quân D₀ chia cho số bó thiếu giảm bình quân. Nếu mẫu số âm, phương án mới chỉ rẻ hơn ở **phía dưới** ngưỡng. Nếu bằng 0, so ngay D₀. Mọi phép thay giá đều giữ nguyên lịch.

## Trần phục vụ nếu biết trước nhu cầu

Chỉ khối hậu kiểm [oracle.py](oracle.py) có quyền xem cầu toàn kỳ để tính cận. Với lịch ghé đã biết, nạp đầy không làm giảm lượng phục vụ hôm nay hay giảm tồn sang ngày sau. Vì mục tiêu riêng ở đây chỉ là số bó không phục vụ, luôn có phương án tốt nhất nạp đầy mỗi lần ghé. Giới hạn này không dùng để ước lượng chi phí vận hành của chính sách thật.

Trong đoạn từ t tới trước u không có chuyến tiếp theo, nếu đã nạp đầy ở t thì số bó mất bằng phần dương của tổng cầu đoạn trừ sức chứa. Trước chuyến đầu dùng tồn đầu kỳ thay sức chứa. Với từng máy, thử mọi vị trí của chuyến đầu và chuyến kế tiếp rồi ghép các đoạn theo đúng số chuyến. Nhờ lượng mất không chuyển ngày và mức nạp về đầy, không cần nhớ tồn trước mỗi lần đặt. Ghép toàn mạng theo số chuyến như công thức trên, sau đó lấy giá trị nhỏ nhất với không quá b chuyến.

Một kỳ đạt 98% khi và chỉ khi tổng mất không vượt phần nguyên của tổng cầu chia 50. Đọc vị trí đầu tiên thỏa điều kiện trên đường cận để tìm số chuyến cần ít nhất nếu biết trước. Nếu đến cả lịch nạp đầy mỗi ngày vẫn trượt, ghi thiếu kể cả không bị giới hạn chuyến. Nếu đã chốt một đoạn thì phát lại đúng đoạn, trừ số chuyến dùng, cộng số bó mất không thể lấy lại và tối ưu chỉ phần còn lại. Một cận với tiền tố đã chốt không phải cận cho mọi cách mở đầu.

## Cái giá tối thiểu của việc không thấy tuần hai

Xét riêng một máy. Hai đường cầu Q (tiếp tục thấp) và R (bật lại) có cùng tuần đầu và dùng chung lịch đến hết ngày 9. Viết Qₜ, Rₜ là **cầu đã sinh**, không phải mức trung bình. Có ngày Qₜ > Rₜ do nhiễu. Ký hiệu

```text
Bₜ = tổng của max(0, Qᵤ − Rᵤ) với 7 ≤ u < t.
```

Đầu ngày 7, tồn hai bên bằng nhau. Nếu tồn bên Q kém bên R không quá Bₜ, sau khi nâng lên cùng mức đích, lượng khả dụng cũng kém không quá Bₜ. Trừ cầu, rồi lấy phần dương, độ kém tối đa chỉ tăng thêm max(0, Qₜ − Rₜ). Quy nạp cho ngày 7–9.

Vì lượng khả dụng bên R ít nhất bằng Rₜ − Uᴿₜ, tồn cuối bên Q thỏa

```text
Hᑫₜ ≥ max(0, Rₜ − Uᴿₜ − Qₜ − Bₜ)
    ≥ max(0, Rₜ − Qₜ − Bₜ) − Uᴿₜ.
```

Cộng cho mọi máy trong ba ngày. Nếu R đạt 98%, Uᴿ trong khối còn bị giới hạn bởi phần nguyên của tổng cầu R chia 50, trừ số mất không tránh khỏi ở các ngày ngoài khối do nhu cầu một ngày vượt sức chứa. Thế vào bất đẳng thức cho mức tồn Q bắt buộc trong ba ngày. Đây là cận cho **lượng tồn**, không phải khoản tăng thêm so với lịch khác. Không cộng cận vào chi phí đã tính.

Ví dụ máy có 2 bó ở ngày 7, cầu Q rút 2 rồi 0 còn R rút 0 rồi 2. Không ghé, cả hai đều đủ cầu và bên Q không còn tồn cuối ngày nào. Bỏ Bₜ trong công thức sẽ đòi 2 bó-ngày vô lý. Kiểm thử có cả phản ví dụ này và vét cạn các chuỗi nhị phân ba ngày.

## Các nguồn dùng lại trong kho

- [P13](../../projects/P13/model.py) cho quy ước đặt và phát lại chuyến.
- [Dự báo từ lịch sử](../../studies/inventory/forecast.py) tạo 128 đường bằng dãy hạng cố định, không sinh hạt mới.
- [Quy tắc quan sát](../../pilots/refill/policy.py) và [môi trường chấm](../../pilots/refill/engine.py) phân tách cầu ẩn khỏi số đã phục vụ.
- [Bộ giải mức phục vụ](../service_level/planner.py), [giá chấm](../service_level/scoring.py) và [giao thức cũ](../service_level/PROTOCOL.md) xác định điều kiện so sánh.
