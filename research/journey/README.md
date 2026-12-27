# P05 · Khi nào nên hỗ trợ một hồ sơ đang dừng?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận.** Trên 100 hạt xác nhận, tối ưu hai ngày rồi lập lại lịch tăng trung bình 6,24 lượt hoàn tất trong 180 hồ sơ so với không giúp. Tối ưu từng ngày đã đạt 6,15 lượt. Chênh lệch 0,09 có khoảng t 95% từ −0,072 đến 0,252. Chưa đủ bằng chứng rằng lập kế hoạch hai ngày tốt hơn đối chứng này. Nếu phải chọn quy tắc để diễn tập tiếp, nên giữ đối chứng tối ưu từng ngày, đồng thời thử cơ chế dừng khi liên hệ muộn gây hại.

[Giao thức](PROTOCOL.md) · [Kết quả và ngày thua](RESULTS.md) · [Nguồn và phạm vi đã đọc](SOURCES.md) · [Bài tập](EXERCISE.md) · [Bàn giao](HANDOFF.md) · [Khóa trước xác nhận](evidence/lock.json)

## Bài toán nghiệp vụ

Tại giờ 0 và giờ 24, điều phối viên có một phiên 75 phút để nhắn trong ứng dụng, gọi điện hoặc không làm gì. Tất cả hồ sơ đã xuất hiện ngay từ đầu. Số phút chưa dùng của phiên trước không chuyển sang phiên sau. Mục tiêu là tăng số hoàn tất cả hành trình trong 7 ngày. Chi phí được theo dõi riêng. Không gán doanh thu hay lợi ích tiền tệ cho một lượt hoàn tất.

[P05 gốc](../../projects/P05/README.md) chọn một lần với quỹ gộp. Ở đây có người tự đi tiếp trước phiên sau, đổi bước hoặc rút quyền. Bài này tách nhóm được chọn, thời điểm và quyền lập lại lịch. Theo tinh thần [P10](../../projects/P10/README.md), phải so với kết quả nếu không giúp cùng hồ sơ trước khi diễn giải số hoàn tất. Không huấn luyện lại mô hình xác suất từ kết quả. Mọi xác suất là giả định hoặc được sinh từ P05.

| Bước đang dừng | Nhắn, phút | Gọi, phút |
|---|---:|---:|
| 0 · Thông tin | 3 | 7 |
| 1 · Xác minh | 5 | 11 |
| 2 · Xác nhận | 4 | 8 |
| 3 · Kích hoạt | 3 | 6 |

Tối đa một hỗ trợ mỗi hồ sơ trong cả hai phiên. Cần đồng ý, ít hơn hai tiếp cận gần đây, không quá 72 giờ từ lần dừng ban đầu. Nhắn cần mức dùng số từ 0,25. Phí bằng 1,2 nghìn đồng mỗi phút cộng 0,3 cho nhắn hoặc 2,5 cho gọi. Cửa sổ áp dụng tại đầu phiên. Một người có thể thực hiện các việc nối tiếp vì tổng thời lượng đã bị chặn và không có hạn nhỏ hơn trong phiên. Chưa mô hình hóa hủy giữa phiên, lịch nghỉ, yêu cầu mới đến hoặc nhiều nhân viên.

## Thông tin được phép dùng

1. [Bộ sinh](world.py) gọi trực tiếp [P05](../../projects/P05/model.py), giữ chỉ số bước, tuổi dừng, quyền hiện tại, tín hiệu kênh số, xác suất qua bước và hiệu lực dự báo. Kiểm đã qua đúng tiền tố từ bước 0. Hồ sơ có bước k nghĩa là k bước đầu đã xong.
2. [Chính sách](policy.py) chỉ nhận đối tượng Case và quỹ phút. Hàm first không có hạt, nhãn kịch bản hay biến kết quả. Chỉ số hồ sơ phục vụ ghép sổ và phá hòa. Phương án không tự khôi phục số ngẫu nhiên.
3. Môi trường mô phỏng công bố tại giờ 24 đúng hai trường theo hồ sơ, gồm số bước liên tiếp đã xong và trạng thái đồng ý còn hiệu lực. Đây là quan sát sau phương án đầu nên có thể khác giữa các chính sách. Không dùng sổ phản thực để điều phối. Hàm second còn biết ai đã giúp và ai đã được giữ chỗ. Số bước bằng 4 loại khỏi danh sách, còn lại chỉ giúp đúng bước chưa qua đầu tiên.
4. [Bộ chấm](api.py) dùng lại cùng thế giới và một số đều U riêng cho mỗi cặp hồ sơ, bước. Mọi chính sách, cả không giúp, dùng chung U. Một bước thất bại chặn mọi bước sau. Kết quả cuối ngày 7 không cấp cho bộ chọn.

Trong bản ghi, now và later liệt kê [mã hồ sơ, bước đang dừng, kênh], reserved liệt kê [mã hồ sơ, kênh dự phòng]. observed là cặp số bước đã xong và quyền ở giờ 24, final là số bước đã xong ở giờ 168. Danh sách hành động lưu theo mã để đối soát. Ưu tiên FIFO quyết định ai được nhận suất. Trong mỗi phiên, một lịch khả thi có thể dựng bằng cách xếp nối tiếp các suất từ phút 0 theo thứ tự ưu tiên, thời điểm bắt đầu mỗi việc bằng tổng thời lượng của các việc trước đó. Vì trạng thái chốt theo phiên, thay thứ tự thực hiện trong tập đã chọn không đổi điểm mô phỏng.

Đọc [nghiên cứu về thời điểm và tự chọn](SOURCES.md) để thấy vì sao nhóm còn dở vào ngày hai có thể vốn khó hoàn tất hơn. Không so tỷ lệ thô giữa hai nhóm thực sự được liên hệ để kết luận tác động của việc chờ.

## Mô hình theo bước

Gọi pⱼ là xác suất qua bước j khi đã đến bước đó. Đặt ρ = 0,40 + 0,25 × digital và rⱼ = ρpⱼ. Đến giờ 24, từ đầu đoạn chưa hoàn tất, đi qua liên tiếp các bước có Uⱼ < rⱼ. Nếu dừng tại j, biết Uⱼ ≥ rⱼ. Do đó xác suất qua j đến ngày 7 khi không giúp là

**zⱼ = (pⱼ − rⱼ) / (1 − rⱼ).**

Ở phiên đầu dùng zⱼ = pⱼ. Tỷ lệ nâng g của từng kênh và mốc lấy từ (after − pₖ)/(1 − pₖ) của P05 tại bước gốc k. Nếu chuyển bước vào phiên hai, tái sử dụng g nhưng đổi thời lượng theo bước mới. Đặt z′ⱼ bằng zⱼ + (1 − zⱼ)g, chặn vào [0,1]. Lợi ích dự báo của một lần giúp tại j bằng

**vⱼ = (z′ⱼ − zⱼ) × ∏ₛ₌ⱼ₊₁³ pₛ.**

Chẳng hạn còn bước xác nhận có xác suất tăng từ 0,4 lên 0,7 và bước cuối qua với xác suất 0,6. Mức tăng hoàn tất chỉ là 0,3 × 0,6 = 0,18. Hỗ trợ không thay thế xác minh hoặc tự đánh dấu đã xong. Nếu thực hiện ở phiên hai thì ngưỡng so Uⱼ bằng rⱼ + (1 − rⱼ)z′ⱼ. Không bốc lại U cho những người đã biết chưa tiến tiếp.

**Giá trị đặt chỗ.** Xác suất đang dừng tại j vào ngày hai là tích các r từ k đến trước j nhân (1 − rⱼ). Nhân với 0,92 xác suất giữ quyền, nhân vⱼ ở phiên hai rồi cộng qua mọi j. Dự phòng số phút lớn nhất của kênh từ k tới bước cuối. Nếu người đó đã xong hoặc rút quyền, không liên hệ. Cách dự phòng an toàn cho mọi tiến độ nhưng có thể để trống phút khi nhiều người tự đi tiếp.

**Sai dự báo.** Khi chấm, xác suất thật tại bước gốc được nhân với demand ẩn, chặn ở 0,99. Tỷ lệ nâng được nhân với sensitivity ẩn. Kịch bản fast tăng tốc tự đi tiếp. Kịch bản late_harm giảm tác động hỗ trợ muộn, có thể làm một số người vốn tự hoàn tất trở thành bỏ dở. Kịch bản null đặt tác động bằng 0. Xem các hệ số cố định và thứ tự xử lý trong [giao thức](PROTOCOL.md).

## Chính sách và thuật toán

| Phương án | Câu hỏi kiểm tra |
|---|---|
| none | Bao nhiêu người vốn tự hoàn tất? |
| fifo | Chọn người đã dừng lâu nhất trước, lấy kênh tăng nhiều nhất còn đủ phút. |
| rate | Xếp kênh theo mức tăng hoàn tất trên phút cho từng phiên. |
| rolling | Tối ưu riêng quỹ của mỗi phiên, không lập lịch trước cho ngày sau. Đây là đối chứng chính. |
| booked | Tối ưu lịch đặt trước hai ngày, phiên sau chỉ phục vụ những cặp hồ sơ và kênh đặt trước còn hợp lệ. |
| candidate | Cùng lịch đầu và đặt trước với booked. Phiên hai giải lại với quỹ riêng đầy đủ, có thể thay cả người lẫn kênh. |
| timing_now, timing_wait | Cùng danh sách và kênh đủ điều kiện để chờ, chọn trước giờ 0. Liên hệ ngay hoặc chờ 24 giờ và hủy nếu không còn phù hợp. |

Mỗi hồ sơ là một nhóm. Mỗi lựa chọn a có điểm vᵢₐ, chiếm xᵢₐ phút hôm nay hoặc yᵢₐ phút đặt cho ngày mai. Chỉ một trong hai độ dài dương. Gọi Fᵢ(u,v) là tổng điểm dự báo cao nhất của i nhóm đầu với quỹ còn cho phép u, v. F₀ bằng 0. Lấy cực đại của việc bỏ qua và các lựa chọn vừa quỹ.

**Fᵢ(u,v) = max{Fᵢ₋₁(u,v), maxₐ [Fᵢ₋₁(u − xᵢₐ,v − yᵢₐ) + vᵢₐ]}.**

Chứng minh bằng xét lựa chọn của hồ sơ cuối. Nếu có chọn, bỏ đúng một hành động này sẽ thu được nghiệm khả thi trên hàng trước với hai quỹ giảm tương ứng. Nếu phần còn lại chưa tối ưu thì thay bằng nghiệm tốt hơn, mâu thuẫn. Ngược lại ghép mỗi lựa chọn với nghiệm hàng trước không thể liên hệ hai lần cùng người. Dùng toàn bộ hàng trước, không cập nhật tại chỗ. Khi điểm bằng nhau giữ lựa chọn cũ. Lưu dấu theo hàng để truy ngược. Điểm tối ưu làm tròn từng lựa chọn tới một phần tỷ, chỉ tiêu báo cáo dùng xác suất chưa làm tròn.

Với n hồ sơ, A tối đa 4 lựa chọn, quỹ T₀, T₁, thời gian O(nA(T₀+1)(T₁+1)), bộ nhớ truy vết O(n(T₀+1)(T₁+1)) byte cộng hai bảng điểm số nguyên. Phiên riêng đặt một trục bằng 0. Tham lam xếp hạng O(nA log(nA)). Quy hoạch động tối ưu chính xác trên **dự báo đặt chỗ** và tại từng lần lập lại lịch. Dự báo này bỏ qua giá trị kỳ vọng của việc lấp chỗ trống sau khi quan sát, nên không có chứng minh tối ưu cho chiến lược ngẫu nhiên toàn kỳ.

## Phản ví dụ và kiểm tra độc lập

Ba hồ sơ đã tới kích hoạt, mỗi phiên 3 phút, chỉ nhắn vừa quỹ. Mọi p bằng 0,4, U lần lượt là 0,65, 0,25, 0,52. Ngưỡng khi nhắn ngay là 0,55, 0,64, 0,58 và nhắn muộn là 0,70, 0,52, 0,58. Cả ba đều chưa qua ở mốc 24 trên đường không giúp. Hồ sơ 1 vốn tự hoàn tất. Dự báo chọn hồ sơ 1 rồi 0, tăng một lượt. Nếu biết trước U sẽ chọn 2 rồi 0, tăng hai. [Liệt kê 13 lịch](tiny.py) gồm 1 lịch rỗng, 6 lịch giúp một lần và 6 lịch giúp hai người khác nhau. Không đưa phương án biết trước vào nhóm chính sách vận hành.

[Bộ kiểm](check.py) dùng chung bộ sinh, nhưng không gọi run, bộ lập lịch hay bộ giải đang kiểm. Tính lại đường đi từ bước gốc, các lần rút quyền, ngưỡng phản thực, chênh lệch, chi phí và toàn bộ bảng chỉ tiêu. Kiểm mỗi danh sách có mã duy nhất, đúng bước, đủ phút từng phiên, còn quyền, đúng ưu tiên. Với nghiệm tối ưu, tính riêng giá trị tiền tố bằng bảng một chiều có vùng đệm 11 ô chống tràn từ quỹ này sang quỹ kia. Trừ chi phí của những nhóm đã chọn phía sau để lấy đúng ngân sách trên đường truy vết. Tại từng hàng kiểm không có lựa chọn tốt hơn hoặc ưu tiên phá hòa sớm hơn. Không tái sử dụng bảng truy vết gốc.

[Test chính](test_journey.py) và [test giao thức](test_journey_protocol.py) kiểm đủ 100 cặp quỹ nhỏ bằng vét cạn, ca biết trước, ca chờ quá hạn, đổi bước, số hồ sơ rút quyền, tráo nghiệm có cùng hình thức, sửa sổ và thay tương lai. Mẫu số 1.000 giá trị U cách đều cho ví dụ một bước kiểm được 210 qua sớm, 400 qua tự nhiên, 700 khi hỗ trợ muộn và 400 khi hỗ trợ vô hiệu.

## Chạy lại

Từ gốc kho trong môi trường có sẵn, các lệnh dưới đây không ghi đè kết quả.

~~~powershell
.\.venv\Scripts\python.exe -B -m pytest research/journey -q -p no:cacheprovider
.\.venv\Scripts\python.exe -B -m research.journey.cli tiny
.\.venv\Scripts\python.exe -B -m research.journey.cli sample --index 0 --scenario base
.\.venv\Scripts\python.exe -B -m research.journey.cli sample --phase confirm --index 47 --scenario late_harm --full
.\.venv\Scripts\python.exe -B -m research.journey.cli verify
~~~

`sample` chọn chỉ số từ 0 theo thứ tự hạt đã công bố. Thêm `--full` để lấy toàn bộ quyết định, quan sát và kết quả JSON. Đọc số hạt lớn trong CSV dưới dạng chuỗi để giữ đủ chữ số, không dùng số thực của bảng tính. Từ Python nhập `lab` trước rồi gọi `research.journey.api.run(seed, scenario)` và `audit(record)`. [Biên bản](HANDOFF.md) nêu quy trình tạo mới và mã thoát. Không phát lại tạo mới vào thư mục bằng chứng đã có.
