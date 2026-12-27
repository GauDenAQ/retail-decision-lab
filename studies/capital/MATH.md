# Đệm động, cận trên và phản ví dụ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Đề bài](README.md) · [Thuật toán](policy.py) · [Vét cạn](test_policy.py) · [Bảng kết quả](RESULTS.md)

## Một danh mục cho nhiều trạng thái

Gọi $x_j$ là biến nhị phân lấy đề xuất $j$ và $I_i$ là các đề xuất cùng hồ sơ. Mỗi $\sum_{j\in I_i}x_j\le1$. Ma trận $A$ có 7 hàng lần lượt là vốn, EL, chỉ báo chuyển xem xét và vốn ở bốn vùng. Giới hạn $Ax\le b$ giữ nguyên trong lập kế hoạch. Đặt $v_j$ là thu ròng danh nghĩa, $K_j$ là vốn dự báo. Vốn chưa dùng $H=C-\sum K_j x_j$ được xác định đồng thời với $x$.

Trong trạng thái $s$, mọi người chịu cùng hệ số $a_s$ thuộc dãy 0,84 / 0,94 / 1,04 / 1,14 / 1,24 với trọng số $p_s$ bằng 6 / 24 / 40 / 24 / 6%. Nhiễu riêng $z$ có ba mức 0,6 / 1 / 1,4 với trọng số $w_z$ bằng 20 / 60 / 20%. Đây là lưới thiết kế để mô tả rủi ro chung và riêng, với trung tâm chung 1,04 thiên về phía sử dụng tăng. Chúng không được học từ kết quả chấm. Mô phỏng chấm gốc dùng nhiễu lognormal có dịch chuyển chung khác lưới này.

$$
\bar u_{js}=\sum_z w_z\min(1,u_j a_s z),\qquad
K_{js}=K_j\frac{0.31+0.69q_j\bar u_{js}}{0.31+0.69q_j u_j}.
$$

Công thức tỉ số theo ngay từ $K=0.12\Delta(0.31+0.69qu)$. Hồ sơ chuyển xem xét có vốn bằng 0. Chặn xác suất **trước** khi lấy trung bình để tránh đánh giá quá cao phần rút khi xác suất sát 1. Thu và EL dùng dự báo danh nghĩa lúc chọn. Chỉ phần phạt thiếu vốn dùng các trạng thái. Đây là xấp xỉ bất đối xứng có chủ ý, vì vậy cận mục tiêu kế hoạch không áp dụng cho thu ròng ngoài mẫu.

Gọi $y_{sr}=\sum_{j:r_j=r}K_{js}x_j$. Bổ sung biến không âm $z_{sr}$ cho thiếu vốn từng vùng và $t_s$ cho thiếu vốn phải bù một lần, khác với ký hiệu nhiễu riêng $z$ ở trên.

$$
\begin{aligned}
\max\quad & \sum_j(v_j+0.02K_j)x_j-0.02C-\sum_s p_s t_s \\
\text{với}\quad &
t_s \ge \sum_r y_{sr}-C,\qquad
z_{sr}\ge y_{sr}-R,\qquad t_s\ge\sum_r z_{sr}.
\end{aligned}
$$

Vì mọi $p_s>0$, cố định $x$ thì có thể lấy $z_{sr}=[y_{sr}-R]_+$ và $t_s=\max(\sum_r y_{sr}-C,\sum_r[y_{sr}-R]_+)$. Mọi lựa chọn khác khả thi đều có $t_s$ không nhỏ hơn mức này. Do đó mô hình tuyến tính hóa đúng phần phạt. Trường hợp vốn 36 và 73, trần tổng 100, trần vùng 60 có $t=\max(9,13)=13$. Với $H=4$ và $G=24$ thì điểm bằng $24-0,08-13=10,92$.

## Từ nghiệm phân số đến quyết định

1. Thay $x_j\in\{0,1\}$ bằng $x_j\ge0$. Giới hạn một hành động mỗi người tự bảo đảm $x_j\le1$. Giải LP thưa bằng HiGHS dual simplex một luồng. Thời hạn LP mới 1 giây, P04 giữ mặc định 4 giây mỗi lần giải. Nếu hết giờ, so các đối chứng khả thi và danh mục rỗng theo thước đo dự báo, trả TIME_LIMIT_FEASIBLE và để trống cận mới. Lỗi bộ giải khác dừng bằng ngoại lệ.
2. Giữ những biến từ $1-10^{-8}$ trở lên nếu tập đó qua kiểm tra giới hạn. Xem các biến giữa $10^{-8}$ và $1-10^{-8}$ là phân số. Với tối đa 12 biến như vậy, duyệt mọi tổ hợp phân số theo từng người, gồm cả bỏ qua, giữ phần nguyên cố định. Nhiều hơn thì bỏ bước duyệt này. Xét thêm tối đa 64 đề xuất khả thi, ưu tiên phần LP lớn, sau đó chi phí cơ hội nhỏ, giá trị điều chỉnh cao, chỉ số nhỏ. Chỉ thêm nếu tăng mục tiêu trên $10^{-10}$.
3. So nghiệm vừa sửa với nghiệm rỗng, P04 gốc, đệm 5% và bảng PD theo cùng mục tiêu kế hoạch. Khi hòa tuyệt đối giữ phương án gặp trước theo thứ tự này. Tính khả thi dựa trên kiểm tra lại mỗi tổ hợp. Quy tắc này bảo đảm không kém đối chứng **theo mục tiêu kế hoạch**, không bảo đảm khi chấm. FEASIBLE không hàm ý tối ưu. Ngoại lệ duy nhất trong lớp giải mới là bảng trống có nghiệm duy nhất.

Với $m$ đề xuất, $h$ hồ sơ có đề xuất và $S$ trạng thái, LP có $m+5S$ biến, $h+7+6S$ hàng. Ma trận và bộ nhớ tạo mô hình cỡ $O(mS+h)$ với bốn vùng. Thời gian simplex phụ thuộc cấu trúc bài, không khẳng định tuyến tính. Ngoài LP còn có xếp thứ tự $O(m\log m)$ và tối đa $2^{12}+64$ lần thử sửa chính, mỗi lần tính lại tối đa $O(mS+m\log m)$ kể cả kiểm trùng. [Đo thực tế](RESULTS.md) tách chi phí các đối chứng khỏi phần giải mới.

## Cận đối ngẫu kiểm lại được

Gọi $\lambda\ge0$ là 7 giá cứng, $\alpha_s\ge0$ là giá thiếu tổng và $\gamma_{sr}\ge0$ là giá thiếu vùng. Điều kiện đủ là $\alpha_s+\max_r\gamma_{sr}\le p_s$. Khi đó

$$
\alpha_s\Big(\sum_r y_{sr}-C\Big)+\sum_r\gamma_{sr}(y_{sr}-R)
\le(\alpha_s+\max_r\gamma_{sr})t_s\le p_s t_s.
$$

Thay vế trái cho phần phạt và cộng lượng không âm $\lambda^\top(b-Ax)$ cho cận trên. Các hồ sơ tách rời sau phép thay. Mỗi người chỉ có thể lấy giá trị dư lớn nhất hoặc 0 nên

$$
\begin{aligned}
d_j &= v_j+0.02K_j-\lambda^\top A_j-\sum_s(\alpha_s+\gamma_{s,r_j})K_{js},\\
U &= -0.02C+\lambda^\top b+\sum_s(C\alpha_s+R\sum_r\gamma_{sr})
+\sum_i\max(0,\max_{j\in I_i}d_j).
\end{aligned}
$$

Bộ giải đổi dấu hệ số biên của bài toán cực tiểu và chặn sai số nhỏ vào miền hợp lệ. Chỉ cần 32 giá để [bộ kiểm tra](verify.py) dựng lại $U$ cho tất cả đề xuất, kể cả hồ sơ không được chọn. Với nghiệm đã sửa có giá trị $F(x)$, hiệu $U-F(x)$ chặn tổn thất do giải xấp xỉ. Kiểm tra tính đúng cận không yêu cầu chứng minh bộ giá là bộ giá tốt nhất.

## Hai nguồn sai số khác nhau

Phân tích bổ sung sau lượt phát triển. Xét **đúng phân phối rời rạc dùng khi chọn** và giả định các nhiễu riêng độc lập có điều kiện theo trạng thái chung. Nếu để nhiễu riêng biến động thực sự, vốn từng vùng là biến ngẫu nhiên $Y_r$ với trung bình $y_r$. Hàm thiếu vốn $E$ là giá trị lớn nhất của các hàm affine gồm vượt tổng và tổng vượt trên từng tập con vùng (kể cả tập rỗng). Vì vậy bất đẳng thức Jensen cho $E(y)\le \mathbb E[E(Y)]$. Phần phạt tính theo trung bình có thể thấp hơn phần phạt kỳ vọng.

Đặt $\sigma_r^2=\mathrm{Var}(Y_r)$ bằng tổng phương sai các khoản cùng vùng trong trạng thái đã biết. Mỗi hàm affine có hệ số 0 hoặc 1. Mức tăng của hàm cực đại không quá $\sum_r [Y_r-y_r]_+$. Kỳ vọng phần dương của một biến tâm hóa là nửa kỳ vọng trị tuyệt đối, do đó cận đơn giản là $\frac12\sum_r\sigma_r$.

Cận thứ hai thường chặt hơn. Viết $E(Y)=\max_A L_A(Y)$ với $L_A(Y)=\sum_{r\in A}Y_r-|A|R$ và thay ngưỡng khi lấy cả bốn vùng bằng $\min(C,4R)$. Lấy $A_0$ đạt cực đại tại trung bình, đặt $\delta_A=L_{A_0}(y)-L_A(y)\ge0$. Phương sai hiệu $L_A(Y)-L_{A_0}(Y)$ bằng $V_A=\sum_{r\in A\triangle A_0}\sigma_r^2$. Vì $[X]_+=(X+|X|)/2$ và $\mathbb E|X|\le\sqrt{\mathbb E X^2}$, phần sai lệch kỳ vọng bị chặn bởi

$$
B_s=\min\left\{\frac12\sum_r\sigma_r,\quad
\frac12\sum_A\left(\sqrt{\delta_A^2+V_A}-\delta_A\right)\right\}.
$$

Thật vậy, trừ $L_{A_0}(Y)$ khỏi cực đại rồi chặn cực đại các hiệu bởi tổng phần dương. Khi $V_A>0$, mã dùng dạng hữu tỉ tương đương tránh trừ hai số gần nhau. Với mục tiêu $F_*$ vẫn giữ thu danh nghĩa nhưng tính kỳ vọng phạt có cả nhiễu riêng, ta có

$$
\max_{x'} F_*(x')-F_*(x)\le U-F(x)+\sum_s p_s B_s(x).
$$

[Kiểm tra](checks/test_bounds.py) liệt kê đủ 16 trạng thái nhị phân của bốn vùng trên 16 cặp trần. [Tái lập](checks/approximation.py) cho cận ghép bình quân 346,63, lớn nhất 460,79 nghìn đồng. Tỷ số giữa cận ghép và $F(x)$ lớn nhất 1,344% trong 30 lượt. Đây là giới hạn trên, **không** phải ước lượng sai số đo được. Tương quan riêng trái giả định, phân phối thật khác lưới hoặc thay cả thu bằng kết quả chấm đều nằm ngoài chứng minh.

## Các phản ví dụ kiểm tay

**Làm tròn.** Dùng ba đề xuất khác người. A dùng vốn 6 và thu 8. B và C mỗi đề xuất dùng vốn 5 và thu 6,5. Trần tổng và vùng cùng bằng 10, $u=q=0,5$. EL bằng 10% vốn, trần EL bằng 10. Mọi nghiệm khả thi của bài nhỏ gồm

| Nghiệm | Rỗng | A | B | C | B và C |
|---|---:|---:|---:|---:|---:|
| Điểm kế hoạch | −0,20 | 7,92 | 6,40 | 6,40 | 12,77119 |

Với B và C, chưa có chặn xác suất tại các nút. Mức phạt kỳ vọng bằng $10(0,1725/0,4825)(0,4\times0,04+0,24\times0,14+0,06\times0,24)=0,22881$. LP ưu tiên A theo tỷ số thu trên vốn. Khóa A làm cả B và C không còn vừa. Lớp sửa đơn lẻ chỉ đạt 7,92. Đưa B và C làm nghiệm so sánh khôi phục nghiệm tốt hơn. Đây là phản ví dụ cho phép sửa cục bộ, không hàm ý mọi đối chứng đều tìm được cặp tốt đó.

**Chọn đệm khi không có sốc.** Hai hành động loại trừ nhau cùng người, vốn 100 hoặc 95, thu tương ứng 20 và 19,9. Trần tổng và vùng là 100, $u=q=0,5$. Mục tiêu kịch bản lần lượt 17,71192 và 19,61092 nên chọn phương án sau. Nếu không biến động thì phương án trước được 20 còn phương án sau chỉ 19,8 do trả thêm 0,1 phí. Đệm không miễn phí.

**Giải thích một lần chọn.** Trên 3301, thêm chỉ số 80 vào danh mục động vẫn hợp lệ, thu danh nghĩa tăng 64,14 nhưng điểm kế hoạch giảm 58,83 do phạt kịch bản. Bỏ chỉ số 9 làm điểm giảm 85,12. Đây là hai phép thay đúng một hành động với các lựa chọn khác cố định, không kết luận tối ưu toàn cục hay đưa ra phê duyệt cá nhân.
