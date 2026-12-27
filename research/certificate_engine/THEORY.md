# Cơ sở kiểm chứng bằng số nguyên

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đặt $S^*$ là điểm lớn nhất trên chính đề đã nộp theo [hợp đồng dispatch](../../dispatch/CONTRACT.md), đơn vị đồng dự báo cho 30 ngày. Mỗi đề cố định toàn bộ danh sách đề xuất, cửa sổ công việc, người và hạn mức. Bộ chứng minh không xét thời điểm trong ca, xác suất phản hồi hay diễn biến sau lập kế hoạch. Nghiệm hợp lệ theo đề có thể hoàn toàn thiếu ý nghĩa trên dữ liệu thật.

## 1. Cận trên từ giá bất kỳ

Cho mỗi khách $i$ một tập lựa chọn $A_i$. Mỗi lựa chọn là đề xuất gắn người đủ điều kiện nếu là cuộc gọi, hoặc bỏ qua. Khách bị chặn có đúng một lựa chọn bỏ qua với giá trị bằng 0. Khách từng có trong `prior` và chưa bị chặn bị trừ đúng một khoản theo hợp đồng nếu hủy, đổi đề xuất hoặc đổi người. Gọi $g_{ia}$ là giá trị **sau phạt**, kể cả khi bỏ qua, $u_{ia}$ là vectơ tài nguyên không âm và $H$ là trần. Tổng giá trị các lựa chọn chính là điểm lịch. Khoản giữ chỗ chỉ xuất hiện trong $u$, không trừ lại trong $g$.

Chọn số nguyên $D>0$ và giá nguyên không âm $q$. Với mỗi lịch khả thi chọn một $a_i$ cho mỗi khách,

$$
m_{ia}=Dg_{ia}-q^\top u_{ia},\qquad M_i=\max_{a\in A_i} m_{ia},\qquad
U=q^\top H+\sum_i M_i,
$$

$$
U-DS=\sum_i(M_i-m_{i,a_i})+q^\top\left(H-\sum_i u_{i,a_i}\right)\ \geq\ 0.
$$

Vì $S$ nguyên, $\lfloor U/D\rfloor$ là cận trên kể cả nếu $U<0$. Công thức là một trường hợp của [thư giãn Lagrange, Fisher 1981](https://econpapers.repec.org/article/inmormnsc/v_3a27_3ay_3a1981_3ai_3a1-18.htm). Mỗi giá trị số thực từ LP chỉ là gợi ý. Làm tròn thành số nguyên không âm rồi tính lại tất cả số hạng, không cần đối ngẫu tối ưu. Tầng đầu dùng $D=10^6$ đúng như `dispatch.audit`, các nút cục bộ dùng $10^9$. Mọi kiểm tra dùng int Python. Đối với nút cục bộ có các khách đã chốt đóng góp $F$, cộng thêm $DF$ vào $U$.

Nếu đã có lịch đạt ít nhất $L$, chỉ cần giữ khả năng đạt $L+1$. Từ đẳng thức trên, mọi lựa chọn mất hơn $U-D(L+1)$ đều bị loại khỏi việc chứng minh mức này. Dấu bằng vẫn phải giữ. Một phương án còn lại có thể có điểm dưới ngưỡng. Vì vậy cận tuyệt đối sau lọc luôn lấy tối đa với $L$ rồi lấy tối thiểu với cận trước lọc. Chứng thư kiểm $L$ giữa điểm lịch nộp và điểm tốt nhất đã được kiểm khả thi. Việc tìm ra lịch tốt hơn sau khi lọc không làm sai điều kiện đó.

## 2. Các phép thay thế không làm giảm điểm tối ưu

- Bỏ lựa chọn không hơn bỏ qua, vì bỏ qua tiêu thụ bằng 0. Từ đây chỉ cần giữ ít nhất một lịch tối ưu khi có nhiều lịch đồng điểm.
- Nếu tổng mức dùng lớn nhất riêng rẽ từng khách của một chiều không vượt trần, mọi tổ hợp đều thỏa chiều đó. Sau khi bỏ chiều này, hai lựa chọn của cùng khách có cùng lượng dùng ở mọi chiều còn hiệu lực chỉ cần giữ lựa chọn giá trị cao nhất.
- Nếu chỉ còn một lựa chọn, chốt lựa chọn ấy và trừ lượng dùng khỏi hạn mức còn lại. Loại mọi lựa chọn riêng lẻ đã không thể vừa với phần còn lại. Lặp đến khi ổn định. Một tập rỗng chứng minh không thể vượt $L$.
- Với các khách có đúng hai lựa chọn trên các chiều còn lại, một lựa chọn dùng 0 và lựa chọn kia dùng cùng vectơ $v\ne0$ giữa các khách, gọi $\delta_i$ là phần điểm tăng khi chuyển từ 0 sang $v$. Tối đa $K=\min_{j:v_j>0}\lfloor H_j/v_j\rfloor$ khách có thể dùng $v$. Giữ $K$ mức tăng dương cao nhất. Nếu một lịch từng chọn người bị loại, thay bằng người chưa chọn trong nhóm giữ lại không làm đổi tài nguyên hoặc giảm điểm. Các chiều bỏ trước đó vẫn an toàn vì đã xét *mọi* tổ hợp. Không áp dụng quy tắc này khi khách còn phương án thứ ba.

Các bước trên bảo toàn khả năng đạt hoặc vượt một ngưỡng. Chúng không bảo toàn tất cả nghiệm hòa, cũng không chứng minh số lần thay đổi nhỏ nhất.

## 3. Siết ràng buộc cho cuộc gọi nguyên

Với mỗi nhân viên còn $h$ phút, duyệt mọi bộ đếm cuộc gọi 12, 16, 20 phút phù hợp với kỹ năng và $\sum d n_d\le h$. Với mỗi độ dài đủ chỗ, đặt $c_d=\lfloor h/d\rfloor$ và trọng số $w_d=\operatorname{lcm}(c)/c_d$. Tính $b=\max \sum w_dn_d$ bằng duyệt nguyên. Thêm bất đẳng thức $\sum w_dx_d\le b$. Đây là cách dùng [mẫu ca trong bộ kiểm trước](../../quality/components_review/certificate.py).

Khi mô hình còn nhiều chiều, bổ sung hai họ bất đẳng thức cho từng cột cuộc gọi cụ thể, tổng quát hóa các ca 29 và 37 phút. Gọi $s$ là độ dài ngắn nhất còn dùng trong các cột của một người, $d$ là độ dài lớn hơn.

- Chọn $t$ cuộc gọi ngắn cụ thể với $ts+d_{\min}>h$, trong đó $d_{\min}$ là độ dài nhỏ nhất lớn hơn $s$. Trong tập gồm $t$ cột đó và mọi cột dài hơn, tối đa $t$ cột có thể được chọn. Nếu chọn $t+1$, ít nhất một cuộc phải dài hơn $s$.
- Với $k=\lfloor h/s\rfloor$, tính $w=k-\lfloor(h-d)/s\rfloor$. Tổng số cuộc ngắn cộng $w$ lần biến của **một** cột dài $d$ không vượt $k$, do có hoặc không có cuộc gọi đó. Không được nhân cùng trọng số cho tất cả cột dài một cách tùy tiện.

Chỉ thêm các hàng nhỏ để giữ bộ nhớ. Bỏ sót một bất đẳng thức hợp lệ chỉ làm cận yếu đi. Bộ kiểm dựng lại chính các hàng được dùng. Các hàng mới cũng chỉ có hệ số không âm.

## 4. Kiểm chính xác phần còn lại

**Quy hoạch động.** Sau $i$ khách, bảng lưu điểm lớn nhất ở từng vectơ dùng tài nguyên. Chuyển bằng cách thêm một lựa chọn của khách kế tiếp, loại vectơ vượt giới hạn. Hai tiền tố có cùng vectơ sẽ có chung mọi lựa chọn hậu tố hợp lệ. Quy nạp theo $i$ chứng minh giữ điểm cao nhất là đủ. Khi tìm lịch, mã hóa đường đi theo cơ số bằng số lựa chọn của từng khách. Khi kiểm, chỉ cần điểm.

**Ghép hai nửa một chiều.** Nếu chỉ còn một tài nguyên, lập hai bảng quy hoạch động riêng cho các khách ở vị trí chẵn và lẻ. Sắp nửa phải theo lượng dùng và tính cực đại điểm tiền tố. Với mỗi trạng thái bên trái dùng $x$, tìm giá trị tốt nhất của nửa phải dùng tối đa $H-x$ bằng tìm kiếm nhị phân. Mọi tổ hợp khả thi được xét qua cặp tương ứng. Kỹ thuật chia đôi dựa trên [Horowitz và Sahni](https://ecommons.cornell.edu/entities/publication/99202636-b9ee-4c26-b472-37512313c0bb).

**Cây phân nhánh.** Mỗi nút chia hai miền chọn và không chọn cùng một cột đang thuộc tập có ít nhất hai lựa chọn. Kiểm đủ cả hai nhánh, dùng cận tốt hơn giữa cận của cha và giá tính lại ở nút. Có thể bác bỏ miền nếu riêng các cột bắt buộc đã vượt trần. Tại nút chia, cận là giá trị lớn hơn của hai cận con, sau khi cắt ngưỡng tại $L$. Nếu một nhánh không tính xong, chỉ dùng cận đã chứng minh được. Không tin nhãn vô nghiệm hoặc tối ưu của thư viện. MILP chỉ gợi ý lịch khả thi, LP gợi ý giá hoặc cách chia.

## 5. Bác bỏ mức điểm bằng phép chiếu

Mở rộng [hậu kiểm trước](../../quality/components_review/residual/README.md) cho tài nguyên bất kỳ, cả khi không có giá ngân sách. Xét ngưỡng nguyên $T$ ở một nút. Đặt $B=U-DT$. Nếu âm, mức này không thể đạt. Nếu không, chỉ giữ các tọa độ có giá dương. Gộp theo vectơ dùng trên các tọa độ ấy, giữ phương án có lãi giảm trừ cao nhất rồi loại lựa chọn mất hơn $B$. Việc bỏ các ràng buộc giá 0 **mở rộng** miền. Kết quả loại trừ được là chứng cứ, kết quả còn khả dĩ không dùng làm lịch.

Sau khi trừ các phần bắt buộc, đặt $g_j$ bằng ước chung lớn nhất của các mức dùng còn lại trên chiều $j$ và $A_j$ bằng tổng cực đại riêng từng khách. Hạ trần còn lại xuống $\min(H_j,A_j)$ làm tròn xuống bội $g_j$. Đây là lượng tối đa có thể dùng, chưa khẳng định đạt được. Trừ phần tài nguyên chắc chắn dư nhân giá khỏi $B$. Chia mức dùng và trần mới theo $g_j$, nhân đơn giá với $g_j$. Trường hợp mọi mức dùng bằng 0 chọn $g_j=1$.

Ở từng nửa tập khách, quy hoạch động giữ tổng tổn thất nhỏ nhất theo vectơ sử dụng. Loại trạng thái mất hơn $B$ ngay vì các tổn thất đều không âm. Mỗi vectơ được đóng gói với cơ số riêng lớn hơn tổng cực đại của **cả hai** nửa trên chiều đó. Như vậy cộng hai mã không bao giờ sinh nhớ sang chiều kế tiếp. Hai tổng mã bằng nhau khi và chỉ khi các tọa độ tương ứng bằng nhau.

Dành chiều có nhiều khả năng dư nhất làm chữ số thấp nhất. Tại các chiều còn lại $j$, lượng dư chỉ cần duyệt từ 0 đến $\min(H_j,\lfloor B/q_j\rfloor)$. Mã của các chiều này ở nửa phải phải bằng phần bù chính xác của nửa trái. Ở chiều cuối, giả sử nửa trái dùng $x$ và mất $a$, nửa phải dùng $y$ và mất $b$, trần $H$, giá $q$. Sau khi trừ chi phí dư ở các chiều khác, còn $B'$. Ta cần

$$
y\le H-x,\qquad a+q(H-x)+(b-qy)\le B'.
$$

Cho mỗi nhóm mã ở nửa phải đã sắp theo $y$, lập cực tiểu tiền tố của $b-qy$. Chỉ cần một tìm kiếm nhị phân cho mỗi trạng thái trái và mỗi vectơ dư còn lại. Nếu không có cặp thỏa, mọi lịch có điểm nhỏ hơn $T$. Nút có thể ghi cận $T-1$. Đây là lý do bộ kiểm không cần lặp qua từng đồng dư của một ngân sách lớn.

## 6. Giới hạn của chứng thư

Nghiệm mới luôn phải qua `dispatch.audit` theo chính cận giá hợp đồng. Cận bổ sung có thể chứng minh tối ưu khi nhãn gốc vẫn là `FEASIBLE`. Mọi trường trong bản tóm tắt, sổ và danh sách thay đổi được tính lại. Cận tối ưu xác nhận giá trị theo giả định đã cho. Nó không xác nhận bộ sinh dữ liệu, danh tính người nộp, thời gian lịch sử, độ tốt của mô hình dự báo hay chất lượng triển khai thực.

Gọi $A$ là số cột sau lọc, $d$ là số chiều hoạt động, $K$ là số trạng thái tối đa của một bảng và $N$ là số nút. DP đầy đủ có thể cần $O(AKd)$ thời gian, $O(Kd)$ phần tử bảng, chưa tính độ dài số nguyên. Ghép một chiều thêm $O(K\log K)$ để sắp và tra. Với phép chiếu, nếu còn $W$ tổ hợp dư ở các chiều ngoài chiều chính thì một lần ghép tốn thêm $O((W+1)K\log K)$ và một số cố định bảng cỡ $K$. Chi phí có thể lặp ở mỗi nút. Đây không phải thuật toán đa thức cho mọi đề. Khi vượt ngưỡng, bỏ phép suy luận chưa hoàn tất và trả lại khoảng đã có chứng cứ. Một khoảng mở có thể chứa lịch đạt tối ưu thật.
