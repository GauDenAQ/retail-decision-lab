# Kiểm lại 100 danh mục giữ khách của P10

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết quả chính bất lợi cho R.** Trong 100 danh mục xác nhận, R kém T trung bình **66,85 nghìn đồng mỗi danh mục 90 ngày**. Khoảng t hai phía 95% cho R trừ T từ **−94,41 đến −39,30**. R thắng 30, hòa 0 và thua 70 lần. Mức giảm bằng 0,63% giá trị trung bình của T. Kết quả này kiểm tra một bộ sinh và hai cách học cụ thể. Từ nhật ký chỉ ghi một hành động mỗi khách, cả hai khoảng của IPW và AIPW đều chứa 0.

[Phạm vi hậu kiểm](SCOPE.md) · [Tiêu chí gốc](../../research/uplift/PROTOCOL.md) · [Khóa nguồn](../../research/uplift/FREEZE.json) · [Kết quả kiểm máy đọc](results.json) · [Dữ liệu xác nhận](../../research/uplift/confirmation.csv)

## Đang đo gì?

Một danh mục có 4.096 hồ sơ trước lọc, trung bình 1.325,57 hồ sơ đủ điều kiện. Mỗi người nhận tối đa một hành động. Mã 0 không hỗ trợ, mã 1 hướng dẫn số ngày 1 giá 4, mã 2 hẹn hỗ trợ ngày 7 giá 12. Quỹ cho chính sách bằng 3.072. Các số tiền trong biên bản tính bằng nghìn đồng trừ khi ghi rõ đơn vị khác.

Biến đích là một chỉ báo còn hoạt động ở cả hai mốc ngày 60 và 90. Với khách i, ký hiệu p(i,a) là xác suất ẩn của biến đích khi chọn a, m(i) là lãi đóng góp nếu còn hoạt động bền vững. Giá trị kỳ vọng so với không hỗ trợ là tổng trên người đủ điều kiện

$$
V(\pi)=\sum_i \{m(i)[p(i,\pi_i)-p(i,0)]-c(\pi_i)\}.
$$

Chi phí phát sinh đúng một lần dù có thành công hay không. Phí của nhật ký ngẫu nhiên thuộc quỹ đo lường khác, trung bình 6.633,64 ở kỳ kiểm tra. Không trừ khoản đó lần nữa khi so lịch. Đánh giá tập trung vào chênh lệch tổng giá trị trong cùng danh mục, không lấy trung bình theo người được tiếp cận. Lựa chọn có tính tới quỹ chung nên hành động của một người có thể đổi khi danh sách người khác thay đổi.

T học xác suất từng nhánh bằng ba hồi quy logistic có phạt. R hồi quy đồng thời hai chênh lệch bằng phần dư, dùng xác suất phân công đã biết và dự báo phụ theo năm gấp. Cả hai chọn mức phạt theo AIPW của chính sách ở kỳ trước. Cùng thuật toán phân bổ tối ưu tổng lợi ích dự báo đã làm tròn cho từng phương án đến đồng. Thua khi chấm bằng xác suất ẩn có thể xảy ra dù tối ưu phân bổ dự báo đúng.

## Số liệu có nhất quán không?

[Danh sách xác nhận](../../research/uplift/confirmation_seeds.json) khớp SHA-256 nguyên byte `772a099fe3dcf7ea5b550488a7dc7a293d34aeaeb132af2b3668cd0d9b6bcbb2`. Đủ 100 hạt phân biệt theo đúng thứ tự, không giao 8801–8832. Kiểm 25 dấu nguồn, ba tệp phát triển và dấu từng chính sách. Đã ghép 100 hồ sơ JSONL với đúng 1.500 dòng CSV và tính lại mọi trường trong bảng tổng hợp. Các dấu kiểm nói lên tính nhất quán với mốc khóa có sẵn. Tự chúng không chứng minh thời điểm công bố.

- [Tái tạo ba kỳ](panel.py) dùng duy nhất bộ sinh dân số chung từ dự án. Lập lại tiêu chí chọn, mã tách rời, khuyết dữ liệu, xác suất phân công, hạn nhãn và mô hình sinh đáp ứng. Nhãn kỳ −240 có trước −120, nhãn kỳ −120 có trước 0. Hồ sơ kỳ kiểm tra chuyển vào bộ chọn lịch không mang phân công, đáp ứng, số ngẫu nhiên ẩn hay môi trường chấm.
- [Kiểm hồi quy và tối ưu](decision.py) kiểm điều kiện dừng của nghiệm logistic và ridge đã lưu, gồm phạt hệ số chặn 0,01 nên bài toán lồi chặt. Tự khớp lại từng mô hình phụ theo năm gấp bằng bộ tìm nghiệm hệ phi tuyến. Sai số đạo hàm lớn nhất thấp hơn 10⁻⁷. Kiểm cả sáu ứng viên phạt mỗi hạt, cách phá hòa, dấu dự báo và từng hành động của năm chính sách.
- Bộ giải kiểm dùng quy hoạch động theo lượng quỹ rồi xét khách cuối cùng được chọn. Với quỹ b đơn vị 4 nghìn, mỗi lựa chọn tại j có điểm v và tốn d bằng 1 hoặc 3. Điểm tiền tố i là giá trị lớn nhất giữa 0 và mọi v + F(b−d,j−1) với j ≤ i, d ≤ b. Lấy cực đại tích lũy theo j, truy ngược ưu tiên bỏ qua, rồi chọn mã 1 trước mã 2 khi hòa. Với cận biết xác suất ẩn, dùng điểm chưa làm tròn và bốn hàng luân phiên. Đã kiểm đủ 600 lượt chọn phạt, 200 lịch tối ưu T và R, 300 cận biết trước xác suất. Mốc lý tưởng chỉ dùng sau khi đã kiểm quyết định.
- [Bộ kiểm giá trị](verify.py) tính lại hiệu ứng, chi, phân tầng, hiệu chỉnh, giá trị từ nhật ký và tổng theo biến chung. [Bộ tổng hợp](statistics_check.py) dùng phương sai mẫu, phân vị tuyến tính, ngưỡng hòa 10⁻⁸ và tự tích phân mật độ t để tìm phân vị 97,5% với 99 bậc tự do. Chênh phân vị khoảng 7,8 × 10⁻¹¹ so với thư viện nghiên cứu, sai khác hai đầu khoảng chính khoảng 10⁻⁹ nghìn. Kiểm riêng sai số từng đầu khoảng tối đa 10⁻⁹ cộng 10⁻¹⁰ nhân sai số chuẩn. Với các đại lượng thực tính độc lập, dung sai tuyệt đối thông thường 10⁻⁷, tương đối 10⁻¹¹. Số nguyên, hạt, quyết định, đối chiếu CSV và dấu tệp phải khớp chính xác.


## Điều gì có thể suy ra nếu chỉ có nhật ký?

Trong `future`, mỗi hạt cung cấp một cặp R và T. Dòng đầu của bảng là tiêu chí xác nhận duy nhất. Ba dòng sau là chẩn đoán mô tả.

| Cách chấm R trừ T | Trung bình | Khoảng t 95% | Diễn giải |
|---|---:|---:|---|
| Xác suất ẩn | −66,85 | [−94,41 đến −39,30] | Kỳ vọng trên cả danh mục, chỉ biết trong mô phỏng |
| Một lượt dùng chung số ngẫu nhiên | −78,96 | [−145,56 đến −12,36] | Cần kết quả tiềm năng của cả hai hành động |
| IPW | −56,15 | [−455,31 đến +343,01] | Một nhãn và phân công ngẫu nhiên ở mỗi người |
| AIPW | −130,48 | [−411,36 đến +150,40] | Dùng thêm ba dự báo phụ đã cố định từ kỳ học |

Hiệu kỳ vọng có độ lệch chuẩn mẫu 138,86, phân vị 10% −258,96, trung vị −62,33, thấp nhất −452,48 và cao nhất +371,61. Cả IPW và AIPW chỉ cần một kết quả quan sát mỗi người. Trong mẫu này, sai số căn quân phương của hiệu theo từng hạt giảm từ 1.998,65 ở IPW còn 1.416,06 ở AIPW, giảm 29,15%. Dù vậy, hiệu ước lượng trái dấu với hiệu ẩn ở 47 và 46 hạt tương ứng. IPW tình cờ gần trung bình ẩn hơn. Không suy ra IPW ít nhiễu hơn từ một trung bình quan sát.

Đặt e(a) là xác suất phân công đã biết theo tầng, A là hành động được phân công, Y là nhãn bền vững và q(a) là hồi quy phụ của T với phạt 8. Với mỗi người, tính

$$
Z_a=q(a)+\frac{\mathbf{1}(A=a)}{e(a)}[Y-q(a)].
$$

AIPW thay p bằng Z trong công thức giá trị ở trên. IPW dùng cùng công thức khi mọi q bằng 0. Với chính sách đã khóa, phân công thực sự ngẫu nhiên theo thiết kế và xác suất dương, kỳ vọng theo phân công và nhãn của Z bằng p ngay cả khi q chưa đúng. Chi phí chính sách đã biết nên không cần đặt trọng số lên phí.

**Vì sao một hiệu nhỏ lại khó đo?** R và T chỉ chọn khác ở 5.904 trên 132.557 người đủ điều kiện, tức 4,45%. Ở các dòng giống nhau, cả phần hiệu và nhiễu đều triệt tiêu. Với hai lựa chọn khác nhau r và t, đặt u(a) = p(a) − q(a). Phương sai có điều kiện của phần đóng góp vào R trừ T bằng

$$
m^2\left[
\sum_{a\in\{r,t\}}\frac{p(a)[1-p(a)]+u(a)^2}{e(a)}
-\{u(r)-u(t)\}^2\right].
$$

Đây là phương sai của hiệu trên **cùng** nhật ký. Cộng phương sai các dòng khi cố định hồ sơ, xác suất ẩn, chính sách và mô hình phụ, rồi chia cho 100² để có phương sai trung bình do chính phép quan sát. Độ lệch chuẩn tương ứng là 186,25 với IPW và 132,72 với AIPW. Sai số trung bình của AIPW là −63,62, tương đương −0,48 độ lệch chuẩn có điều kiện. Đại lượng này khác sai số chuẩn giữa 100 hiệu tiềm ẩn, bằng 13,89. Không được dùng 300 lượt gồm ba chế độ của cùng 100 hạt làm 300 đơn vị suy luận.

Phép tính mô men lấy kỳ vọng trước bước kiểm đủ nhánh. Thiết kế yêu cầu dừng nếu một tầng thiếu nhánh, không lấy lại mẫu cho đến khi đủ. Không có lần dừng trong bằng chứng. Xác suất phân công nhỏ nhất là 0,15. Ô tầng × hành động nhỏ nhất ở tập kiểm tra có 54 người. Tầng nhỏ nhất có 276 người. Giữ cố định các hồ sơ, lấy tổng các xác suất (1−e) mũ số người trong tầng cho cả 100 nhật ký kiểm tra cho cận trên 9,33 × 10⁻²⁹ của biến cố thiếu ít nhất một nhánh. Kết quả này không áp dụng cho nhật ký khác hoặc tập rất nhỏ.

## Khi tác động đảo chiều hoặc biến mất

| Chế độ | Không hỗ trợ | Theo rủi ro | Theo tỷ số | T | R | R trừ T |
|---|---:|---:|---:|---:|---:|---:|
| future | 0 | −1.229,85 | 10.536,05 | 10.547,79 | 10.480,93 | −66,85 |
| shock | 0 | −14.705,74 | −7.236,17 | −7.135,39 | −7.280,01 | −144,63 |
| null | 0 | −3.072,00 | −3.072,00 | −3.072,00 | −3.072,00 | 0 |

Trung bình giá trị kỳ vọng so với không hỗ trợ. Cả ba dòng dùng cùng quyết định, cùng phân công kiểm tra và cùng số ngẫu nhiên theo khách. Khi giảm 0,8 trên thang log-odds của hai can thiệp trong `shock`, cả T và R có giá trị âm ở 100/100 danh mục. R kém T là thông tin thứ yếu nếu cả hai cùng thua phương án không hỗ trợ. Ở `null`, xác suất bằng nhau và phí đã trả vẫn còn. Hai phương án cùng tiêu hết quỹ nên hiệu ẩn và hiệu trong lượt mô phỏng bằng 0, trong khi IPW cho +23,29 và AIPW cho −51,03. Mẫu ngẫu nhiên không bắt buộc cho hiệu đúng 0.

Trong `future`, Brier trung bình của R là 0,218801 so với 0,218814 của T, gần như bằng nhau. Sai số căn quân phương của hiệu xác suất lần lượt 0,05875 và 0,05813. Hiệu chỉnh dự báo xác suất từng nhánh tốt không bảo đảm cách xếp người đem lại giá trị cao. R trừ T đóng góp −58,42 từ nhóm quen số thấp, +8,37 từ nhóm cao và −16,80 từ nhóm thiếu điểm. Đây là tổng lợi ích từng nhóm trong danh mục trung bình, chưa chuẩn hóa theo số người. Nhóm thiếu điểm có thêm 1,77 lượt được chọn với hiệu xác suất âm. Các so sánh nhóm chỉ mô tả hiện tượng, chưa xác lập cơ chế hoặc tính công bằng.

Số người có hiệu xác suất âm khác số người mất hoạt động ở một lần mô phỏng. Cách dùng chung số ngẫu nhiên áp đặt một quan hệ giữa các đáp ứng tiềm năng. Một nhãn ngẫu nhiên cho mỗi người không đủ để xác định ai chắc chắn có lợi hay bị hại. Hình thức hỗ trợ, ngày triển khai và phí thay đổi cùng nhau nên không thể tách tác động riêng của từng yếu tố.


## Hai bài tập có đáp án

**Kiểm hạt đầu danh sách 2408197266.** T chọn phạt 2, phân 654 hướng dẫn số và 38 hẹn hỗ trợ. R chọn phạt 8, phân 639 hướng dẫn và 43 hẹn. Hãy tính chi phí và hiệu R trừ T. Có 1.376 hồ sơ đủ điều kiện, cả hai phương án chi đúng 3.072. Mục tiêu dự báo sau làm tròn từng dòng lần lượt là 11.001.136 và 10.116.752 **đồng**. Đổi lại đơn vị nghìn đồng, hiệu kỳ vọng ẩn bằng 11.478,05 − 11.930,53 ≈ −452,48. IPW ước lượng +400,13, AIPW ước lượng −1.423,09. Hạt đầu trùng với hạt có mức chênh thấp nhất, nên không lấy hạt này đại diện cho trung bình.

**Kiểm sáu trạng thái quan sát.** Cho một người, m = 120, e = (0,35, 0,15, 0,50), p = (0,40, 0,59, 0,46), q = (0,80, 0,20, 0,95), R chọn 1 và T chọn 2. Tính lần lượt ba cách phân công và hai nhãn. Nếu A = 1, Y = 1 thì xác suất là 0,0885. Phần đóng góp IPW bằng 808, AIPW bằng 558. Cộng cả sáu trạng thái theo đúng xác suất cho cùng kỳ vọng 120 × (0,59 − 0,46) + 8 = 23,60. Phương sai lần lượt bằng 69.644,64 và 40.741,44. Thay p bằng (0,40, 0,10, 0,05) và q bằng (0,80, 1, 1), hai phương sai đổi thành 11.004 và 113.724. Dự báo phụ sai nhiều có thể làm AIPW nhiễu hơn. [Mã bài tập](lesson.py) in bảng và kiểm các đẳng thức.

## RDL-112 · Đối chiếu dự báo giữa các nền tảng

Chữ ký `forecasts_sha256` gốc nhận diện chính xác biểu diễn nhị phân, kể cả bit cuối của mỗi xác suất. [Bộ kiểm](forecasts.py) đọc [bảng dự báo Windows](forecasts-win310.f64.gz) để tách hai câu hỏi. Có khôi phục đúng bằng chứng gốc không? Khi tính lại ở một môi trường khác, sai số nằm ở đâu và có đổi quyết định không?

- Bảng được tái tạo hậu nghiệm bằng hệ số đã lưu trên Windows, Python 3.10.7, NumPy 2.2.6, SciPy 1.15.3, OpenBLAS Haswell một luồng. Tất cả 100 chữ ký phải khớp hồ sơ xác nhận trước khi xuất. Không huấn luyện lại, thay hệ số, thay dữ liệu xác nhận hay thay khóa nghiên cứu.
- Tệp gzip dài 8.291.145 byte, SHA-256 `cbb4bef82b3952abd420aa885ea08aea1ca110bbed12a81cdff06772d71569b5`. Bộ đọc kiểm kích thước và dấu trước khi mở đúng một luồng gzip, giới hạn đầu ra 12.732.842 byte. Mỗi hạt ghi mã hạt, số dòng, dấu đầu vào, dấu dự báo rồi bốn ma trận `constant`, `T`, `R`, `nuisance` theo thứ tự khách và ba nhánh. Các giá trị là float64 little-endian nguyên bit. Mọi nền tảng phải khôi phục đúng dấu từng hạt từ bảng này.
- Trên Windows, dự báo tính tại chỗ vẫn phải khớp dấu gốc từng bit. Ở các nền tảng khác, kiểm từng ô trên cùng khách và nhánh. Mọi lợi ích dự báo T và R làm tròn tới đồng, thứ tự rủi ro, nhóm hiệu chỉnh xác suất, hành động của cả năm chính sách và điểm tối ưu nguyên phải giữ nguyên. Các bước chọn và chấm luôn dùng dự báo tại chỗ. Việc so với bảng không thay giá trị tính lại.

**Cận số học.** Đặt u = 2⁻⁵³, γ = 16u/(1 − 16u) và B là tổng trị tuyệt đối tám tích của một dòng đặc trưng với hệ số tương ứng. Dành 16 phép nhân và cộng làm tròn cho mỗi tích vô hướng, nên so hai phép tính dùng cận 2γB. Đạo hàm sigmoid không vượt 1/4. Dùng ngưỡng γB/2 + 16u cho T và dự báo phụ. Phần 16u là dự phòng kỹ thuật cho hàm sơ cấp và phép chia ở hai phía, không phải bảo đảm cho mọi thư viện toán. Với R, cộng vào cận của xác suất nền phần 2γB + 4u(1+B) dùng hệ số chênh lệch. Phép cắt về [0,1] không khuếch đại sai số. Dự báo hằng phải khớp tuyệt đối. Ngưỡng lớn nhất trên hồ sơ này nhỏ hơn 7,4 × 10⁻¹⁵. Dù lệch ít hơn, nếu đổi quyết định, mức tiền hoặc nhóm hiệu chỉnh thì kiểm vẫn thất bại.

**Thử tách lỗi thư viện.** Trên cùng máy Windows, đổi riêng lõi tính OpenBLAS từ Haswell sang Nehalem rồi gọi trực tiếp phép so từng ô trong bộ nhớ cho toàn bộ 100 hạt. Không hạt nào còn khớp chữ ký dự báo tính tại chỗ. Có 143.940 trên 1.590.684 giá trị khác nhau, lớn nhất 3,33 × 10⁻¹⁶. Tất cả quyết định và phép kiểm kết quả vẫn đạt. Đây là phép thử chênh lệch thuật toán tính số thực trên Windows. Kết luận về Ubuntu phải dựa trên lượt CI của đúng phiên bản. Các [ca hồi quy](test_forecasts.py) kiểm cả sai lệch một bước biểu diễn, thay tệp, thay một dòng, sai chữ ký đã tính lại và biến động nhỏ làm lệch một quyết định rời rạc.

## RDL-119 · Hai kỳ lịch sử lệch dấu trên Ubuntu

Trong [lượt kiểm Ubuntu](https://github.com/GauDenAQ/retail-decision-lab/actions/runs/52076492195/job/161022989954), 81.687 trong 1.590.684 giá trị dự báo khác cách biểu diễn của Windows, lệch lớn nhất 2,22 × 10⁻¹⁶. Dữ liệu lịch sử có hai sai khác ở cột `level`, mã giả lập 173 và 33473. Mỗi giá trị lệch 1,11 × 10⁻¹⁶. Bộ kiểm dùng dữ liệu được sinh trên Ubuntu, đối chiếu đủ 100 danh mục, 300 kịch bản và 1.500 điểm. Nhật ký phân nhóm và mọi quyết định rời rạc đều khớp. Đây là kiểm tra có giới hạn số học đã ghi rõ. Chỉ dùng từ khớp từng bit cho các tệp và môi trường thực sự đạt phép kiểm đó.

Trong 300 kỳ tái tạo trên Ubuntu, hai kỳ lịch sử có dấu đầu vào khác bản Windows. Số thứ tự tính từ 0 trong danh sách xác nhận. Hạt 4078390027 ở vị trí 71 có 10.573 dòng học. Hạt 3966525580 ở vị trí 97 có 2.621 dòng chọn phạt. Mọi kỳ chấm ở ngày 0 và 198 kỳ lịch sử còn lại vẫn phải khớp đúng dấu gốc. Windows phải khớp cả 300 kỳ.

[Bảng đối chiếu](history-win310.npz) lưu nguyên chín trường của hai kỳ này, tái tạo sau thí nghiệm trên Windows Python 3.10.7 và NumPy 2.2.6. Trước khi lưu, mỗi kỳ phải khớp đúng dấu đầu vào trong hồ sơ. Tệp dài 376.194 byte, SHA-256 `1b47f66c1aa93dbba29a26cbf85fc8f8561bba3e2a185fe35432dbcd0895d7de`. [Bộ kiểm](cohorts.py) kiểm tra độ dài, dấu tệp, tên trường, kích thước, kiểu dữ liệu và dấu mỗi kỳ. Không cho phép pickle.

Chỉ trên Linux, chỉ khi khớp đúng cặp dấu đã ghi nhận cho chính hạt và kỳ tương ứng, mới xem xét một sai khác số thực. Cả hai điều kiện sau phải đồng thời thỏa mãn.

1. Tối đa một hàng mỗi kỳ khác ở `level`, `decline` hoặc `digital`. Mỗi ô phải hữu hạn và có sai khác tuyệt đối không quá 8 × 2⁻⁵³, xấp xỉ 8,88 × 10⁻¹⁶. Đây là ngưỡng kiểm kỹ thuật trên thang [0, 1], không phải kết luận về nguyên nhân lệch hay bảo đảm cho mọi thư viện.
2. Mã khách, thứ tự, thời gian, số tiền, đồng ý, phân khúc, số lần liên hệ, vị trí khuyết và phân nhóm số phải giữ nguyên. Một bản sao chỉ dùng đối chiếu phải khôi phục đúng dấu Windows khi thay các trường lệch bằng dữ liệu lưu. Dữ liệu tại chỗ tiếp tục dùng để kiểm hồi quy, quyết định, nhật ký và điểm, không đổi dữ liệu nghiên cứu hay các phép kiểm còn lại.

[Lệnh chẩn đoán](diagnose.py) in kỳ, hàng, mã khách và hai số thực ở hệ 16 khi có sai khác. [Ca hồi quy](test_cohorts.py) kiểm cả trường hợp một thay đổi rất nhỏ nhưng chưa ghi nhận, hai dòng cùng thay đổi, sai nhóm, đổi số tiền và việc áp sai ngoại lệ trên Windows. Chẩn đoán trên Windows cho 300 kỳ khớp nguyên dấu. Đây là phép đối chiếu hậu nghiệm riêng cho hai kỳ đã nhận diện.

## Chạy lại

Từ gốc phiên bản chứa [nghiên cứu](../../research/uplift/README.md), dùng Python 3.10 và các gói khóa của dự án. Không cần tải dữ liệu khác. Không dùng lệnh tạo kết quả mới để thay bằng chứng đã có.

```powershell
$env:PYTHONDONTWRITEBYTECODE = $env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = '1'
$env:NUMEXPR_NUM_THREADS = $env:BLIS_NUM_THREADS = $env:VECLIB_MAXIMUM_THREADS = '1'
python -B -m quality.uplift_confirmation.lesson
python -B -m quality.uplift_confirmation.forecasts
python -B -m quality.uplift_confirmation.diagnose
python -B -m pytest -p no:cacheprovider -q quality/uplift_confirmation
python -B -m quality.uplift_confirmation.review --check
```

Khi dùng PowerShell tại máy chưa kích hoạt môi trường, thay `python` bằng đường dẫn tới trình thông dịch của môi trường dự án. Bộ kiểm từ chối nếu bộ sinh dân số được nhập từ thư mục mã khác. [Đầu vào](inputs.py) kiểm khóa trước và sau. [Lệnh đầy đủ](review.py) so lại cả [kết quả](results.json) và chỉ đọc bằng chứng. Tùy chọn `--write` chỉ phục vụ tạo tệp kết quả kiểm lần đầu, từ chối ghi đè.

Ở vòng trước, [23 phép thử](test_review.py) gồm vét cạn bài toán đến 5 người, hai mô hình số, ca đồng hạng, 9 cặp hành động, kiểm ba hạt đầu, giữa và cuối, cùng thay quyết định, dự báo, phạt, thống kê, giá trị và mã băm trong bộ nhớ. RDL-112 bổ sung 11 phép thử và kiểm các quyết định trên đủ 100 danh mục. RDL-119 thêm 15 phép thử. Cả 49 phép thử và lệnh đối chiếu toàn bộ 100 danh mục đều đạt trên Windows Python 3.10.7. Không suy rộng thành bảo đảm hiệu năng.

Đây là kiểm tra chéo trong cùng dự án. Dùng chung bộ sinh dân số, NumPy và SciPy nên có thể bỏ sót lỗi chung ở các tầng đó. Đã kiểm tính nhất quán giữa giao thức, đầu vào, quyết định có thể tái tạo và kết quả. Không xác nhận hiệu quả thực địa hoặc cho phép triển khai trên người thật.

