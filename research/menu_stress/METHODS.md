# Phương pháp, chứng nhận và bài tập P02

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Đọc kết quả](README.md) · [Thiết kế chính](PROTOCOL.md) · [Thiết kế hậu kiểm](EXTENSION.md)

## 1. Một xác suất bị thiếu

Gọi $b_i$ là khối lượng hồ sơ, tổng bằng 1.000. Theo [P02](../../projects/P02/market.py), mỗi người có tổng trọng số $z_i$ cho giữ dịch vụ cũ, dùng lẻ và ngừng dùng. Khi cân nhắc biểu $a$, họ có thêm các lựa chọn $j\in a$ với trọng số $w_{ij}$. Tất cả cạnh tranh cùng lúc. Đặt $o_i$ là lãi kỳ vọng năm trước khi mở và $m_{ij}$ là lãi năm nếu chọn $j$ sau thu phí thực trả, vận hành từng giao dịch và quyền lợi theo tháng. Phần tăng trước chi phí vận hành chung là

$$
d_i(a)=\frac{\sum_{j\in a}w_{ij}(m_{ij}-o_i)}
                  {z_i+\sum_{j\in a}w_{ij}}.
$$

Đẳng thức có được khi trừ $o_i$ khỏi lãi kỳ vọng có biểu mới, vì tử số của ba lựa chọn cũ bằng $z_i o_i$. Với tỷ lệ cân nhắc $q_i$ và chi vận hành chung $H_a=12\cdot0,85\cdot1000\cdot|a|$, ta có

$$
G(a;q)=\sum_i b_iq_i d_i(a)-H_a.
$$

Khi $q_i=q$, chỉ cần $G(a;1)$ và $H_a$ để tính $q G(a;1)-(1-q)H_a$. Lấy $qG(a;1)$ một cách máy móc sẽ bỏ sót phần chi phí cố định trên những người không cân nhắc. Dòng `variable` đổi giả định để đo riêng khác biệt này. Khi bỏ từ đầu $H=G=0$.

Xác suất được đếm dương nếu đã vào thử là

$$
p_i=\frac{\sum_{j\in 676}w_{ij}\mathbf1\{\text{phí sau miễn}>0\}}
 {z_i+\sum_{j\in 676} w_{ij}},\qquad
p=\frac{\sum_i b_iq_i p_i}{\sum_i b_iq_i}.
$$

Sự kiện chọn gói được miễn nằm ở mẫu số. Khi độ phủ đồng nhất và dương, q triệt tiêu khỏi p. Xác suất mọi chuỗi phản hồi hoàn chỉnh không đổi theo q trong khi lãi thay đổi theo q. Nếu trả kết quả trên **tất cả những người được mời**, cơ chế này đổi ngay. Phép thử chỉ hỏi về 676 và không cung cấp tổng số lời mời.

## 2. Cận cho quyết định hai giai đoạn

[Phần dư ghép cặp](../menu_option/market.py) chuyển từng dòng lịch sử i thành dãy dự báo lãi $V_{ia}$ và xác suất $p_i$ cho thị trường mục tiêu. Từ đây i đánh số **54 trạng thái giả thuyết**, không còn là mã hồ sơ. Mỗi hàng lấy dự báo danh nghĩa mục tiêu cộng sai lệch giữa tình huống và dự báo danh nghĩa lịch sử. Xác suất cộng sai lệch trên thang logit. Không học bằng kết quả mục tiêu. Các phản thực đầy đủ của lịch sử là đặc quyền mô phỏng.

Một kế hoạch $d$ gồm cỡ $m$ và bảng $a_d(k)$ với $0\le k\le m$. Kể cả khi quyết định ngay vẫn có một ô $k=0$. Đặt $r_m=11/12$ và $c_m=400+5m$ khi thử, $r_0=1$ và $c_0=0$. Với $P_{ik}$ là xác suất nhị thức tương ứng, $\pi_i=1/54$, ta tính

$$
V_{ia}(q)=qV_{ia}-(1-q)H_a,\quad
L_d(q)=r_m\sum_{i,k}\pi_i P_{ik}V_{i,a_d(k)}(q)-c_m,
\quad U(q)=\sum_i\pi_i\max_a V_{ia}(q).
$$

- $U(q)$ là cận vì biết cả hàng ẩn, được mở ngay hoặc bỏ. Được bỏ nên cận không âm, kể cả khi trễ làm giảm thiệt hại của một biểu lỗ. Chỉ dùng **cận dự báo** này trong lúc lập kế hoạch. Lúc chấm phải thay các hàng học bằng ba tình huống ẩn thật của hạt phát triển.
- Với xác suất trộn $x_d$ trên kế hoạch, hối tiếc $R_x(q)=U(q)-\sum_d x_d L_d(q)$ lồi theo q do cực đại các hàm affine là lồi. Mọi điểm bên trong bị chặn bởi tổ hợp lồi hai đầu. Do đó trên $[1/4,1]$, chỉ cần hai đầu. Đây là một q dùng chung cho cả ba tình huống, không cho thay q theo K.
- Viết $R_{d,0}$ và $R_{d,1}$ cho hối tiếc tại 1/4 và 1. Mỗi $\lambda$ trong [0,1] cho cận dưới của giá trị cực tiểu

$$
B(\lambda)=\min_d\big[(1-\lambda)R_{d,0}+\lambda R_{d,1}\big]
\le \min_x\max_q R_x(q).
$$

Thật vậy, trung bình có trọng số của hai giá trị không vượt giá trị lớn nhất. Tối thiểu hóa hàm tuyến tính của phân phối có thể lấy một kế hoạch thuần. Để tính B, chỉ cần tối đa lãi ở $q=1/4+3\lambda/4$. Từng ô chọn theo hậu nghiệm $P(i\mid K=k)\propto\pi_iP_{ik}$, rồi chọn m theo tổng kỳ vọng đã trừ phí. Phí thử đã trả giống nhau ở mọi hành động của một ô. Mã [policy.py](policy.py) tính các trọng số trên thang log và tái dùng bảng kỳ vọng có điều kiện.

$B$ là bao dưới của các đường thẳng nên lõm. Độ dốc của đường đạt cực tiểu $R_{d,1}-R_{d,0}$ không tăng khi dịch $\lambda$ sang phải, suy ra trực tiếp từ hai bất đẳng thức tối ưu tại hai trọng số. Chia đôi khoảng theo dấu độ dốc. Nếu độ dốc tại 0 không dương hoặc tại 1 không âm, lấy nghiệm biên tương ứng. Nếu hai đường kề bên có độ dốc $u>0$ và $v\le0$, chọn kế hoạch trái với xác suất $-v/(u-v)$ để cân bằng hối tiếc. Chỉ rút một lần trước khi thử cho toàn bộ thị trường. Không phân loại giá theo cá nhân.

**Chứng nhận.** Bất kỳ phân phối khả thi cho cận trên bằng hối tiếc lớn hơn ở hai đầu. Bất kỳ giá trị B cho cận dưới. Đối chiếu hai số này quan trọng hơn việc đếm vòng chia đôi. [Bộ kiểm](audit.py) tính lại riêng cận dưới bằng cách lấy giá trị lớn nhất trong từng ô tại từng cỡ, kiểm động tác đã lưu ở cả các ô hiếm, xác nhận tổng xác suất, chi phí và chênh hai cận. Chỉ tuyên bố đạt dung sai $10^{-6}$ nghìn trong mô hình kế hoạch. Cận không bao gồm sai số của phân phối học và không phải chứng minh tối ưu thuần.

Với I hàng, A hành động, $M=\sum_m(m+1)$ ô và T vòng, khâu lập kế hoạch chính tốn $O(IAM+TAM)$ thời gian và $O(AM+IA)$ bộ nhớ khi lưu bảng. Việc sinh bề mặt lãi lịch sử tính riêng. Không liệt kê $1873^{145}$ bảng.

## 3. Thông tin ngoài tập tự nguyện

Giả định có phép kiểm độc lập cho biết chính xác trạng thái cân nhắc trên 24 lượt ngẫu nhiên từ toàn thị trường, với cùng đơn giá. Còn 120 lượt hỏi như cũ. Với tiên nghiệm đều độc lập trên [0,1], mật độ q sau khi thấy J tỷ lệ với $q^J(1-q)^{24-J}$. Kỳ vọng bằng $(J+1)/26$ từ tỷ số hai tích phân beta. Vì lãi là affine và K không cung cấp thêm thông tin về q trong mô hình đồng nhất, thay q bằng kỳ vọng này tối ưu lãi dự báo **ở thiết kế 120 + 24 đã cho** theo tiên nghiệm, không tối ưu mọi cách chia mẫu. Khi J có luật phụ thuộc q, kỳ vọng theo chính sách trở thành tổng tích của đa thức và các đường affine. Lập luận hai biên ở trên không áp dụng. Chỉ so trên lưới ghi trước.

Không có dữ liệu xác nhận tồn tại một phép đo rẻ và không lỗi như vậy. Đặc biệt, `plugin` ở J bằng 0 dự báo không có ai cân nhắc và hủy. `probe` còn để một xác suất nhỏ. Kết quả chấm không cho thấy lợi thế của phép làm trơn.

## 4. Cận khi điểm yếu nằm ở thành phần mẫu · Hậu kiểm

Xét $y_i=1-q_i$ cho mỗi hồ sơ, dùng cùng vectơ trong cả ba tình huống như [thiết kế phụ](EXTENSION.md). Hai ràng buộc giữ tỷ lệ bị loại trong hai phân khúc bằng trung bình toàn thể sẽ tự giữ tỷ lệ ở phân khúc thứ ba. Với mỗi tình huống s, thêm một ràng buộc

$$
\sum_i b_{si}(p_{si}-p_s)y_i=0.
$$

Do tổng với trọng số $b_{si}$ trước loại đã bằng 0, tổng với trọng số $b_{si}(1-y_i)$ sau loại vẫn bằng 0. Chia cho khối lượng còn lại dương khôi phục đúng $p_s$. Giữ thành phần phân khúc cũng giữ q do khối lượng P02 chỉ đổi theo phân khúc. Rút có hoàn lại và độc lập nên khớp cả luật K, không chỉ kỳ vọng. Đo chính xác J trên mẫu riêng cũng cho cùng luật nếu hai vectơ có cùng q. Không khớp luật các phản hồi giàu thông tin hơn, chẳng hạn nhãn trả phí gắn với đặc trưng hồ sơ.

Gọi A là năm hàng ràng buộc, $v_i$ là lãi biên nếu hồ sơ i cân nhắc sau khi tích phân K và lấy trung bình ba tình huống, đã nhân thời gian mở thực tế. C là tổng chi phí vận hành và thử, cũng lấy kỳ vọng. Khi A y = 0, giữ nguyên luật hành động nên lãi `option` bằng $v^\top(1-y)-C$. [Bộ tìm phản ví dụ](adversary.py) giải hai bài trên hộp $0\le y\le1$.

1. Tìm nhỏ nhất $\mathbf1^\top y/1000$ thỏa $-v^\top y\le C-\mathbf1^\top v$ để lãi không còn dương.
2. Cố định $\mathbf1^\top y=250$ và tìm nhỏ nhất $-v^\top y$. Cộng lại $\mathbf1^\top v-C$ để có lãi tệ nhất tại tỷ lệ loại này. Các chính sách khác được chấm trên cùng nghiệm tìm cho `option`.

**Đối chiếu không cần chạy lại bộ giải.** Viết bài chung là cực tiểu $c^\top y$ với $By=b$, $Dy\le e$ và hộp đơn vị. Với u tùy ý và $z\le0$, mọi nghiệm khả thi có giá trị ít nhất

$$
u^\top b + z^\top e + \sum_i \min\{0,(c-B^\top u-D^\top z)_i\}.
$$

Thay b bằng By, dùng $z^\top e\le z^\top Dy$, rồi cực tiểu riêng từng tọa độ trong hộp để chứng minh. Bài thứ hai không có bất đẳng thức D. [witness.py](witness.py) khôi phục y từ chỉ số khối lượng nguyên và các phần lẻ, kiểm cân bằng, tiền và cận bằng sổ tháng riêng. Chênh lệch lớn nhất quan sát được khoảng $10^{-15}$ tỷ lệ và $7,28\cdot10^{-12}$ nghìn. Mọi bài đều dùng khối lượng liên tục. Chưa giải bài phải chỉ đích danh một tập người nguyên.

**Dựng cặp đổi dấu sau khi giải.** Nếu tại nghiệm ngưỡng còn $q_*$ cân nhắc, ta có $v^\top(1-y_*)=C$ trong dung sai. Để đạt q nhỏ hơn, lấy $1-y=(q/q_*)(1-y_*)$. Vectơ còn thuộc hộp và giữ cân bằng, lãi thành $C(q/q_*-1)$. [counterexample.py](counterexample.py) tính lại cả trực tiếp và theo tỷ lệ này. Đó là chứng cứ tồn tại. Lựa chọn minh họa 70% ở hạt có ngưỡng loại thấp nhất và 50% ở cả dãy là hậu kiểm, không thay phép đo chính.

## 5. Nguồn phương pháp và phần thực sự sử dụng

Đã đọc trực tiếp các đoạn sau trong bản công khai của tác giả. Các nguồn hỗ trợ cách lập mô hình và giới hạn kết luận. Không nguồn nào cung cấp phí, tỷ lệ bao phủ hoặc số liệu khách cho thí nghiệm.

| Nguồn gốc và vị trí | Áp dụng và giới hạn |
|---|---|
| Kenneth Train, [Discrete Choice Methods with Simulation, chương 3](https://eml.berkeley.edu/books/choice2nd/Ch03_p34-75.pdf), công thức (3.6), mục 3.3.2 về IIA, ví dụ xe buýt | Dùng xác suất logit có cùng mẫu số khi đã xét một tập lựa chọn. Tỷ số xác suất cặp giữ nguyên trong tập điều kiện là giả định mạnh cho các gói gần giống nhau. |
| Jason Abaluck và Abi Adams, [What Do Consumers Consider Before They Choose?](https://www.nber.org/system/files/working_papers/w23566/w23566.pdf), NBER WP 23566, mục 3, (3.1)–(3.3) | Tách xác suất cân nhắc tập lựa chọn khỏi xác suất chọn trong tập. Mô hình ở đây thu nhỏ còn hai tập, không khai thác biến thiên thuộc tính hay đạo hàm chéo để nhận diện. |
| Jörg Stoye, [Minimax Regret Treatment Choice with Covariates or with Limited Validity of Experiments](https://stoye.economics.cornell.edu/docs/CeMMAP-Stoye.pdf), bản 25/04/2011, mục 4.1, ví dụ 3–4 | Phân biệt quần thể tham gia và quần thể đích. Phép giữ đồng thời ba xác suất phản hồi ở đây được dựng riêng cho P02. Không áp trực tiếp cận tác động nhị phân của bài gốc. |
| Andrew Mastin, Patrick Jaillet và Sang Chin, [Randomized Minmax Regret for Combinatorial Optimization Under Uncertainty](https://arxiv.org/pdf/1401.7043), tóm tắt và mục 3.1–3.2, các bài (28)–(30), (33)–(35) | Phân biệt phân phối kế hoạch và kết quả rút, dùng hai phía của bài toán đối ngẫu. Phép rút gọn hai đầu và chia đôi trong P02 dựa riêng vào tính affine theo q. Không có bảo đảm nếu đối thủ biết kế hoạch đã rút rồi mới chọn q. |

Bài kế thừa [sổ P02](../../projects/P02/market.py), [phân phối học](../menu_option/METHODS.md) và [đường kiểm tháng](../../quality/menu/oracle.py). Sổ kiểm và bộ giải dùng chung bộ sinh hồ sơ. Một sai sót chung ở bộ sinh hoặc giả định hành vi có thể đi qua mọi kiểm tra. Phân tích chưa bao gồm thay đổi hành vi do được hỏi, cạnh tranh theo thời gian, chi phí tìm mẫu khó tiếp cận, tỷ lệ miễn thay đổi giữa kỳ hoặc giới hạn khả năng triển khai.

## 6. Bài tập tự kiểm

Có một biểu mở ngay thu phần đóng góp 12 trước chi phí 6 nếu tất cả cân nhắc. Bỏ được 0. Khảo sát trả phí không cho biết q, chỉ biết q từ 1/4 đến 1. Hãy tìm ngưỡng lãi dương, mức bỏ lỡ tệ nhất của hai quyết định thuần và nghiệm trộn. Vì sao không nên gọi nghiệm trộn là đảm bảo không lỗ?

<details>
<summary>Lời giải và cách bảo vệ</summary>

Lãi là $12q-6$, dương khi q lớn hơn 1/2. Mở có mức bỏ lỡ tối đa 3 ở đầu thấp. Bỏ có mức bỏ lỡ tối đa 6 ở đầu cao. Nếu mở với xác suất x, hai mức bỏ lỡ là $3x$ và $6(1-x)$. Ép bằng nhau cho $x=2/3$, mức tối ưu 2. Dùng đối thủ đặt trọng số 1/3 ở q cao để có cận dưới 2 cho mọi x. Tại q thấp, vẫn lỗ 3 với xác suất 2/3 và lãi kỳ vọng âm 2. Quy tắc trộn đánh đổi mất cơ hội với tổn thất, không đặt sàn lãi. [Bộ kiểm vét cạn](test_menu_stress.py) còn liệt kê mọi bảng với hai biểu, quyền bỏ và các chuỗi phản hồi dài tối đa hai lượt.

Khi bảo vệ, hãy lý giải vì sao thêm 1.000 lượt hỏi ở cùng khung mẫu vẫn không phân biệt được hai thị trường, nêu ít nhất một biến khác có thể phá cân bằng của phản ví dụ và chỉ rõ dữ kiện nào cần kiểm trước khi đưa ra quyết định có chi phí thật.
</details>
