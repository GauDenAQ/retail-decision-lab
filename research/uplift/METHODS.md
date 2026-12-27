# Từ nhật ký ngẫu nhiên đến một danh sách có ngân sách

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Quy tắc đã chốt](PROTOCOL.md) · [Chạy và đọc kết quả](README.md) · [Bài tập](EXERCISE.md)

## Câu hỏi cần trả lời

Hai khách có cùng lãi đóng góp 100 nghìn đồng nếu duy trì hoạt động. Người thứ nhất có nguy cơ rời bỏ 95%. Hướng dẫn số chỉ nâng xác suất duy trì từ 5% lên 6%. Lợi ích tăng thêm là 1 nghìn, trừ phí 4 nghìn còn **−3 nghìn**. Người thứ hai có nguy cơ 50%. Cùng hành động nâng xác suất duy trì từ 50% lên 60%, còn **+6 nghìn** sau phí. Rủi ro lớn nhất có thể đi cùng cơ hội giữ chân kém nhất.

Bài toán nhiều can thiệp với chi phí khác nhau được thảo luận trong [Zhao và Harinen](https://arxiv.org/abs/1908.05372). Ở đây chỉ xét hai gói cố định, mỗi khách nhiều nhất một gói. Phí biết trước, kể cả khi khách không phản hồi. Không có tương tác giữa khách, chi phí chờ, giới hạn lịch tư vấn hoặc quyền lựa chọn ngày tùy ý. Gói ngày 1 và gói ngày 7 khác nhau cả kênh lẫn thời điểm. Từ hai gói này không tách riêng được tác động của sáu ngày chờ. Các mốc 60 và 90 cùng tính từ ngày chốt.

## Dữ liệu và mốc có hiệu lực

[simulate.py](simulate.py) sinh từng kỳ một lần bằng [bộ sinh chung](../../src/retail_lab/world.py). Một hạt xác định các luồng độc lập cho hồ sơ, phân công và trễ ghi nhận ở từng kỳ. Thu nhập, số dư, mức hoạt động và chi tiêu có tương quan. Hoạt động kỳ trước được sinh bằng cách cộng nhiễu chuẩn trung bình 0,16, độ lệch chuẩn 0,19 vào hoạt động hiện tại rồi chặn trong [0,1]. Đây là một lát cắt có lịch sử ngắn, chưa phải chuỗi giao dịch dọc của cùng người qua ba kỳ.

| Kỳ | Ngày chốt | Số hồ sơ gốc | Khoảng mã trước lọc | Xác suất khuyết mức quen số | Ngày có nhãn |
|---|---:|---:|---|---:|---|
| Học | −240 | 32.768 | 0–32.767 | 8% | −150 đến −145 |
| Chọn hệ số phạt | −120 | 8.192 | 32.768–40.959 | 15% | −30 đến −25 |
| Đánh giá | 0 | 4.096 | 40.960–45.055 | 24% | 90 đến 95 |

Ngày là số nguyên tương đối theo lịch. Chỉ giữ hồ sơ đủ điều kiện ở từng kỳ trước khi ngẫu nhiên hóa. Không dùng thông tin của người không đủ điều kiện để khớp mô hình. [schema.py](schema.py) kiểm loại, kích thước và khoảng hợp lệ. Tên trường bên dưới là tên Python.

| Trường | Định nghĩa và quyền sử dụng |
|---|---|
| day, uid | Mốc chốt và mã duy nhất. Mã chỉ để sắp ổn định và chia gấp trong kỳ học. |
| consent, recent | Phải đồng ý và có 0 hoặc 1 lượt tiếp cận gần đây. Không giả định đây là bằng chứng tuân thủ pháp lý. |
| level, decline | Chỉ số hoạt động trong [0, 0,65] và mức giảm ít nhất 0,08. Tổng không quá 1. |
| segment, digital | Phân khúc tổng hợp 0, 1 hoặc 2 và mức quen số trong [0,1]. Chỉ digital cho phép khuyết. |
| spend, margin | Chi tiêu tháng và lãi đóng góp giả định kỳ 90 ngày, cùng đơn vị nghìn đồng. Lãi là $m_i=70+\min(200,0{,}009\,spend_i)$. Không gộp chi tiêu vào lợi nhuận. |
| arm, probability | Một nhánh nhận thực tế và ba xác suất thiết kế. Chỉ có trong nhật ký thử nghiệm. |
| y, observed | Một chỉ báo còn hoạt động cả ở ngày 60 và 90, kèm ngày biết kết quả. Trễ thêm 0–5 ngày. |
| true_x, demand, shared_u, draw, delay | Chỉ bộ sinh và bộ chấm được giữ. Không truyền vào hồi quy hoặc phân bổ. |

Mức quen số khuyết độc lập theo xác suất riêng từng kỳ. Mô hình điền 0,5 cố định, thêm cờ khuyết, không học giá trị điền từ tương lai. Phân công dựa trên trường quan sát. Ở nhóm dưới 0,5, nhóm từ 0,5 và nhóm khuyết, xác suất (không hỗ trợ, số ngày 1, hẹn ngày 7) lần lượt là (0,35, 0,15, 0,50), (0,35, 0,50, 0,15) và (0,40, 0,30, 0,30). Ghi rõ xác suất để tránh đối chiếu thô các nhánh có cơ cấu khác nhau.

Cơ chế phản hồi dùng [hàm potential của P10](../../projects/P10/learning.py). Chỉ số hoạt động, mức giảm, độ quen số chưa che, mức mệt mỏi và phân khúc quyết định log-odds đối chứng. Lợi ích của hai gói được cộng vào log-odds theo hai công thức khác nhau. Độ nhạy ẩn nhân vào phần tăng có nhiễu riêng từng khách và một thành phần chung mỗi kỳ. Thêm $0{,}00028\,day$ vào log-odds nền. Ba môi trường tương lai dùng lại hồ sơ, tiền đề, phân công và nhiễu. Để mô phỏng cú sốc, trừ 0,8 vào log-odds của hai gói sau chốt. Để mô phỏng tác động rỗng, đặt phần tăng bằng 0. Thay đổi phân phối đã được giả định, chưa bao quát việc khách tự chọn nhận trợ giúp hay dịch chuyển do chính sách.

## Hai cách học và một bước chọn

[learn.py](learn.py) chỉ lấy đặc trưng quan sát được. Vector $z$ có tám cột gồm hằng, mức hoạt động, độ quen số, mức giảm, số tiếp cận gần đây, phân khúc, tích hoạt động với độ quen số, cờ khuyết. Các hệ số đổi thang cố định theo [design](../../projects/P10/learning.py). Chỉ định điều trị được biết khi học, tuyệt đối không đưa nhánh của kỳ đánh giá vào $z$. Chi tiêu đã được dùng để tính lãi đóng góp và không là cột bổ sung của hồi quy.

**T** khớp ba logistic riêng theo nhánh, theo ý tưởng T-learner trong [Künzel và cộng sự](https://arxiv.org/abs/1706.03461). Dùng bộ giải Newton của P10 với phạt đường chéo cho tất cả hệ số, phần hằng nhận 0,01. Có ba mức phạt cho các hệ số còn lại. Quá trình chọn áp dụng cùng một mức cho cả ba nhánh. Dự báo chênh là hiệu hai xác suất. Cách làm dễ giải thích và phù hợp với cơ chế sinh gần logistic của P10. Mỗi nhánh chỉ học từ người được phân công vào nhánh đó.

**R** dùng ý tưởng hồi quy phần dư trong [Nie và Wager](https://arxiv.org/abs/1712.04912). Sau đây là phép mở rộng tuyến tính của nhóm sang hai tương phản với đối chứng cố định. Gọi $D=(1[A=1],1[A=2])$, $e=(e_1,e_2)$ là xác suất thiết kế, $g(X)=E[Y\mid X]$ và $\tau_j(X)=E[Y(j)-Y(0)\mid X]$. Dưới ngẫu nhiên hóa có điều kiện,

$$
E[Y-g(X)\mid X,A]=(D-e)^\top \tau(X).
$$

Để thấy điều này, viết $E[Y\mid X,A]=\mu_0(X)+D^\top\tau(X)$ rồi lấy trung bình theo $A$ và trừ. Ma trận hiệp phương sai của $D$ khi biết $X$ là $\operatorname{diag}(e)-ee^\top$ với định thức $e_0 e_1 e_2$. Khi một nhánh mất xác suất, hai hiệu ứng có thể không tách được.

Ước lượng $g$ bằng hồi quy logistic phạt 8, năm gấp theo phần dư mã khi chia 5. Mỗi nhãn nằm ngoài phép khớp dự đoán chính nó. Tối thiểu hóa

$$
\sum_i \left[y_i-\widehat g_{-k(i)}(x_i)
-\sum_{j=1}^2 (1[A_i=j]-e_{ij})\,z_i^\top b_j\right]^2
+\sum_{j=1}^2 b_j^\top\Lambda b_j .
$$

Giải hệ phương trình chuẩn cho đồng thời 16 hệ số. Phần hằng phạt 0,01, còn lại theo lưới trong giao thức. Ghép $z_i^\top b_j$ với xác suất đối chứng logistic phạt 8, chặn kết quả trong [0,1] để tính lãi và đánh giá xác suất. Bước tuyến tính hóa, phạt và chặn có thể gây sai lệch. Không suy diễn bảo đảm tốc độ hội tụ của bài gốc cho mô hình này.

**Chọn**. Với từng bộ tham số của từng họ, tối ưu danh sách trên hồ sơ kỳ −120 rồi tính AIPW của danh sách bằng nhật ký kỳ đó. Chọn riêng từng họ, lấy giá trị cao nhất, ưu tiên phạt nhỏ hơn nếu hòa. Không dùng điểm đã tối đa hóa để báo thành tích. Kỳ 0 độc lập với hai kỳ trước. Hồi quy xác suất trung gian cho phép đo AIPW là ba logistic phạt 8, khớp trên kỳ học và giữ nguyên cho cả hai họ. Một mô hình hằng đơn giản để so xác suất dùng tần suất mỗi nhánh trong kỳ học, có trọng số nghịch xác suất phân công.

Khác biệt về biến ẩn, đặc trưng thiếu và dạng hàm làm các bộ ước lượng sai theo cách khác nhau. Chồng lấp tốt trong một kỳ vẫn không bảo đảm rằng hiệu ứng sẽ ổn định sang kỳ kế tiếp.

## Một người, nhiều gói, một quỹ

Với người $i$, điểm dự báo nghìn đồng là

$$
g_{ia}=m_i(\widehat p_{ia}-\widehat p_{i0})-c_a,
\qquad (c_0,c_1,c_2)=(0,4,12).
$$

[allocate.py](allocate.py) chọn đúng một hành động trong 0, 1, 2. Làm tròn $1000g_{ia}$ về đồng bằng quy tắc gần nhất, hòa chọn số chẵn trên biểu diễn số thực máy. Mỗi đơn vị quỹ là 4 nghìn đồng, nên các phí chiếm 0, 1 hoặc 3 đơn vị. Với $b$ đơn vị còn được dùng và $v$ là điểm nguyên,

$$
F_i(b)=\max_{a:\ c_a/4\le b}\{F_{i-1}(b-c_a/4)+v_{ia}\},
\qquad F_0(b)=0.
$$

Mọi nghiệm của $i$ người có đúng một lựa chọn cho người cuối. Bỏ lựa chọn này, phần còn lại khả thi trong bài toán trước với quỹ đã trừ. Ngược lại, ghép nghiệm tốt nhất của bài trước với lựa chọn đó cho một nghiệm khả thi. Suy ra công thức đạt tối ưu trên điểm nguyên bằng quy nạp. Hai nhánh đều phải đọc **lớp cũ**, nếu không có thể dùng cùng người hai lần. Sắp theo mã tăng dần, giữ nghiệm hiện có nếu hòa, cập nhật nhánh ngày 1 trước ngày 7. Không cưỡng bức dùng hết quỹ. Kiểm lại bằng quy hoạch động theo **mức chi đúng bằng** với các trạng thái không đạt được bằng âm vô cực, sau đó lấy lớn nhất trên mọi mức chi.

Đặt $L=\min(3n,\lfloor B/4\rfloor)$. Thời gian $O(n\log n+nL)$ kể cả sắp xếp. Truy vết dùng $n(L+1)$ byte cộng hai dãy điểm và các mảng tạm $O(L)$. Bài này giới hạn 64 triệu ô truy vết. Không suy rộng cách giải sang hàng triệu khách. Mỗi liên hệ làm sai số làm tròn tối đa nửa đồng so với số thực trước làm tròn, bỏ qua sai số chấm động trên biên. Với tối đa 768 liên hệ, một danh sách sai khác tối đa 384 đồng. So nghiệm tối ưu làm tròn với tối ưu chưa tròn mất tối đa 768 đồng do cộng hai sai số này. Sai số dự báo phản hồi là nguồn khác và có thể lớn hơn nhiều.

Đối chứng tham lam xếp các cặp người và gói theo lãi ròng làm tròn chia phí, mỗi lần lấy cặp còn đủ quỹ, chưa dùng người và còn lãi dương. Một người với hai lợi ích ròng 5 và 12, hai phí 4 và 12, quỹ 12 cho phản ví dụ. Tỷ số 5/4 lớn hơn 12/12, nhưng lấy gói đầu chặn cơ hội đạt 12. Đây là chi phí đã được trừ để tính lợi ích ròng rồi được dùng làm trọng số công suất. Không trừ lần hai vào điểm.

Nghiên cứu [Zhou, Athey và Wager](https://arxiv.org/abs/1810.04778) đặt vấn đề học chính sách nhiều hành động từ nhật ký có ràng buộc. Trong bài này, học xác suất và tối ưu một danh sách là hai khâu tách biệt. Khoảng mất cơ hội là hiệu điểm lý tưởng biết xác suất thật với danh sách đang chấm. Chỉ bộ chấm được tính mốc lý tưởng bằng điểm số thực trước làm tròn. Mốc đó có lợi thế biết thông tin ẩn và không dự đoán trước kết quả Bernoulli cá nhân.

## Đánh giá bằng một kết quả quan sát

Cho $q_{ia}$ là xác suất dự báo trung gian đã khóa, $A_i$ là nhánh phân công theo $e_{ia}$ và $Y_i$ là kết quả quan sát duy nhất. [off_policy.py](off_policy.py) áp dụng dạng hiệu chỉnh sai số của [Dudík, Langford và Li](https://arxiv.org/abs/1103.4601). Với các hàng không được chính sách chọn, chênh đóng góp bằng đúng 0. Với mọi hàng,

$$
Z_i(a)=q_{ia}+\frac{1[A_i=a]}{e_{ia}}(Y_i-q_{ia}),\qquad
\widehat V(\pi)=\sum_i\{m_i[Z_i(\pi_i)-Z_i(0)]-c_{\pi_i}\}.
$$

Xác suất $e_{ia}$ là xác suất thiết kế đã biết. Kỳ vọng của hạng hiệu chỉnh khi đã biết hồ sơ và dự báo bằng $p_{ia}-q_{ia}$ nếu phân công độc lập với kết quả tiềm năng và hành động có xác suất dương. Các quyết định cùng lô phụ thuộc nhau qua quỹ, nên điều kiện hóa trên **cả danh sách đã chốt** trước khi mở nhật ký. Không dùng cùng nhãn để vừa chọn vừa công bố giá trị của chính sách. Với $q=0$ thu được IPW. Bỏ hạng hiệu chỉnh thu được phép dự báo trực tiếp từ bộ trung gian. Dự báo này có thể khác dự báo của chính sách vì hệ số phạt và cách học có thể khác.

**Giới hạn của phép lấy kỳ vọng.** Các công thức trên và phương sai trong bộ kiểm lấy kỳ vọng theo phân công gốc, trước khi biết mọi ô có người hay chưa. Chỉ xét những nhật ký qua kiểm đủ ô sẽ thay đổi phân phối. Ví dụ một tầng có ba người giống nhau, xác suất nhận hướng dẫn số theo thiết kế là 1/2. Khi ép cả ba nhánh đều có người, mỗi người nhận hướng dẫn số với xác suất 1/3. Với lãi đóng góp 160 nghìn, tác động bằng 1, phí 4 nghìn và dự báo trung gian 0, kỳ vọng có điều kiện của IPW chỉ là $160/(3\times0{,}5)-4=102{,}67$ nghìn thay vì 156 nghìn. [Phản ví dụ RDL-91](../../quality/uplift_review/test_rdl91.py) duyệt đủ sáu hoán vị. Vì vậy gặp ô trống phải dừng và báo, không loại hạt rồi bốc đến khi qua. Giữ cố định số người từng tầng của tập phát triển, cộng xác suất bỏ trống từng ô cho cận trên $1{,}65\times10^{-29}$ đối với sự kiện thiếu ít nhất một ô theo [đối chiếu RDL-91](../../quality/uplift_review/README.md). Không dùng cận này cho cỡ mẫu khác.

Điểm tiền dùng tổng, không chia theo số lượt khớp. Phí biết chắc được trừ đúng một lần. Quỹ thử nghiệm giả lập và quỹ áp dụng giả định tách riêng. Không coi chi phí nhật ký là chi phí chính sách, cũng không cộng các phương án loại trừ lẫn nhau. Nếu muốn tính hoàn vốn của một chương trình học mới, cần mô hình thêm chi phí thí nghiệm, nguồn lực thu thập, thời gian chờ và số đợt có thể tái dùng kết quả.

[verify.py](verify.py) tính lại từng dòng cả khi nhánh được phân công là đối chứng, khi khớp can thiệp lẫn khi nhận gói khác. Tệp này không gọi hàm tính AIPW hay bộ tối ưu. [moments.py](moments.py) là kiểm tra **bổ sung sau lượt xem sơ bộ trên tập phát triển**, khi thấy hiệu R trừ T từ AIPW nhiễu. Với từng khách, liệt kê 6 khả năng gồm ba phân công và hai kết quả nhị phân. Xác suất là $e_{ik}p_{ik}$ hoặc $e_{ik}(1-p_{ik})$. Tính trung bình và phương sai chính xác có điều kiện trên hồ sơ, quyết định và xác suất ẩn. Giữ một phân công chung cho cả R và T để tính đúng hiệp phương sai. Nếu hai lựa chọn trùng nhau, chênh bằng 0 trong cả sáu trường hợp.

Khi đã điều kiện hóa trên xác suất ẩn, nhiễu phân công và kết quả giữa các hàng độc lập theo bộ sinh. Cộng phương sai theo hàng rồi theo hạt và chia bình phương số hạt để tính phương sai **riêng của nhiễu đo trung bình**. Chỉ số này cần phản thực nên không thể tính nguyên dạng trên nhật ký thực. Nó không bao gồm dao động giữa các kỳ do học lại hoặc thay đổi môi trường. Phân tích chính theo hạt vẫn giữ nguyên.

Ba môi trường dùng lại cùng nhánh quan sát và biến đều. Tương quan nhiễu trung bình giữa cơ sở và tác động rỗng trên các hồ sơ phát triển xấp xỉ 0,912 theo [phép tính hiệp phương sai](../../quality/uplift_review/coupling.py). Ba sai số cùng dấu không tạo thành ba phép lặp độc lập. Tên trường bias trong tệp xếp hạng chỉ trung bình sai số có dấu trong mẫu, không xác định độ chệch lý thuyết.

## Đọc thước đo và điều kiện nhận diện

- **Chồng lấp.** Ghi kích thước chín ô tầng và nhánh, xác suất thấp nhất và cỡ mẫu hiệu dụng $(\sum w)^2/\sum w^2$ với $w=1/e$ trên nhánh quan sát. Với chính sách, tính riêng trên người được chọn đã khớp nhánh và trên người được chọn rơi vào đối chứng. Mẫu rỗng không có cỡ hiệu dụng. Phép kiểm từ chối thiếu hẳn một ô hoặc sai xác suất thiết kế. Một ô dương chưa bảo đảm đủ thông tin cho mọi lát cắt nhỏ hơn.
- **Brier và hiệu chỉnh.** Trong từng nhánh, tính trung bình có trọng số của $(q-Y)^2$, chuẩn hóa trọng số nghịch xác suất theo tổng trong nhánh. Dùng cùng trọng số chuẩn hóa để tính ECE bằng tổng trị tuyệt đối chênh dự báo và kết quả đã nhân trọng số trong từng khoảng xác suất rộng 0,2. Gộp ba nhánh đồng trọng số. Đây là ước lượng tỷ số, có thể lệch ở mẫu nhỏ. Mô hình hằng có thể có ECE tốt dù ít thông tin phân hạng. Xem [phân tích bất định của Brier](https://journals.ametsoc.org/doi/10.1175/2007WAF2007049.1).
- **Sai số hiệu ứng.** Căn trung bình bình phương sai số hiệu hai xác suất, gộp đều người đủ điều kiện và hai can thiệp. Xác suất thật gắn với nhu cầu ẩn và giá trị quen số trước che, do đó có một phần sai số không khắc phục được bằng mô hình chỉ có dữ liệu quan sát. Đây là phép chấm nội bộ của trình mô phỏng.
- **Phản tác dụng.** Với mỗi người được chọn, đếm riêng hiệu xác suất âm, không dương, và lãi kỳ vọng sau phí không dương. Tổng phần âm lấy trị tuyệt đối là mức giảm bền vững kỳ vọng ở những người có hiệu âm. Số bị mất trong một lượt dùng cùng biến đều để ghép hai kết quả tiềm năng. Đổi cách ghép có thể đổi số cá nhân được giúp hoặc bị mất, dù các xác suất biên và kỳ vọng chênh lệch vẫn giữ nguyên. Một nhật ký chỉ có một kết quả mỗi người không cho biết ai bị hại.
- **Cụm và độ bất định.** [analysis.py](analysis.py) lấy một chênh tổng cho mỗi hạt rồi dùng $\bar d\pm t_{0.975,n-1}s/\sqrt n$. Đây là khoảng xấp xỉ, nhạy với phân phối lệch và ngoại lệ. Các hạt dùng chung người, phân công và cú sốc giữa các chính sách trong cặp. Không coi mọi hàng là phép lặp độc lập. Không cộng ba kịch bản. Chỉ một đối chiếu chính, mọi phân tích còn lại mang tính mô tả.

Thử nghiệm giả lập có phân công ngẫu nhiên đúng thiết kế, can thiệp xác định, không mất nhãn, không lẫn người, không lan truyền giữa khách. Trước một nghiên cứu thực tế cần kiểm lại khả năng tuân thủ phân công, quyền từ chối, khách trong cùng hộ, nhãn đến muộn, chi phí cơ hội, khả năng phục vụ, đối chứng hợp lệ và ngưỡng dừng. Kết quả trên người đủ điều kiện không chuyển tự động sang người bị loại hoặc giai đoạn khác. Không kết luận hiệu quả nhân quả ở khách hàng ngân hàng từ mô phỏng này.
