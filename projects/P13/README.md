# P13 • Khi nào nên tiếp quỹ cho máy giả lập, và nạp tới mức nào?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Tự phản biện · Dự báo cầu bằng 0 vẫn cần một chuyến?](../../training/defense/questions.md#p13)**

~~~powershell
python extended.py run P13 --profile small --seed 42
python -m pytest projects/P13 -q
~~~

## Kiến thức cần biết

Người điều phối chốt kế hoạch trước kỳ giả lập. Mỗi máy có thể được bỏ qua hoặc đặt một lượt nạp tới mức chọn trước vào đầu mỗi ngày. Mục tiêu là giảm tổng chi phí quy đổi, đơn vị nghìn đồng trong kỳ. Không được vượt sức chứa hoặc quỹ lượt phục vụ chung. Đối chứng là lịch định kỳ nạp đầy có chọn chu kỳ, pha và số lượt cho từng máy. Tất cả mức tiền, cầu, sức chứa, thời gian và đơn giá đều là giả định nghiên cứu. Không có địa điểm, tuyến, ngày giao dịch hay lịch vận hành thật.

Một bó quy ước bằng 5 triệu đồng. Máy có sức chứa 5 bó, ban đầu còn 2, nhu cầu hai ngày lần lượt là 1 và 4. Một chuyến tốn 3, giữ mỗi bó cuối ngày tốn 1, thiếu mỗi bó tốn 6, không có yêu cầu cuối kỳ. Nếu bỏ qua thì chi phí là 1 + 3 × 6 = 19. Nạp đầy ngay đầu ngày thứ nhất tốn 3 + 4 = 7. Chờ đến ngày thứ hai, nâng tồn lên 4 bó thì chỉ tốn 3 + 1 = 4. Đây là phương án tốt nhất vì muốn không thiếu phải có một chuyến, và không thể giảm tồn cuối ngày thứ nhất dưới 1 bó. Nếu nhu cầu ngày thứ hai thực ra là 5, nạp đến 4 lại kém nạp đầy.

## Đề bài giao cho kỹ sư

Cho n máy và T ngày đánh số từ 0. Mỗi máy i có mã riêng, sức chứa Cᵢ, tồn ban đầu Sᵢ, dự báo từng ngày dᵢₜ và mục tiêu tồn kết kỳ Rᵢ. Mọi lượng đều nguyên không âm. Quỹ B là số chuyến tối đa cho toàn mạng trong kỳ. Chuyến đã đặt tốn F kể cả khi không cần nạp, chi phí giữ một bó một ngày là H và chi phí quy đổi cho một bó thiếu là P. Các giá là số nguyên không âm tính theo nghìn đồng.

Chọn tối đa một chuyến cho mỗi máy trong một ngày. Đặt mức yᵢₜ trong 1 đến Cᵢ nếu có chuyến, quy ước yᵢₜ = 0 khi bỏ qua. Tồn có thể dùng aᵢₜ = max(sᵢₜ, yᵢₜ), với sᵢ₀ = Sᵢ. Cuối ngày còn sᵢ,ₜ₊₁ = max(aᵢₜ − dᵢₜ, 0), thiếu lᵢₜ = max(dᵢₜ − aᵢₜ, 0). Nhu cầu chưa đáp ứng không chuyển sang ngày mai. Gọi L là số chuyến đã đặt, yêu cầu L ≤ B. Tối đa hóa

$$
-FL-H\sum_{i,t}s_{i,t+1}-P\left(\sum_{i,t}l_{it}+\sum_i\max(R_i-s_{i,T},0)\right).
$$

Tồn kết kỳ là mục tiêu mềm để giảm xu hướng rút sạch quỹ ngày cuối. Chi phí thiếu là thước đo chất lượng quy đổi, không phải khoản tiền máy đã chi. Nếu đầu vào hợp lệ, bỏ qua mọi máy luôn khả thi. Không tự nới giới hạn khi dữ liệu sai. Hòa giá trị dự báo ưu tiên ít chuyến hơn. Lịch phải được khóa trước khi mở nhu cầu tương lai.

Nộp JSON gồm danh sách **rows** của các bản ghi **id**, **day**, **target**, điểm dự báo **objective**, trạng thái **status**, cận trên **bound** và sai số **gap** khi có. Báo riêng nhu cầu chưa phục vụ, vốn bình quân cuối ngày, chi phí chuyến và phần thiếu mục tiêu cuối kỳ. Chạy cùng nhu cầu ẩn cho tất cả phương án.

### Đầu vào và thời điểm quan sát

Dùng **model.from_forecast** để thử ma trận riêng. Các trường **ids**, **initial**, **capacities**, **terminal** có n phần tử, **forecast** có n hàng, mỗi hàng có T cột. **visits** là B. Các giá **trip_cost**, **holding**, **penalty** ứng với F, H, P. Mã là số nguyên duy nhất. Miền hỗ trợ có tối đa 1.024 máy, 31 ngày, sức chứa 128 bó, dự báo 10.000 bó mỗi máy mỗi ngày, mỗi hệ số chi phí tối đa 10.000. Trường hợp rỗng có điểm 0. Tồn ban đầu lẫn mục tiêu cuối kỳ không vượt sức chứa. Sai miền hoặc thiếu trường phải dừng.

Dữ liệu sinh tự động có **source** là **simulation**, ngày quan sát cuối **cutoff** = −1, ngày đầu **first_day** = −42. Ma trận **history** lưu 42 ngày trước kỳ, một hàng mỗi máy. Giá trị −1 trong lịch sử nghĩa là chưa biết. Mỗi chỉ số ngày là thời gian tương đối của một thí nghiệm hư cấu. Không ánh xạ mã sang bất kỳ địa chỉ nào. Mốc **tiny** dùng 2 máy trong 3 ngày. Các mốc **smoke**, **small**, **standard**, **stress** lần lượt có 12, 45, 180, 600 máy trong 14 ngày.

## Bài giải tham khảo

[Mã nguồn](model.py) có ba phương án, cùng quỹ lượt B = phần nguyên của nT nhân tỷ lệ cho phép. Mặc định dùng 24 suất trên 100 máy-ngày, F = 25, H = 1, P = 12. Một chuyến đến khi tồn đã đủ vẫn tốn phí nhưng không lấy tiền ra khỏi máy.

1. **baseline** xét từ 0 đến T chuyến mỗi máy. Với k > 0, đặt chuyến ở phần nguyên của jT/k cho j từ 0 đến k − 1, rồi thử tất cả cách dịch vòng trên T ngày. Chọn pha có chi phí dự báo nhỏ nhất cho từng tần suất, nạp đầy mỗi lần. Tối ưu cách chia tổng suất giữa các máy. Đây là một đối chứng định kỳ được phép dùng cùng dự báo.
2. **solve** chọn tự do ngày và mức nạp bằng quy hoạch động. Mỗi trạng thái lưu giá trị tốt nhất của bài toán con và cách truy ngược lịch. Trạng thái OPTIMAL, sai số 0 và cận bằng điểm chỉ áp dụng cho bài toán dự báo với giả định bên trên.
3. **buffered** giữ ngày của solve nhưng tăng mức nạp thêm 2 bó, không vượt sức chứa. Đây là phép kiểm độ nhạy theo dự trữ. Đối chứng định kỳ và lịch dự trữ chỉ báo FEASIBLE trong tập lịch chung.

Để xem lịch dưới nhu cầu tự chọn, gọi **model.replay(data, decision, demand)** với ma trận cầu theo đúng thứ tự mã của dữ liệu. Bộ chấm không thay lịch. Tồn đầu ngày thực tế có thể khác kế hoạch nên số bó nạp bằng phần dương của mức đặt trừ tồn thực tế. Sau mỗi lượt chạy kiểm đẳng thức bảo toàn với tổng tồn ban đầu cộng lượng đã nạp bằng lượng đã phục vụ cộng tồn cuối kỳ. Tỷ lệ đáp ứng để trống nếu tổng cầu bằng 0.

### Vì sao quy hoạch động cho kết quả đúng?

Xét một máy. Dùng hết số bó sẵn có theo thứ tự thời gian để biết phần nhu cầu còn thiếu ở từng ngày nếu không có chuyến. Đưa phần thiếu so với mục tiêu cuối kỳ vào ngày giả T. Đây là mốc để định giá, không được đặt chuyến mới.

Giữa hai chuyến liên tiếp ở ngày t và u, mọi bó nạp ở t mà vẫn dư tới u đều có thể chuyển sang nạp ở u. Ta giảm lượng nạp ngày t đúng bằng phần chưa dùng đó, vẫn phục vụ được toàn bộ các nhu cầu trước u. Khi tới u, nạp tới cùng mức tồn sau chuyến u như cũ. Sức chứa vẫn đủ, chi phí không tăng vì không có phí theo lượng nạp và H ≥ 0. Nếu một chuyến trở nên thừa, bỏ chuyến đó. Vậy tồn tại một lịch tối ưu trong đó mỗi chuyến chỉ bù thiếu đến trước chuyến tiếp theo. Phần tồn có từ trước kỳ có thể đi qua nhiều chuyến, vẫn được theo dõi riêng.

Một bó nạp thêm ở t để bù thiếu ngày v tránh được P và chịu H(v − t), nên lợi ích là P − H(v − t). Tiêu dùng sớm có lợi ít nhất bằng tiêu dùng muộn. Trên đoạn từ t đến trước u, nạp lần lượt vào nhu cầu còn thiếu từ sớm đến muộn trong khi còn chỗ và lợi ích dương. Nếu u = T thì tính thêm nhu cầu dự trữ cuối kỳ. Trừ F để có lợi ích G(t,u). Bỏ đoạn có lợi ích không dương vì quỹ là giới hạn trên.

Với k chuyến, phương án tốt nhất từ ngày t hoặc bỏ qua ngày t, hoặc phục vụ đoạn bắt đầu tại t và giải phần còn lại từ u. Gọi V(t,k) là khoản tiết kiệm tối đa so với lịch trống. Dùng V(t,0) = 0, trạng thái không đạt được có giá trị âm vô hạn.

$$
V(t,k)=\max\left(V(t+1,k),\max_{u>t,\ G(t,u)>0} \{G(t,u)+V(u,k-1)\}\right).
$$

Hòa điểm thì bỏ qua ngày hiện tại trước, rồi ưu tiên u nhỏ hơn. Từ đó có chi phí Aᵢ(k) của từng máy cho từng số chuyến có ích. Máy được xét theo mã tăng dần. Chi phí tối thiểu C(i,b) cho i máy với b chuyến thỏa

$$
C(i,b)=\min_{0\le k\le\min(b,T)}\big(C(i-1,b-k)+A_i(k)\big).
$$

Khởi tạo C(0,0) = 0, trạng thái còn lại là dương vô hạn. Chọn chi phí nhỏ nhất qua b từ 0 đến B và truy ngược. Khi hòa ưu tiên tổng b nhỏ hơn rồi cấp ít lượt hơn cho máy đang xét. Lập đoạn và chọn lịch tốn O(nT³ + nBT) thời gian, bộ nhớ O(nT² + nB + BT), với B được chặn ở nT. Tiền và số bó dùng số nguyên 64 bit, mốc đánh dấu 10¹⁶ lớn hơn mọi chi phí hợp lệ. Không cắt theo thời gian hay làm tròn chi phí. Dự báo số bó và mục tiêu cuối kỳ được làm tròn gần nhất, đúng nửa thì lên, trước khi giải.

### Sinh cầu và chấm độc lập

Mỗi máy có cường độ nền giả lập trong khoảng 2,2 đến 7,4 bó mỗi ngày và sức chứa 15 đến 39 bó, riêng tiny dùng 0,45 đến 1,7 và 2 đến 4 bó. Cầu quá khứ là biến Poisson với hệ số theo pha 7 ngày và một đỉnh mỗi 14 ngày. Độ trễ ghi nhận là 0, 1 hoặc 3 ngày với xác suất 80%, 15%, 5%. Dữ liệu chưa đến cuối ngày −1 bị che, cộng thêm 3% bản ghi bị thiếu ngẫu nhiên. Bộ giải chỉ thấy lịch sử đã che. Dự báo dùng trung bình các ngày cùng pha 14 ngày, bổ sung trọng số tương đương hai quan sát của mức bình quân đã hiệu chỉnh mùa vụ. Mức bình quân này sau khi làm tròn và chặn theo sức chứa là mục tiêu cuối kỳ.

Ở lớp chấm, cường độ dùng 75% bình quân quan sát và 25% bình quân bảy ngày gần nhất, nhân mùa vụ chuẩn hóa. Bổ sung nhiễu lognormal có kỳ vọng 1, theo ngày chung toàn mạng và theo từng máy, độ lệch chuẩn trên thang log lần lượt 0,19 và 0,14. Hệ số **stress_pct** chỉ đổi cường độ ở lớp chấm. Dùng luồng ngẫu nhiên ẩn để rút số bó theo Poisson. Đây là mô phỏng có điều kiện theo lịch sử. Cả ba cách nhận cùng chuỗi cầu trong mỗi phép so.

Lượt phát triển đầu ở small, seed 42 cho chi phí định kỳ 14.840, dự trữ 14.079, tối ưu dự báo 14.858. Đã loại bộ sinh cầu ban đầu vì nó dùng chính dự báo đang được chấm để định ra một phần cường độ tương lai. Với bộ chấm mới độc lập với cột dự báo, các số lần lượt là 14.715, 13.611, 14.500. Hai bộ chấm tạo hai quần thể tương lai khác nhau, không suy ra mức cải thiện thuật toán từ chênh lệch này. [Kiểm thử](test_p13.py) thay đổi dự báo sau khi khóa lịch và yêu cầu nhu cầu, chi phí thực thi không đổi.

[Trình kiểm tra](audit.py) đọc JSON, dựng lại dự báo từ lịch sử, kiểm giới hạn chuyến, sức chứa, thời gian và chi phí từng lượt. Để bác nhãn tối ưu giả, trình kiểm tra giải lại theo trạng thái tồn đầu ngày và số chuyến, thử các mức tồn sau nạp bằng cực tiểu trên đoạn cuối của mảng chi phí. Đó là cách khác với quy hoạch theo đoạn ở bộ giải. Bộ kiểm thử còn vét cạn mọi lịch trên mẫu nhỏ, kiểm nới quỹ, nới sức chứa, mức phạt bằng 0, tồn cuối, chuyến đến khi đã đủ tiền và tệp đã sửa.

### Thực nghiệm phát triển

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Chi tiết 35 lượt](development.csv) dùng 5 seed phát triển từ 42 đến 46, cấu hình standard. Bảng sau tính trung bình trong kỳ 14 ngày. Các cột tiền tính bằng nghìn đồng. Vốn nhàn rỗi là bình quân số tiền còn ở cuối mỗi ngày trên toàn mạng. Chi phí tổng còn gồm phạt thiếu so với mục tiêu cuối kỳ.

| Chính sách | Số chuyến | Thiếu (bó) | Đáp ứng | Vốn nhàn rỗi | Vận chuyển | Tổng chi phí |
|---|---:|---:|---:|---:|---:|---:|
| Định kỳ | 524,6 | 1.036,8 | 91,69% | 10.564.214 | 13.115 | 57.114,0 |
| Tối ưu dự báo | 604,0 | 1.396,6 | 88,81% | 6.865.714 | 15.100 | 54.347,2 |
| Thêm 2 bó | 604,0 | 1.046,2 | 91,64% | 7.921.000 | 15.100 | 52.245,2 |

Chi phí dự báo tối ưu thấp nhất, nhưng khi mở dữ liệu ẩn, thêm 2 bó có chi phí thấp hơn ở 4 trong 5 lượt. Cách tối ưu giảm tồn mạnh và tăng số bó thiếu so với định kỳ. Nếu chất lượng phục vụ là ưu tiên, phải đặt ngưỡng phục vụ và kiểm lại. Sai số tuyệt đối trung bình của dự báo theo pha là 2,03 bó mỗi máy-ngày, so với 2,08 của dự báo bình quân lịch sử. Khác biệt nhỏ này chưa chứng minh giá trị vận hành.

Bảng tiếp theo dùng chênh lệch **chi phí định kỳ trừ chi phí tối ưu dự báo**, tính bằng nghìn đồng. Số âm nghĩa là phương án tối ưu dự báo tốn kém hơn khi chấm. Từng hàng chỉ đổi một điều kiện so với mặc định.

| Điều kiện | Trung bình | Độ lệch chuẩn mẫu | Tệ nhất | Số lần tốt hơn |
|---|---:|---:|---:|---:|
| Mặc định | 2.766,8 | 2.582,6 | 8 | 5/5 |
| Giảm một nửa suất | −459,0 | 1.328,5 | −2.070 | 2/5 |
| H = 3 | 18.005,2 | 2.307,7 | 15.677 | 5/5 |
| Cường độ còn 60% | 9.985,4 | 635,7 | 9.398 | 5/5 |
| Cường độ lên 160% | −7.818,0 | 2.276,3 | −10.475 | 0/5 |
| F = 100 | −417,2 | 1.318,0 | −2.687 | 2/5 |
| P = 40 | −18.836,2 | 9.703,5 | −28.530 | 0/5 |

Trên cấu hình mặc định, khoảng t hai phía 95% của trung bình chênh lệch theo cặp xấp xỉ từ −440 đến 5.973 nghìn đồng, giả sử các chênh lệch độc lập và gần chuẩn. Mẫu nhỏ nên đây chỉ là chỉ báo biến thiên trong mô phỏng. Dãy phát triển tách khỏi bộ đánh giá cuối.

[Đo bước phân bổ](timing.json) trên cùng bảng chi phí của seed 42. Chỉ thay vòng lặp cấp suất Python bằng phép lấy cực tiểu trên cửa sổ NumPy, giữ nguyên phân bổ và điểm −34.392. Sau một lần làm nóng, trung vị sáu lần đo xen kẽ giảm từ 104,34 xuống 7,44 mili giây. Giữ bản NumPy, bản vô hướng nằm trong [study.py](study.py) để đối chiếu. Trong năm lượt mặc định, riêng bước giải chính mất trung bình 14,9 mili giây. Thời gian cả lượt theo nhật ký cao nhất 0,144 giây khi làm tròn lên, RAM tiến trình đỉnh 86,43 MiB trên máy đo. Không suy ra cam kết hiệu năng hay phân vị từ vài lượt.

Tái tạo từ gốc trên PowerShell, mỗi lần ghi thư mục mới trong **runs**.

~~~powershell
$env:PYTHONPATH = "src"
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
python -m projects.P13.study
python extended.py run P13 --profile standard --seed 42 --set stress_pct=160
~~~

## Thí nghiệm tự làm

Thêm giới hạn số chuyến cho từng ngày và cho phép một ngày giả lập không có chuyến. Hãy tạo ví dụ trong đó hai máy đều cần phục vụ ngay nhưng chỉ một máy được chọn, chứng minh tại sao chia quỹ theo tổng số chuyến không còn đủ. Giữ cách chấm ẩn và so với vét cạn trên hai máy, ba ngày bằng **python -m pytest projects/P13 -q** sau khi bổ sung ca kiểm thử. Chấm 30 điểm cho mô hình và bảo toàn tồn, 30 cho giải đúng mẫu nhỏ, 20 cho kiểm tra độc lập phát hiện lịch sai và 20 cho báo cáo về thiếu tiền lẫn phí. Không đạt nếu lịch dùng trước cầu tương lai hoặc tự tăng giới hạn.

## Thực tế triển khai

Đây là bài toán tồn kho hư cấu. Chưa có cấu trúc mệnh giá, cam kết mức phục vụ, giới hạn nhân sự trong ngày, đường đi, thời gian vận chuyển, giá vốn thực hoặc yêu cầu an toàn vận hành. Giả định một chuyến có giá cố định và có thể nạp tới mọi mức trong sức chứa là điều kiện quan trọng của chứng minh. Khi chi phí theo lượng hay mức phục vụ trở thành ràng buộc cứng, cần dựng lại bài toán.

Muốn đánh giá nghiệp vụ cần dữ liệu tổng hợp đã được phép sử dụng, thời điểm quan sát tồn, yêu cầu rút kể cả phần từ chối, chi phí đã đối soát và cờ gián đoạn. Chỉ quan sát tiền rút thành công sẽ làm dự báo thấp ở các kỳ thiếu tiền. Nên kiểm định cuốn chiếu trên các giai đoạn khác nhau, theo dõi tỷ lệ đáp ứng và sai số dự báo. Khi thiếu dữ liệu, sai lệch tăng hoặc chất lượng phục vụ giảm dưới ngưỡng do người phụ trách đặt, dừng đề xuất và giữ quy trình hiện hành. Mã không điều khiển thiết bị hay thực hiện vận chuyển.
