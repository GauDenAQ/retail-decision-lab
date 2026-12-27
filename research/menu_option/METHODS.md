# Từ phản hồi đến quyết định mở gói

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Đọc kết quả](README.md) · [Giao thức](PROTOCOL.md) · [Nguồn và giới hạn](sources.csv)

## 1. Lúc nào biết thông tin gì?

| Mốc | Được dùng | Chưa dùng |
|---|---|---|
| Trước thử | Thông tin danh nghĩa của thị trường mới, hồ sơ các thị trường cũ, các mức chi phí | Nhãn tình huống mới, nhu cầu ẩn, quỹ đạo nhiễu và K |
| Sau thử | Bảng đã chốt trước và số đếm K duy nhất | Xác suất thật, lợi nhuận tương lai, lựa chọn giả định tại các biểu khác |
| Chấm | Cả phân phối ẩn và dòng thử phụ | Không cập nhật quyết định đã khóa |

Bộ sinh có thể dựng sẵn dữ liệu để tiết kiệm thời gian. [Hàm học](market.py) chỉ nhận `Known` của thị trường mục tiêu cùng các `Batch` lịch sử. Hàm này từ chối băm đầu vào trùng, thị trường thiếu tình huống và đối tượng mục tiêu chứa nhãn. [Bộ quyết định](decision.py) nhận phân phối giả thuyết, lãi danh nghĩa và chi phí. Bộ này không nhập bộ sinh hoặc mã chấm. [Lệnh giải thích](explain.py) bỏ dữ liệu ẩn của mục tiêu ngay sau khi tạo hồ sơ và không đọc điểm ngoài mẫu.

### Lãi và tín hiệu

Nếu mở, chọn một biểu phí chung trong 12 × 12 × 13 cấu hình. Xem [mô hình lựa chọn gốc](../../projects/P02/market.py) và [quy ước P02](../../pilots/pricing/PROTOCOL.md). Gọi $G(a)$ là lãi tăng thêm của biểu $a$ trên toàn thị trường sau khi trừ phần lợi nhuận mất từ dịch vụ cũ, chi phí quyền lợi và chi phí vận hành. Lợi nhuận của ba lựa chọn ngoài đã nằm trong so sánh với hiện trạng. Nếu không mở, $G(\varnothing)=0$.

Phép thử hỏi về một biểu chung **mã 676**, hai bậc với phí danh nghĩa 25 và 65 nghìn/tháng. Khách đạt ngưỡng số dư được miễn toàn bộ phí bậc tương ứng. Với trọng lượng hồ sơ $b_j$ có tổng 1.000, trọng số logit $w_{ja}$, tổng trọng số các lựa chọn ngoài $z_j$, xác suất phản hồi dương của bộ sinh là

$$
p = \frac{1}{1000}\sum_j b_j
 \frac{\sum_{a\in B_{676}} w_{ja}\,\mathbf{1}\{f_{ja}>0\}}
 {z_j+\sum_{a\in B_{676}}w_{ja}}.
$$

Ở đây $B_{676}$ là tập các gói thuộc biểu thử và $f_{ja}$ là phí thực trả sau xét miễn. Một lượt chọn gói được miễn vẫn nằm trong mẫu số. Không dùng tỷ lệ trả phí có điều kiện trên riêng người đã chọn. Mô hình [logit đa lựa chọn, chương 3](https://eml.berkeley.edu/books/choice2nd/Ch03_p34-75.pdf) có giả định về tỷ số xác suất giữa các lựa chọn. Các gói gần giống nhau có thể vi phạm giả định này.

### Học từ phần dư

Mỗi hạt học cung cấp ba trạng thái. Mỗi trạng thái $i$ có cả lãi theo 1.872 biểu và xác suất thử. Số mũ $0$ là dự báo danh nghĩa và dấu sao chỉ thị trường mới. Cùng một hàng lịch sử phải cung cấp cả hai phần dư.

$$
V_{ia}=G^{0}_{*}(a)+G_i(a)-G_i^{0}(a),\qquad
\operatorname{logit}p_i^*=\operatorname{logit}p_*^{0}
      +\operatorname{logit}p_i-\operatorname{logit}p_i^{0}.
$$

Phân phối ban đầu có 54 hàng đồng trọng số trong phép chia chính, 72 hàng trong mỗi vòng phụ. Không bỏ tương quan giữa phần dư tín hiệu và lãi theo biểu. Mọi giá trị ẩn lịch sử đều là phản thực đầy đủ từ bộ sinh. Không thể giả định có loại dữ liệu này trong hồ sơ vận hành. Giả thuyết phần dư có thể chuyển sang thị trường mới vẫn cần kiểm tra.


## 2. Chọn bảng phản ứng tối ưu

Nếu nhãn lật độc lập với xác suất $e$ mà mô hình biết, xác suất ghi nhận dương là $q_i=e+(1-2e)p_i^*$. Với $m$ lượt độc lập có hoàn lại, $K$ có phân phối nhị thức theo từng trạng thái. Gọi $\pi_i$ là trọng số ban đầu. Đặt

$$
J_{ki}=\pi_i\binom{m}{k}q_i^k(1-q_i)^{m-k},
\qquad
\mu_{ka}=\frac{\sum_i J_{ki}V_{ia}}{\sum_iJ_{ki}}.
$$

Với mỗi $k$ có xác suất dương, chọn hành động có $\mu_{ka}$ lớn nhất, kể cả bỏ. Không tiêu thêm một khoản giống phí đã trả khi kiểm xem có nên mở. Tại mốc này, phí giữ quyền, thiết kế và thu mẫu đã phát sinh ở cả hai nhánh. Tương tự, nhân mọi lãi mở với cùng hệ số còn lại dương không làm đổi thứ hạng. Nếu $k$ bất khả thi thì chọn bỏ.

Đặt $F_m=\sum_k\max_a\sum_i J_{ki}V_{ia}$. Khi $m=0$ thì $F_0=\max_a\sum_i \pi_i V_{ia}$. Theo cách định nghĩa [giá trị thông tin ở công thức 12.2 và 12.9](https://gianluca.statistica.it/books/online/bmhta/voi.html),

$$
\operatorname{EVSI}(m)=F_m-F_0,\qquad
\operatorname{EVPI}=\sum_i\pi_i\max_a V_{ia}-F_0.
$$

Khi có thử, đặt $c_m=h+f+um$ và $r_m=(12-d)/12$ với phí giữ quyền $h$, phí thiết kế $f$, chi phí mỗi lượt $u$, độ trễ $d$ tháng. Khi không thử, $c_0=0$, $r_0=1$. Xét cả bốn trường hợp 0, 16, 48 và 144. Chọn cỡ cho $r_mF_m-c_m$ lớn nhất. Với $m>0$, chênh lệch dự báo so với quyết định ngay là

$$
D_m=\operatorname{EVSI}(m)-(1-r_m)F_m-c_m .
$$

Mức phí giữ quyền hòa vốn đối với từng cỡ cố định là $D_m+h$. Cách tách chi cố định, chi biến đổi và chi cơ hội tham khảo [báo cáo ISPOR, trang PDF 8](https://ris.utwente.nl/ws/files/179932151/PIIS1098301520300279.pdf). Mọi mức chi ở đây là giả định. Độ trễ được tính bằng tỷ lệ năm, kể cả chi phí vận hành. Bài này chưa loại riêng tháng đầu theo mùa, chưa tính lãi suất chiết khấu. Nếu biểu lỗ, triển khai ngắn hơn giảm độ lớn khoản lỗ. Cột `delay` có thể âm ở bộ chấm.

### Vì sao có cận?

1. Với $m$ cố định, tổng mục tiêu cộng theo từng $k$. Không có giới hạn ghép hành động giữa các giá trị $k$. Vì vậy tối đa riêng từng số đếm rồi cộng cho đúng cực đại trong mọi bảng phản ứng.
2. Có thêm dữ liệu thì luôn có thể bỏ qua dữ liệu mới. Dù chỉ thấy tổng $K$ của mẫu lớn, có thể rút ngẫu nhiên số dương của một mẫu con bằng phân phối siêu bội, không cần biết $q_i$. Quy tắc ngẫu nhiên này tái tạo đúng giá trị của mẫu nhỏ. Tại mỗi $K$, cực đại tất định ít nhất bằng mọi hỗn hợp. Suy ra $F_m$ không giảm khi tăng mẫu trong cùng mô hình đo.
3. Thay mỗi $V_{ia}$ bằng $\max_b V_{ib}$ chỉ làm tăng tổng. Lấy tổng theo $k$ triệt tiêu phân phối nhị thức. Do đó $0\leq\operatorname{EVSI}(m)\leq\operatorname{EVPI}$. Sau phí và trễ, chênh lệch có thể âm.
4. Khi chấm ngoài mẫu, cận mới là lãi cao nhất của **thị trường ẩn đang chấm** kể cả không mở, trước độ trễ và chi phí. Mọi kết quả theo $k$ đều không vượt cận vì phí không âm, hệ số thời gian từ 0 đến 1, và cận ít nhất bằng 0. Lợi ích thực nghiệm trên thị trường này có thể khác EVSI dự báo.

Với $I$ hàng lịch sử và $A=1.873$ hành động, chi phí tính một cỡ là $O((m+1)IA)$ sau khi có bề mặt lợi nhuận. Bộ nhớ làm việc $O(IA+(m+1)(I+A))$. Không cần duyệt $A^{m+1}$ bảng. [Bộ chọn](decision.py) dùng log xác suất và chuẩn hóa ổn định trước phép nhân ma trận. Ngưỡng hòa số học là $10^{-9}$ nghìn, ưu tiên bỏ, rồi mã biểu nhỏ nhất và cỡ nhỏ hơn. Riêng đối chứng danh nghĩa giữ cách làm tròn sáu chữ số của P02. [Bộ kiểm](audit.py) dùng tổ hợp và lũy thừa trực tiếp, dựng lại từng hành động cho cả các số đếm rất hiếm và so với sai số tiền tối đa $10^{-6}$ nghìn.


## 3. Cách chấm và giới hạn bằng chứng

[Trình chấm](evaluate.py) tích phân theo toàn bộ $m+1$ số đếm trên phân phối nhị thức của tình huống ẩn, không ước lượng giá trị chính từ một đường mẫu. `path` là lãi kỳ vọng của biểu được chọn trong một lần rút K ngẫu nhiên. Đó không phải dòng tiền giao dịch phát sinh. Dòng con thứ năm của mỗi hạt đưa ra 144 số đều. Cỡ nhỏ dùng cùng đoạn đầu. Với lỗi nhãn, so số đều với xác suất dương sau lỗi cho đúng phân phối biên. Không dùng một quỹ đạo lật nhãn riêng để ước lượng tác động cá thể.

Mỗi hạt được tính một chênh lệch bằng trung bình đều ba tình huống trước khi tính độ lệch chuẩn và khoảng t 95% với 11 bậc tự do. Phạm vi này chỉ mô tả biến thiên giữa các hạt khi giữ cố định dữ liệu học và bộ sinh. Không tính sai số ước lượng phân phối khi học lại, độ bất định của ba trọng số hoặc sai mô hình. Các phép độ nhạy là mô tả có chủ đích, không kiểm định chọn lọc.

**Bằng chứng nào còn thiếu trước một thay đổi có hậu quả?**

| Điều cần kiểm | Điều thí nghiệm chứng minh được | Phần còn thiếu |
|---|---|---|
| Phản hồi có đại diện | Bộ sinh rút có hoàn lại đúng tỷ trọng giả định | Chưa có kiểm tra không trả lời, sai cơ cấu, trùng phản hồi và khác biệt giữa người đồng ý thử với toàn thị trường |
| Phản hồi có đáng tin | Có kịch bản biết và không biết xác suất lật nhãn | Chưa có phép đối chiếu độc lập giữa nhãn trả phí, miễn phí và hành vi về sau |
| Phản hồi có dự báo đúng lãi | Dự báo từng biểu bằng phần dư lịch sử, so ngoài mẫu học | Thiếu số liệu theo thời gian từ một cơ chế độc lập để kiểm tra độ ổn định, mức sử dụng, chi phí quyền lợi và hao hụt của biểu cũ |
| Rủi ro và tiếp cận | Có cận, xác suất lỗ, phần theo dõi theo nhóm giả lập | Chưa có ngưỡng chấp nhận tổn thất, tiêu chí công bằng được phê duyệt hay phân tích pháp lý |
| Khả năng lặp lại | Công thức và mã nguồn kiểm riêng từng số đếm | Chưa có bộ xác nhận mới, chưa định lượng sai số khi chuyển miền |

Chọn cơ cấu thị trường thử liên quan tới độ chính xác của dự báo, một vấn đề được bàn trong [tóm tắt nghiên cứu về chọn mẫu thị trường](https://kmr.kasba.or.kr/en/viewer/abstract?id=kmr-2019-48-6-1461). Phép thử này giả định quan sát đại diện và không có tác động của việc hỏi lên hành vi. Không nhận diện tác động nhân quả của thay phí. Thiếu một trong các kiểm chứng trên thì kết luận vẫn dừng ở giả thuyết mô phỏng. Không dùng mức K ở ví dụ như ngưỡng thay phí thực.

## 4. Bài tự giải · Quyền chờ có giá bao nhiêu?

Hai trạng thái tốt và xấu có xác suất bằng nhau. Nếu mở ngay, biểu A có lãi lần lượt 10 và −6, biểu B có lãi 7 và −4. Bỏ cho lãi 0. Có thể hỏi một lượt, xác suất dương lần lượt 0,8 và 0,2. Thử tốn tổng cộng 0,4 và làm mất một tháng trên 12 tháng.

1. Tìm hành động ngay, giá trị thông tin hoàn hảo và hành động theo hai kết quả thử.
2. Tính EVSI, lợi ích ròng sau thử và tổng phí hòa vốn. Nếu tổng phí tăng lên 2, quyết định nào thay đổi?
3. Giữ chính sách theo phản hồi như cũ. Giả sử thị trường đảo ngay sau thử, làm cho xác suất dương có điều kiện trên trạng thái triển khai tốt và xấu lần lượt là 0,2 và 0,8. Tính lại giá trị trước phí và sau phí.

<details>
<summary>Đáp án và tiêu chí tự chấm</summary>

**3 điểm.** Giá trị ngay của A là 2, của B là 1,5, bỏ là 0. Biết hoàn hảo cho giá trị 5, nên EVPI bằng 3. Sau dương, xác suất tốt là 0,8. A đạt 6,8 còn B đạt 4,8. Sau âm, xác suất tốt là 0,2. A đạt −2,8 còn B đạt −1,8. Do đó chỉ mở A sau dương.

**4 điểm.** Xác suất dương là 0,5. Giá trị sau tín hiệu trước chi phí và trễ là 3,4 nên EVSI bằng 1,4. Giá trị ròng là $3{,}4\cdot11/12-0{,}4=2{,}7167$, hơn làm ngay khoảng 0,7167. Tổng phí hòa vốn là $3{,}4\cdot11/12-2=1{,}1167$. Nếu phí là 2 thì chọn A ngay. Khi đã lỡ mua phép thử, quyết định phản ứng theo tín hiệu vẫn không đổi vì phí đã chi.

**3 điểm.** Nếu thị trường đảo, quy tắc cũ cho giá trị $0{,}5(0{,}2\cdot10-0{,}8\cdot6)=-1{,}4$ trước phí và trễ, còn khoảng −1,6833 sau trễ và phí. Đây là thiệt hại do dùng mô hình đo sai. Khi biết đầy đủ cơ chế đảo trước khi chọn, ta có thể đảo cách đọc tín hiệu.

[Kiểm thử vét cạn](test_option.py) duyệt mọi bảng trên hai ví dụ nhỏ với cỡ 0 đến 4 và ba mức lỗi nhãn.

</details>
