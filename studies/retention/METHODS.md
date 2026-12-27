# P10 · Phương pháp và giới hạn suy luận

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Xem kết quả](README.md) · [Giao thức](PROTOCOL.md) · [Nguồn và vị trí đã đọc](sources.csv)

## Câu hỏi có thể trả lời bằng dữ liệu nào?

Một người có khả năng rời bỏ cao cũng có thể không đáp ứng hỗ trợ. [Nghiên cứu trên hai thử nghiệm giữ chân](https://evaascarza.com/papers/ascarza_18.pdf) nêu hạn chế của việc chỉ xếp theo nguy cơ. Bài báo chỉ theo dõi một chiến dịch trong mỗi bối cảnh. [Bản đồ nghiệp vụ P10](../../RESEARCH.md) dẫn AR25 tr. 109 cho nhận diện nguy cơ. Không có căn cứ trong các tài liệu đó để gán thuật toán, chiến dịch, chi phí hay hiệu quả của nghiên cứu này cho ngân hàng. Liên kết PDF AR25 chưa mở lại được khi rà soát đợt này. Sáu nguồn phương pháp trong [sổ nguồn](sources.csv) được đọc ở các phần đã chỉ rõ ngày 27/12/2026, không dùng dữ liệu hay mã của tác giả.

Với $A\in\{0,1,2\}$ là phân công và $Y(a)$ là còn hoạt động ở cả hai mốc nếu được phân công $a$, đại lượng cần học trong lịch sử là

$$
\mu_a(x)=\mathbb E[Y(a)\mid X=x], \qquad
\tau_a(x)=\mu_a(x)-\mu_0(x).
$$

Cách tính xem phân công là can thiệp, không điều kiện hóa theo việc người nhận có đọc, chấp nhận hay tham gia. Mỗi người xuất hiện đúng một lần, không có tương tác giữa người nhận, chỉ có một phiên bản mỗi hỗ trợ, chỉ định ngẫu nhiên độc lập với các kết quả tiềm năng, xác suất từng nhánh $1/3$. Đây là giả định của thử nghiệm giả lập. Có thể kiểm tra tác động trung bình theo đặc trưng. Một nhãn quan sát không cho biết một cá nhân chắc chắn sẽ thay đổi ra sao.

### Ba cửa sổ thời gian

- [Bộ sinh P10](../../projects/P10/learning.py) có 5.400 lượt lịch sử từ ngày −420 đến −300 và 1.800 lượt từ −190 đến −96. Nhãn đến sau 90–95 ngày. Lượt đầu chỉ dùng khi biết nhãn trước ngày −190. Lượt sau yêu cầu biết nhãn chậm nhất ngày 0. Nhãn sớm hơn 90 ngày làm phép kiểm thất bại.
- [P10 gốc](../../projects/P10/model.py) học ba hồi quy trên 5.400 lượt, riêng từng nhánh chọn hệ số phạt 1, 8 hoặc 32 theo Brier trên 1.800 lượt đến sau. DR dùng cả hai cửa sổ tại ngày 0, cố định phạt trước. Chia phần bên trong lịch sử là để loại nhãn của chính dòng khỏi dự báo phụ trợ. Một dòng sớm có thể mượn các dòng lịch sử muộn hơn khi tính tại ngày 0. Không coi đây là dự báo đã có từ ngày của dòng sớm.
- [Người mới](cohort.py) có sẵn các đặc trưng vào ngày 0, khác những người trong thử nghiệm cũ. Chỉ bộ chấm thấy nhu cầu ẩn, biến động chung và thay đổi log-odds sau ngày 0. Cả ba cách dùng đúng cùng quỹ, thông tin và các nhãn đã đến hạn. Hạt chỉ để tạo dữ liệu. Mã hồ sơ chỉ phá hòa.

Lịch sử có sự thay đổi nhẹ theo ngày. Ở kỳ mới, bộ sinh cho mỗi người một hệ số nhu cầu ẩn, có thành phần chung cả lượt. Cú sốc làm giảm thêm 0,8 log-odds cho hai nhánh hỗ trợ, không đổi các đặc trưng. [Điều kiện ngoại suy](https://arxiv.org/pdf/2301.04776) phân biệt khả năng chọn vào từng nhánh và khả năng được đưa vào mẫu lịch sử. Trong 30 hạt, nhánh nhỏ nhất vẫn có 2.302 người. Tuy nhiên, 581 trên 48.449 lượt đủ điều kiện, khoảng 1,20%, nằm ngoài khoảng nhỏ nhất đến lớn nhất của ít nhất một trong năm đặc trưng lịch sử tương ứng. Xét riêng từng biến dễ bỏ sót khoảng trống khi xét nhiều biến đồng thời. Đủ người ở mỗi nhánh chưa bảo đảm tác động còn giữ nguyên theo thời gian.

## Ước lượng hai tầng

[Hồi quy điểm giả](https://arxiv.org/pdf/2004.14497) mô tả bài toán hai nhánh tại mục 4.2. [Nghiên cứu nhiều hành động](https://arxiv.org/pdf/1810.04778) trình bày cách tính điểm AIPW ngoài phần dùng để học. [Mã triển khai](learner.py) điều chỉnh hai ý tưởng đó cho ba nhánh rồi lấy hiệu giữa các mức xác suất.

**Tầng một.** Đánh số dòng hợp lệ từ 0 theo thứ tự bộ sinh, chia năm phần theo số dư khi chia cho 5. Với dòng $i$ thuộc phần $k$, dùng bốn phần còn lại để học ba hồi quy logistic chính quy hóa. Hệ số phạt trên hệ số tự do là 0,01 và trên các cột khác là 8. Mỗi hồi quy dùng bảy cột P10. Gọi dự báo cho dòng giữ lại là $q^{-k}_{ia}$, xác suất phân công đã biết là $e_a=1/3$. Tính cho cả ba hành động

$$
\Gamma_{ia}=q^{-k}_{ia}+
\frac{\mathbf 1\{A_i=a\}}{e_a}\big(Y_i-q^{-k}_{ia}\big).
$$

Với xác suất chỉ định thực $e_a$ và giá trị dùng trong công thức $\widetilde e_a$, khi cố định dữ liệu học và $X_i$, sai lệch kỳ vọng của điểm so với $\mu_a$ bằng

$$
\left(1-\frac{e_a}{\widetilde e_a}\right)(q^{-k}_{ia}-\mu_a).
$$

Suy ra bằng cách thay kỳ vọng của $\mathbf 1\{A_i=a\}Y_i$ bằng $e_a\mu_a$. Sai lệch này triệt tiêu khi xác suất phân công đúng hoặc khi mô hình kết quả đúng. Trong mô phỏng, xác suất phân công đã biết. Điểm giả có thể lớn hơn 1 hoặc âm. Cắt về đoạn đơn vị sẽ phá tính chất kỳ vọng này. Phép thử tính trực tiếp kỳ vọng trên sáu cặp phân công và kết quả nhị phân. Một phép thử khác làm sai cả hai thành phần và cho thấy dấu tác động có thể đảo.

**Tầng hai.** Đặt $z$ gồm hằng, năm biến P10 đã đổi thang, mười tích hai biến phân biệt và bốn bình phương. Bỏ bình phương của số liên hệ vì biến này chỉ có giá trị 0 hoặc 1 trong mẫu học. Năm biến là hoạt động, quen kênh số, mức giảm, số liên hệ và phân khúc. Với từng nhánh giải

$$
\min_w \sum_i \left[\log(1+\exp(z_i^\top w))-\Gamma_{ia}z_i^\top w\right]
+\tfrac12 w^\top D w.
$$

Đường chéo $D$ bằng 0,03 cho hằng, 24 cho năm biến chính, 480 cho các hạng bậc hai. Phạt bậc hai lớn hơn nhằm giảm biến động từ các tương tác ước lượng trên mẫu hữu hạn. Các số này là giả định của nhóm. Đây là hàm mất mát lồi với đối số tuyến tính, không phải hợp lý Bernoulli cho nhãn giả. Hessian $Z^\top WZ+D$ xác định dương với $W_{ii}=\hat p_i(1-\hat p_i)$, trong đó $\hat p_i$ là logistic của $z_i^\top w$. Phạt dương bảo đảm có duy nhất một cực tiểu hữu hạn. Newton có thử giảm bước, tối đa 64 vòng và dừng khi chuẩn vô cùng của gradient nhỏ hơn $10^{-8}$. Nếu thất bại, chương trình báo lỗi.

Lấy hiệu hai dự báo logistic để ước lượng $\tau_a$. Đúng kỳ vọng của $\Gamma$ chưa đủ bảo đảm tính không chệch của kết quả sau chiếu, chính quy hóa hay xếp hạng. Bộ sinh lịch sử cũng dùng logistic với các cột P10 nên mô hình P10 có lợi thế về dạng hàm. Không suy rộng kết quả sang các dạng tác động khác.

## Ra quyết định và kiểm nghiệm

Theo cách xét [giá trị sau chi phí cho nhiều nhánh](https://arxiv.org/pdf/1908.05372), với $m_i$ là lãi đóng góp nếu duy trì và $c$ là phí cố định, lợi ích dự báo so với không liên hệ là $v_{ia}=m_i\hat\tau_{ia}-c$. Đặt $v_{i0}=0$. Mỗi người đủ điều kiện chọn tối đa một nhánh và tổng chi không vượt $B$. Chọn nhánh hỗ trợ tốt nhất trên từng người, loại các điểm không dương, lấy tối đa $\lfloor B/c\rfloor$ người theo điểm giảm dần. Nếu một người tốt hơn người cuối được chọn, có thể đổi chỗ mà không tăng chi. Lặp quy tắc này đạt tối ưu cho lãi **trên dự báo và phí bằng nhau**. Trạng thái API chỉ ghi `FEASIBLE`. Lãi khi triển khai chưa biết. Phí khác nhau sẽ làm lập luận đổi chỗ mất hiệu lực.

Trên mẫu phát triển, [mã phân tích](development.py) có các đối chứng bổ sung. Hồi quy đủ nhãn dùng trực tiếp bảy cột P10 với phạt 8 cố định, hằng phạt 0,01. Logistic bậc hai trực tiếp dùng dữ liệu của từng nhánh và $D/3$ để tỷ lệ phạt theo số dòng gần với tỷ lệ khi chiếu trên toàn bộ thử nghiệm. Biến thể DR tuyến tính bỏ các hạng bậc hai. Biến thể bỏ sửa phần dư chiếu trực tiếp dự báo ngoài phần. Phân rã thêm theo hệ số phạt và tính phương sai chính xác dưới đây là phân tích sau khi đã thấy mẫu phát triển. Tất cả giữ nguyên chỉ tiêu chính và không thay mô hình qua các lần chạy.

### Đối chiếu ngoại tuyến theo hai nguồn bằng chứng

Với chính sách $\pi$ đã chốt, bộ chấm biết xác suất theo hồ sơ và nhiễu ẩn $p_{ia}$. Đây là xác suất có điều kiện cả trên thông tin ẩn nên khác $\mu_a(x_i)$ chỉ dùng đặc trưng thấy được. Điểm chính là

$$
S(\pi)=\sum_{i:\pi_i\ne0}\left[m_i(p_{i\pi_i}-p_{i0})-c\right].
$$

Bộ chấm còn dùng cùng một biến đều $U_i$ cho hai kết quả $\mathbf 1\{U_i<p_{i\pi_i}\}$ và $\mathbf 1\{U_i<p_{i0}\}$. Đây là một cách ghép phản thực nhằm giảm nhiễu. Phân phối chung hai kết quả không thể suy ra từ thử nghiệm một nhánh mỗi người. Số liên hệ có hại dựa trên dấu của hiệu xác suất ẩn, không gán nhãn tổn hại cá nhân từ biến đều.

Một thử nghiệm giả lập **khác** dùng người hiện tại, chỉ định đều và sinh nhãn mới độc lập với $U_i$. Thử nghiệm này chỉ để chấm, không thực thi liên hệ trên ngân sách của chính sách. Dùng dự báo $q$ của P10 cho tất cả các cách để cùng một hành động trên cùng người có cùng hiệu chỉnh. Tính $\Gamma$ như trên bằng $q$ cùng nhãn đã quan sát. Ước lượng ngoài chính sách, gọi tắt là OPE, thay $p$ trong $S$ bằng $\Gamma$. Phí trừ đúng một lần trên những người chính sách định chọn. Không nhân thêm chi phí với trọng số chỉ định. Kỳ vọng OPE bằng $S$ khi cố định người, các xác suất mô phỏng và chính sách không phụ thuộc thử nghiệm chấm. Chênh hai chính sách lấy theo cặp, không coi là hai thử nghiệm độc lập.

Gọi $b_i,r_i$ là hai hành động cần so. Với từng chính sách so với không liên hệ thì $r_i=0$. Nếu $b_i=r_i$ đóng góp bằng 0. Nếu khác nhau, phần hiệu chỉnh ngẫu nhiên bằng

$$
R_i=3m_i\left[\mathbf 1\{A_i=b_i\}(Y_i-q_{ib_i})-
\mathbf 1\{A_i=r_i\}(Y_i-q_{ir_i})\right].
$$

Trường `se_proxy` là $\sqrt{\sum_i R_i^2}$. Bình phương giá trị này có kỳ vọng không nhỏ hơn phương sai tổng dưới giả định độc lập có điều kiện. Khoảng `approx95` lấy điểm ước lượng cộng trừ 1,96 lần giá trị đó, chỉ là xấp xỉ chuẩn cho **một lượt**. Ở cơ sở, 28/30 khoảng ghép bao chênh lệch thật và không khoảng nào loại 0. Ở cú sốc, chỉ 26/30 khoảng bao chênh lệch thật. Không có bảo đảm bao phủ hữu hạn mẫu. Khoảng cho trung bình qua 30 hạt ở [bảng tổng hợp](README.md) dùng phân phối t với 29 bậc tự do và độ lệch chuẩn mẫu của 30 chênh lệch, không dùng `se_proxy`.

**Phương sai điều kiện, phân tích bổ sung.** Đặt $d_{ia}=p_{ia}-q_{ia}$ và $s_{ia}=p_{ia}(1-p_{ia})+d_{ia}^2$. Hai biến chỉ định khác nhánh không thể đồng thời bằng 1. Kỳ vọng $R_i$ là $m_i(d_{ib_i}-d_{ir_i})$. Bình phương trước khi lấy kỳ vọng cho hệ số $9/3=3$. Khi đó phương sai tổng trên người có hai hành động khác nhau là

$$
\sum_{i:b_i\ne r_i}m_i^2\left[3(s_{ib_i}+s_{ir_i})-(d_{ib_i}-d_{ir_i})^2\right].
$$

Đặt $q=0$ cho ước lượng IPW thuần túy. Dù AIPW làm giảm phương sai ở đây, một dự báo tệ vẫn có thể làm tăng phương sai. Tính phương sai chính xác cần biết $p$ nên chỉ khả thi trong mô phỏng. [Kiểm thử](test_retention.py) đối chiếu với liệt kê từng nhánh và cả hai kết quả.

### Hiệu chỉnh và độ bao phủ

Brier là trung bình bình phương sai khác giữa xác suất dự báo nhánh được chỉ định và nhãn quan sát. ECE chia xác suất thành năm khoảng rộng 0,2, lấy trị tuyệt đối của chênh trung bình giữa dự báo và nhãn trong từng khoảng rồi bình quân theo số người. Mỗi chỉ số được tính trên người đủ điều kiện, có cả bảng theo nhánh, ô trống trả `null`. Các chỉ số phụ không dùng để đổi chính sách.

Đối với hiệu của từng hỗ trợ so với đối chứng, phân khoảng dự báo dưới 0, từ 0 đến dưới 0,05, từ 0,05 đến dưới 0,15 và từ 0,15 trở lên. So trung bình dự báo với AIPW và hiệu phản thực trong mỗi khoảng. Đây là bảng mô tả. [Nghiên cứu về sai số hiệu chỉnh tác động](https://proceedings.mlr.press/v151/xu22c/xu22c.pdf) phân tích sai lệch khi chia khoảng và quan sát duy nhất một nhánh. Không coi bảng này là ước lượng hiệu chỉnh không chệch. RMSE so với hiệu phản thực gộp cả hai hỗ trợ trên mọi người đủ điều kiện và bao gồm cả nhiễu ẩn mà mô hình không thể học.

## Tái kiểm độc lập

[Bản ghi API](api.py) có `input_hash` cho hồ sơ quan sát, thử nghiệm lịch sử và cấu hình chi phí. Cùng hạt, hai kịch bản phải có cùng bản băm, bằng chứng học và danh sách. `proof` gồm hệ số của chín hồi quy P10, mười lăm hồi quy phụ theo phần, ba phép chiếu và các mốc dữ liệu. `decisions` là từng danh sách theo thứ tự ưu tiên, mỗi dòng có mã giả, nhánh và ngày. `methods` ghi riêng lãi dự báo, điểm mô phỏng, chi phí, số người, tác động âm, hiệu chỉnh, nhóm và OPE. `paired_ope` là DR trừ P10 trên cùng thử nghiệm quan sát.

[Kiểm toán](audit.py) tái tạo người, các dòng lịch sử và luồng ngẫu nhiên cùng bộ sinh gốc. Mã này không học lại, không gọi bộ chọn và không gọi mã tính chỉ số đang kiểm. Nó tính riêng các cột, kiểm phương trình gradient từ hệ số đã lưu ở ngưỡng $2\cdot10^{-7}$, xác định lựa chọn ridge từ Brier, kiểm điều kiện từng dòng, ngày, khả năng chi trả, thứ tự và điểm tốt nhất bị bỏ. Sau đó tính lại cơ chế xác suất P10 và từng chỉ số. Các phép so số thực cho phép sai số tuyệt đối $10^{-8}$ và tương đối $10^{-11}$. Kiểm dùng cùng bộ sinh dân số nên không thể tự chứng minh độ chân thực của bộ sinh hoặc phát hiện mọi giả định sai chung. Bộ [kiểm thử](test_retention.py) còn đối chiếu trực tiếp hai đối chứng với P10 đã phát hành.

Với $h$ dòng lịch sử, $n$ người hiện tại, $K=5$ phần, $p=7$ cột phụ trợ, $q=20$ cột chiếu, $I$ vòng Newton và ba nhánh cố định, chi phí học cỡ

$$
O\left(I\big[(K+3)(hp^2+p^3)+hq^2+q^3\big]\right).
$$

Số lần giảm bước bị chặn. Tính dự báo và xếp hạng tốn $O(nq+n\log n)$. Bộ nhớ cỡ $O((h+n)q+q^2+Kp)$. Hệ số phạt lớn có thể làm mờ tác động ở nhóm ít dữ liệu. Không được hiểu công thức này là cam kết thời gian hay dung lượng khi áp dụng cho chiến dịch lớn.
