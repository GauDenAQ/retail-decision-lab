# Mô hình tái tục và cách kiểm cận

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Từ một sổ đến danh mục

Gọi $A_i$ là gốc sổ, $B_i$ là số dư có thể dịch chuyển, $b$ là số điểm cơ bản cộng thêm mỗi năm, $d_i$ là số ngày từ ngày đáo hạn đến ngày kết thúc kỳ mới. Tất cả tiền dùng nghìn đồng. Đặt $L=365\times10^4$. Một lựa chọn $j=(g,t,b)$ áp cho cả nhóm $g$. Nhóm bỏ trống tiếp tục chính sách cũ. Chỉ hạch toán tác động tăng thêm.

Xác suất giữ nguyên $p_{0i}$ và độ nhạy $\lambda_i$ như [P03](../../projects/P03/funding.py). Với $a$ là hoạt động, $v$ là mức quen kênh số, $p_0=0{,}26+0{,}4a+0{,}13v$ và $\lambda=0{,}010+0{,}021v$. Trường hợp $a>0{,}82$ đặt $p_0=1$. Sau ưu đãi,

$$
p_{1i}=1-(1-p_{0i})\exp(-\lambda_i f_t b),\qquad
(f_3,f_6,f_{12})=(1{,}12,1,0{,}82).
$$

Bộ chấm ẩn nhân $p_0$ với nhiễu nhu cầu, chặn trên ở 1, giữ nhóm chắc chắn tái tục và nhân $\lambda$ với nhiễu độ nhạy. Nhiễu do [bộ sinh](../../src/retail_lab/world.py) tạo. Từng người có cùng ngưỡng $U_i$ trong hai thế giới giả định $R_k=\mathbf{1}_{U_i<p_{ki}}$. Do đáp ứng đơn điệu, $D_i=R_1-R_0$ chỉ nhận 0 hoặc 1. Đây là giả định mạnh. Không thể quan sát đồng thời hai thế giới trên một sổ thật.

Với $M_i=\min(B_i,0{,}21 A_i)$, tăng ở sản phẩm là $A_iD_i$. Phần thay thế từ tiền khác là $M_iD_i$. Ngân hàng tăng ròng $(A_i-M_i)D_i$. Khoản chuyển nội bộ không tạo thêm vốn ngoài, song việc chuyển từ nguồn rẻ hơn vẫn làm phát sinh chênh chi phí nền. Trên một đường ẩn, cộng qua toàn bộ người được mời trong từng kỳ,

$$
Y_t=\sum_{i\to t}(A_i-M_i)D_i d_i,\qquad
C_i=0{,}40+\frac{d_i}{L}(b A_i R_1+60 M_i D_i).
$$

Với $Q_t$ là nhu cầu nghìn đồng-ngày trong [giao thức](PROTOCOL.md) và $s_t$ là lợi ích biên năm sau lãi nền, giá trị mỗi đường là

$$
F(x)=\sum_t \frac{s_t\min(Y_t,Q_t)-25(Y_t-Q_t)_+}{L}
-\sum_{i\text{ nhận đề nghị}}C_i.
$$

Chỉ $b A_iR_1$ chịu lãi ưu đãi. Thành phần $b A_iR_0$ dùng để báo số lãi trả cho người vốn đã ở lại. Không trừ nó lần thứ hai. Vốn gốc không được cộng thẳng vào lợi nhuận. Chi phí liên hệ trả một lần cho mỗi người được mời. Khi tính cam kết cứng, thay $R_1=1$ cho toàn bộ người được mời, cộng phí liên hệ. Các khoản còn lại là giá trị kinh tế khi chấm. Kiểm tra quỹ ưu đãi và trần gốc của từng kỳ bằng số nguyên với cùng mẫu. Chẳng hạn, nếu $a_i=100A_i$ thì bất đẳng thức quỹ là

$$
\sum_{i\text{ nhận đề nghị}}(b a_i d_i+40 L)
\le 5 \cdot365\sum_{i\text{ đủ điều kiện}}a_i.
$$

## Tương quan và sai mô hình

Mô phỏng $U_i=\Phi(\sqrt{\rho} Z+\sqrt{1-\rho}\,\varepsilon_i)$ với các biến chuẩn độc lập trước khi phối hợp. $\rho$ là tương quan của hai biến chuẩn tiềm ẩn. Giữ $p$ cố định, xác suất biên vẫn là $p$. Tương quan của hai chỉ báo tái tục còn phụ thuộc vào hai ngưỡng. Tại một giá trị $Z=z$,

$$
P(R_k=1\mid z)=\Phi\!\left(\frac{\Phi^{-1}(p_k)-\sqrt{\rho}z}{\sqrt{1-\rho}}\right).
$$

Đối chứng danh nghĩa dùng trực tiếp các xác suất biên dự báo. Phương án mới lấy trung bình có điều kiện ở năm nút Gauss–Hermite. Chia trọng số cho tổng để được phân phối chuẩn. Luồng từng kỳ trong mô hình là kỳ vọng có điều kiện trước khi áp trần nhu cầu. Luồng trong phép chấm được tạo từ các lần nhận nhị phân, áp trần trên từng đường rồi mới lấy trung bình. Có 128 cặp đường chuẩn đối dấu trong mỗi hạt. Khi thay điều kiện, các biến gốc $Z,\varepsilon$ được giữ nguyên. Không đưa hạt giống hoặc nhãn điều kiện vào bộ chọn.

Sự khác nhau này gây thiên lệch. Với $s_t>-25$, hàm lợi ích theo $Y_t$ là hàm lõm. Vì thế thay $Y_t$ bằng kỳ vọng có điều kiện trước khi chặn cầu sẽ đánh giá cao hoặc bằng trung bình giá trị. Dấu này chỉ đúng với cùng tham số và tích phân chính xác, không khẳng định được dấu sai lệch tổng khi xác suất và đường biên cũng sai. Ví dụ nhu cầu 100.000 trong một năm, $s=200$, lượng vốn mới 0 hoặc 200.000 cùng xác suất. Định giá tại lượng vốn trung bình được 2.000. Tính trên từng đường trước rồi lấy trung bình chỉ được 875. Năm nút cũng không cho tích phân chính xác của hàm có điểm gãy.

## Từ bốn đường biên đến quy hoạch nguyên

Gọi $F_r(x)$ là tổng sau tích phân xấp xỉ khi dùng đường biên $r$. Tập phân phối trên bốn đường là $(1-\eta)\pi+\eta q$, với $\pi=(0{,}4,0{,}2,0{,}2,0{,}2)$, $\eta=0{,}2$ và $q$ là phân phối bất kỳ trên cùng bốn điểm. Với $x$ cố định, trung bình theo $q$ nhỏ nhất khi đặt hết khối lượng vào một đường cho giá trị thấp nhất. Do đó

$$
J(x)=(1-\eta)\sum_r\pi_r F_r(x)+\eta\min_r F_r(x).
$$

Không thể bảo đảm hiệu quả với mọi đường ngoài tập. Mỗi đường chỉ đổi biên định giá, hệ số đáp ứng và cầu không gắn với nhãn đường. Vì vậy có thể gộp thành bốn đường pha trộn $s'_r=(1-\eta)\sum_i\pi_i s_i+\eta s_r$. Cực tiểu theo đường pha trộn chính là $J$.

Trong [planner.py](planner.py), $x_j$ nhị phân, mỗi nhóm chọn nhiều nhất một cột. Ma trận $H$ chứa phần quỹ và phần trần gốc dùng bởi từng cột, đã chia cho từng hạn mức. $B$ có một dòng cho mỗi nút và kỳ, lưu đóng góp của cột vào $Y/L$. $c$ chứa $Q/L$. $V_r$ lưu giá trị cột theo đường pha trộn, trước khi chặn cầu, đã trừ phí. $P_r$ lưu trọng số nút nhân $(s'_r+25)$ theo kỳ. Tối đa hóa $z$ với

$$
Hx\le\mathbf{1},\quad e\ge Bx-c,\quad e\ge0,\quad
z\le V_rx-P_re\ \text{với mọi }r.
$$

Do $P_r$ không âm, luôn có thể lấy $e=(Bx-c)_+$. Một cột có $V_{rj}\le0$ cho mọi $r$ có thể bỏ vì nó dùng nguồn lực và không giảm vốn dư. Với tối đa 12 nhóm, số phương án thô là $10^{12}$. Lập bảng mất $O(n T K h)$ cho $T=3$ kỳ, $K=3$ mức, $h=5$ nút. Bài nguyên có tối đa 108 biến nhị phân, 15 biến dư và một biến mục tiêu. Thời gian xấu nhất có thể tăng theo hàm mũ. Giới hạn 50.000 nút, sai số dừng tương đối bằng 0, tuyệt đối $10^{-7}$ ở mô hình. Lỗi giải hoặc vi phạm đều dừng, không đổi mẫu.

### Cận không cần gọi bộ giải

Dùng hỗn hợp đường pha trộn $a\ge0$ có tổng 1, giá nguồn lực $u\ge0$ và giá vốn vượt cầu $0\le v\le a^\top P$. Với mọi phương án khả thi,

$$
J(x)\le u^\top\mathbf{1}+v^\top c+
\sum_g \max\left(0,\max_{j\in g}\left[(a^\top V)_j-(v^\top B)_j-(u^\top H)_j\right]\right).
$$

Thật vậy, thay cực tiểu bằng trung bình theo $a$ chỉ nâng giá trị. Trừ phạt $(a^\top P)e$ không lớn hơn trừ $v^\top(Bx-c)$. Cộng $u^\top(\mathbf{1}-Hx)$ không âm, sau đó bỏ ràng buộc liên nhóm và lấy lựa chọn tốt nhất từng nhóm. Bên phải là cận trên kể cả khi giá chưa tối ưu. Bộ lập kế hoạch lấy gợi ý giá từ thư giãn tuyến tính. [Bộ kiểm](validator.py) dựng lại chính sách từ dữ liệu gốc, kiểm dấu và tính cận cho tất cả cột, kể cả cột đã bỏ. Đây là cận trên số thực tính với sai số máy, không phải chứng minh chính xác bằng số hữu tỉ.

### Kiểm giá trị nghiệm nguyên khi cận còn khoảng hở

Đổi riêng các dòng được chọn giữa phương án danh nghĩa và phương án bền vững rồi tính lại mục tiêu, bảng tiền và dấu vân tay là phép thử quan trọng. Ở hạt phát triển 4501, mục tiêu bền vững giảm 5.480,92 nghìn đồng khi nhận các dòng danh nghĩa. Đổi theo chiều kia làm mục tiêu danh nghĩa giảm 4.556,22. Cả hai phương án vẫn khả thi và dưới cận trên. Bộ kiểm đầu tiên bỏ lọt cả hai vì không còn nghiệm gốc để so sánh trực tiếp.

[Phép kiểm bổ sung](proof.py) gọi cận trên vừa tính là $U$. Thêm lựa chọn rỗng có giá trị 0 vào từng nhóm. Gọi $m_j$ là biểu thức trong ngoặc vuông của cận trên và đặt $d_j=\max_{k\in g}m_k-m_j$ với $j\in g$. Với mọi cách chọn khả thi đúng một lựa chọn mỗi nhóm, kể cả lựa chọn rỗng, bất đẳng thức trước khi bỏ điều kiện liên nhóm cho ta

$$
J(x)\le U-\sum_{j:x_j=1}d_j-u^\top(\mathbf{1}-Hx).
$$

Mọi số hạng bị trừ đều không âm. Khi mới chọn xong một số nhóm, gọi $R$ là phần hạn mức còn lại và $T$ là tổng mức dùng lớn nhất của từng nhóm chưa chọn. Tính riêng từng nguồn lực. Dù tiếp tục thế nào, phần hạn mức cuối còn lại cũng không dưới $(R-T)_+$. Vì vậy nếu

$$
\sum_{j\ \text{đã chọn}}d_j+u^\top(R-T)_+> U-J_\text{nộp}+10^{-5}
$$

thì cả nhánh không thể có nghiệm tốt hơn. Bỏ trước các lựa chọn có $d_j$ vượt riêng vế phải là trường hợp đặc biệt của quy tắc này. Nếu vượt hạn mức tại bất kỳ bước nào cũng được bỏ nhánh vì mọi tiêu hao đều không âm. Trong mã, hạn mức được trừ bằng số nguyên, còn giá $u$ được chia cho từng hạn mức để tương ứng với đơn vị gốc.

Các lá chưa bị loại được tính trực tiếp bằng dòng vốn, trần nhu cầu, phí và bảng đường biên do bộ kiểm dựng lại. Nếu có một lá tốt hơn mục tiêu nộp trên $10^{-5}$ nghìn đồng hoặc không có lá khớp mục tiêu trong cùng dung sai thì bác bỏ. Bộ kiểm không gọi mã lập kế hoạch, bộ giải hoặc hàm chấm chính. Nó chỉ xác nhận giá trị của phương án khả thi, chấp nhận nghiệm đồng hạng. Không khẳng định một bộ giải cụ thể đã chọn chính xác các dòng này.

Thuật toán vẫn có thời gian xấu nhất theo hàm mũ. Xét từng lô tối đa 4.096 tiền tố trước khi mở rộng mỗi nhóm. Dừng và bác bỏ nếu hơn 60 triệu nhánh được đề xuất cho một cây hoặc $U>10^7$ nghìn đồng. Hai giới hạn kỹ thuật này dành cho cỡ dữ liệu thí nghiệm. Không chuyển một trường hợp hết ngân sách kiểm tra thành kết luận tối ưu. Bộ kiểm chưa dùng số học khoảng. Việc đổi mô hình, cỡ tiền, kiểu số hoặc dung sai có thể đòi hỏi kiểm lại độ ổn định số.

Bộ kiểm tự tính thứ tự của các quy tắc đơn giản, dùng đa thức Hermite từ NumPy, so ngưỡng chuẩn theo chiều ngược lại, đối chiếu sổ tiền và điều kiện cứng. Kiểm thử nhỏ dùng tích Descartes, nút Hermite giải tích và hàm phân phối chuẩn từ thư viện chuẩn. Việc lặp lại phép tạo hồ sơ, giả định và nhiễu bằng cùng bộ sinh chưa kiểm tra được độ đúng của thế giới giả định.
