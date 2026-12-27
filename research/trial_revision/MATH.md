# Cận báo thắng sai khi phương sai thay đổi và các khối có tương quan

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đây là phép mở rộng toán học từ [RDL-57, mục 3–4](../sequential/MATH.md), theo [giao thức hậu kiểm](PROTOCOL.md). Không phải một quy tắc được xác nhận thực nghiệm. Các giá trị vận hành, thời điểm xem và chặn tương quan đều là giả định D.

## 1. Miền áp dụng

Mỗi nhóm có $B$ khối 20 cặp, xem nhiều nhất bốn lần ở các mốc định trước. Thống kê ở mốc $k$ là tổng $k$ quan sát chuẩn hóa theo độ lệch chuẩn kế hoạch, chia cho $\sqrt{k}$. Gọi $S_k$ là tổng phần nhiễu tâm 0. Cho phép độ lệch chuẩn $s_i$ từng khối khác nhau trong $[0,65;1,5]$. Giả thiết nhiễu đồng thời chuẩn, tương quan $\rho_{ij}$ không âm, không quá $0,35^{|i-j|}$ khi $i\ne j$. Không giả sử tính dừng, AR(1) hay Markov để chứng minh. Các tham số là tất định. Với mỗi nhóm thuộc giả thuyết không, kỳ vọng của tổng tại **mọi mốc** phải không dương. Hiệu ứng âm bình quân cả kỳ nhưng dương ở mốc đầu có thể vi phạm điều kiện này.

Cố định cùng nhiễu. Khi kỳ vọng tổng ở các mốc không dương, có báo thắng đòi hỏi đường $S_k/\sqrt{k}$ vượt ít nhất một ngưỡng trên. Bỏ ngưỡng dưới −1,5 chỉ làm rộng biến cố. Trên đường đã bỏ trung bình và ngưỡng dưới, lần vượt đầu ở $b$ sau mốc $a$ đòi hỏi
$S_a\le t_a\sqrt a$ và $S_b>t_b\sqrt b$.
Cận theo cặp **không** đòi biến cố này riêng rẽ đơn điệu theo hiệu ứng.

## 2. Bất đẳng thức cho một dải phương sai

Đặt $V_k=\operatorname{Var}(S_k)$. Cận theo từng phần tử của ma trận hiệp phương sai cho

$$
k\,0{,}65^2\le V_k\le M_k
=1{,}5^2\left[k+2\sum_{h=1}^{k-1}(k-h)0{,}35^h\right].
$$

Khi $V_a\in[L,H]$, mọi số hạng có ít nhất một chỉ số sau $a$ được chặn trên bởi các số hạng cùng vị trí của ma trận cực đại. Suy ra
$V_b\le D=H+M_b-M_a$.
Ngoài ra $\operatorname{Cov}(S_a,S_b)=V_a+\operatorname{Cov}(S_a,S_b-S_a)\ge V_a$ nên
$\operatorname{Corr}(S_a,S_b)\ge\sqrt{V_a/V_b}\ge\sqrt{L/D}$.
Không lấy hiệu hai cận trên tùy ý để chặn phần tăng. Ở đây cùng một ma trận với tất cả hệ số đạt cực đại cho đúng tổng các số hạng bổ sung.

Xét cặp chuẩn tắc $(X,Y)$ có tương quan $r$, đặt

$$
I(u,v,r)=P(X\le v,Y>u)=\int_u^\infty \phi(y)
 \Phi\!\left(\frac{v-ry}{\sqrt{1-r^2}}\right)\,dy.
$$

Hàm giảm theo $u$, tăng theo $v$. Để kiểm dấu theo $r$, đặt $q=\sqrt{1-r^2}$ và $f_r(v,y)=\phi(y)\phi((v-ry)/q)/q$. Đạo hàm của hàm dưới dấu tích phân theo $r$ bằng $f_r(v,y)(rv-y)/q^2=\partial_y f_r(v,y)$. Trên một khoảng đóng con của $(-1,1)$ có thể chặn đạo hàm bằng hằng số nhân $(1+|y|)\phi(y)$. Lấy tích phân cho $\partial_r I=-f_r(v,u)<0$. Các biên suy ra bằng liên tục. Vì ngưỡng trên dương, một cận hợp lệ trên dải đã chọn là

$$
I\!\left(t_b\sqrt{b/D},\ t_a\sqrt{a/L},\ \sqrt{L/D}\right).
$$

Không cần có một ma trận duy nhất đồng thời đạt cả ba tọa độ của góc bảo thủ. Mốc đầu chỉ cần $\Phi(-t_b\sqrt{b/M_b})$.

## 3. Đặt ngưỡng và đối chứng

Chia đoạn có thể có của $V_a$ thành 64 phần đều. Dùng **lớn nhất** của các cận theo dải, vì cùng phân phối chỉ thuộc một hoặc hai đoạn kề biên. Cộng 64 cận sẽ tính trùng. [limits.py](limits.py) thay thừa số $\Phi$ của tích phân bằng giá trị đầu trái trên 512 đoạn rộng 1/128, chặn cả đuôi còn lại bằng giá trị trái nhân khối lượng đuôi. Đây là cận trên vì thừa số giảm khi $r\ge0$. Khi dịch $u>0$ sang phải, khối lượng từng đoạn và thừa số đầu trái đều không tăng. Tìm nghiệm với đệm tương đối $10^{-8}$ và dịch thêm $10^{-12}$ về phía an toàn. Từng ngưỡng được kiểm lại sau tính.

Dành cho mốc $b$ phần $(b^2-a^2)/(60 B^2)$, với $a=0$ nếu là mốc đầu. Cộng theo lần vượt đầu cho mỗi nhóm không dương không quá $1/60$. Cộng cho tối đa ba nhóm cho **FWER không quá 5%**. Không cần độc lập giữa nhóm ở bước cộng. Đây là chứng minh trong số thực, các đối chiếu số không chứng nhận từng bit làm tròn.

- `union` là đối chứng dùng cùng lưới, đặt ngưỡng $-\Phi^{-1}(\alpha_b)\sqrt{M_b/b}$. Chỉ áp dụng bất đẳng thức hợp. `fixed` chỉ xem ở $B$, dùng công thức trên với $1/60$. Cả hai cùng chịu chặn nhiễu bất lợi.
- `bands` dùng cận hai mốc và dải phương sai. Ở bốn khối, ngưỡng lần lượt khoảng 4,6171, 4,7304, 4,6440, 4,4782. Với `union` là 4,6171, 4,7656, 4,7813, 4,7332. Mốc đầu của `bands` có thêm đệm rất nhỏ. Không suy từ hai dãy này ra thứ tự lợi nhuận chung.
- `adjacent` và `guard` của RDL-57 dùng các điều kiện khác. Ngay cả khi từng khối có độ lệch chuẩn 1,5, ở hai khối có tương quan 0,35 thì phương sai của $(X_1+X_2)/\sqrt2$ là $2,25(1+0,35)=3,0375$, vượt $1,5^2$. Nhân ngưỡng với 1,5 không xử lý hết tương quan dương.

## 4. Tính xác suất và lãi độc lập với cận

Mô phỏng dùng quy tắc AR(1) cho nhiễu chuẩn tắc rồi nhân $s_i$ ở từng khối. Bộ tính xác suất trong [drift.py](drift.py) dựng trực tiếp ma trận $K_{ij}=s_i s_j\rho^{|i-j|}$, kể cả khi độ lệch chuẩn thay đổi. Hàng $j$ của $A$ có $1/\sqrt{k_j}$ tại $k_j$ vị trí đầu. Vector thống kê khi toàn không có trung bình $A b$ và hiệp phương sai $A K A^\top$, với $b$ là sai lệch đo. Tính xác suất báo thắng tại từng mốc bằng tích phân trên miền tiếp tục $[-1,5;t_i]$ của **tất cả** mốc trước. Phân phối chuẩn có điều kiện được tính từ khối hiệp phương sai đầy đủ. Chỉ điều kiện trên mốc ngay trước nói chung không đủ khi các khối mới cũng tương quan với quá khứ.

Dùng Gauss–Legendre tối đa ba chiều, tăng từ 24 đến 40, 64, 96 nút mỗi chiều. Hai mức liên tiếp phải khớp trong $2\times10^{-10}$ theo xác suất từng nhóm. Các nhóm trong **thí nghiệm** độc lập nên xác suất có ít nhất một báo thắng là $1-\prod_g(1-p_g)$. Có đối chiếu một mốc tại biên với $1/60$, hai mốc bằng tích phân thích nghi trên mốc trước, và tất cả góc dải bằng tích phân đảo điều kiện. Tích phân kiểm xác suất toàn không. Công suất và tiền trong phép thử mới chỉ báo theo mô phỏng.

Cùng ngày tuyển và chi phí với [hồ sơ gốc](../sequential/PROTOCOL.md), không trễ nhãn. Chốt ở $k$ khối, công suất $c$, nhận $\min(n,c\lceil20k/c\rceil)$ cặp, tính cả phần cùng ngày chưa dùng. Lãi thật giả lập lấy hiệu ứng gốc nhân số cặp cộng triển khai sau chốt rồi trừ phí. Sai lệch đo không được cộng vào lãi. Mỗi đường chấm đủ ba nhóm trước khi lập hiệu. Với 30 lịch, mỗi lịch 10.000 đường dùng chung giữa các cách, SE là căn của tổng phương sai mẫu trong từng lịch chia cho $30^2\times10.000$ dưới dấu căn. Phương sai trên lưới nguyên do [panel.moment](../../quality/trial_review/panel.py) tính. Khoảng $1,96$ SE chỉ mô tả sai số Monte Carlo từng ô. Với biến cố hiếm, nên đọc tích phân thay vì dùng xấp xỉ chuẩn để kết luận.

