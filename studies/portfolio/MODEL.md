# P08 · Mô hình nhân tố và cách kiểm cận

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Kết quả và lệnh chạy](README.md) · [Khớp nhân tố](factors.py) · [Bộ giải](optimize.py) · [Bộ kiểm](validator.py)

## 1. Miền quyết định chung

Gọi $b$ là danh mục hiện tại, $b_j=1/24$, $w$ là tỷ trọng mới và $F=10\,000$ là quy mô quỹ, đơn vị triệu đồng. Cả ba chính sách cùng chọn từ tập

$$
\mathcal W = \{w : \mathbf 1^\top w=1,\quad 0\le w_j\le 0.10,\quad Bw\le h\}.
$$

Ma trận $B$ có ba hàng tổng theo sản phẩm (trần 0,47), bốn hàng tổng theo vùng (trần 0,37), một hàng âm của tổng ngắn hạn (vế phải −0,42), sau đó là 800 hàng lỗ lịch sử (trần 0,115). Bộ giải ứng viên bỏ hàng có phần tử lớn nhất không vượt vế phải vì mỗi tích vô hướng với $w$ là tổ hợp lồi. Bộ kiểm vẫn xét đủ hàng. Đây là trần trong mẫu. Khi chấm, ghi riêng số hàng mới vượt mức đó.

Đối chứng $w^0=b$ nếu khả thi. Nếu cần sửa, chọn $w^0$ tối thiểu hóa $\lVert w-b\rVert_1$ trên $\mathcal W$. Một nửa khoảng cách này chính là tỷ lệ vốn đổi chỗ, do tổng tỷ trọng trước và sau bằng nhau. Khi có nhiều cách sửa tối thiểu, chấp nhận nghiệm của LP, không dùng điểm ngoài mẫu phá hòa. Tất cả chính sách tính phí từ $b$, kể cả khi $w^0$ đã khác $b$. Nếu $\mathcal W$ rỗng, lượt chạy dừng với lỗi.

Với ma trận lỗ $L$ gồm $N$ hàng cùng trọng số, hàng $i$ là véc tơ $\ell_i^\top$. Biên trước lỗ là $r$. Đặt $\alpha=0.95$, $m=N(1-\alpha)$, $\lambda=0.45$, $k=F\times 0.0038/2$. Điểm của một danh mục là

$$
S_L(w)=F\left[(r-\bar\ell)^\top w-\lambda C_L(w)\right]-k\lVert w-b\rVert_1.
$$

Khoản phạt $F\lambda C_L(w)$ chỉ biến sở thích rủi ro thành điểm. Lợi nhuận sau phí là $F(r-\bar\ell)^\top w-k\lVert w-b\rVert_1$. [Rockafellar và Uryasev, công thức 9–10](https://sites.math.washington.edu/~rtr/papers/rtr179-CVaR1.pdf) cho cách biểu diễn ngưỡng dùng trong LP lịch sử. Với phân phối rời rạc, cần xử lý phần khối lượng ở biên như trong [nghiên cứu tiếp theo của hai tác giả](https://sites.math.washington.edu/~rtr/papers/rtr187-CVaR2.pdf).

$$
C_L(w)=\min_{u\in\mathbb R}\left\{u+\frac{1}{m}\sum_i(\ell_i^\top w-u)_+\right\}
=\max_{q\ge0,\ \mathbf1^\top q=1,\ q_i\le1/m}q^\top Lw .
$$

Để thấy hai vế bằng nhau, với mọi $u$ và $q$ khả thi, trừ $u$ khỏi từng lỗ rồi bỏ phần âm thì tổng có trọng số chỉ tăng. Thay từng trọng số bằng trần $1/m$ trên phần dương cho cận trên ở vế trái. Chọn $u$ đúng lỗ đứng thứ $\lceil m\rceil$ khi xếp giảm dần, đặt trọn trọng số $1/m$ cho các hàng cao hơn, rồi chia phần còn lại giữa các hàng bằng $u$. Hai bất đẳng thức khi đó cùng đạt dấu bằng. Điều này giải thích cả trường hợp hòa và $m$ không nguyên.

## 2. Ước lượng từ 800 hàng đã biết

LP lịch sử tối đa hóa trực tiếp $S_L$ trên 800 hàng. Chỉ 40 hàng xác định đuôi. [El Karoui, Lim và Vahn](https://arxiv.org/abs/1111.2091) nghiên cứu bất định của ước lượng kỳ vọng và CVaR khi tối ưu danh mục. [Ledoit và Wolf](https://www.ledoit.net/honey.pdf) phân tích việc giảm sai số ước lượng hiệp phương sai bằng phép co. Ở đây ta giảm số tham số bằng giả định cấu trúc và gộp ô. Các hệ số và thuật toán dưới đây do nhóm thí nghiệm đặt riêng, không áp dụng công thức chọn cường độ co của hai công trình.

Trong [bộ sinh P08](../../projects/P08/model.py), mỗi hàng có cú sốc chung và các cú sốc độc lập theo sản phẩm, vùng, ô. Với các nhóm $p,t,g$ đánh số từ 0, biên là $0.038+0.017p+0.011t+0.0011g$. Tỷ lệ lỗ trước chặn là

$$
(0.009+0.007p+0.004t+0.0008g)
\exp\!\left(0.63Z-0.63^2/2\right),
\quad Z=\sqrt{\rho}\,Z_0+
\sqrt{(1-\rho)/3}\,(Z_p+Z_g+Z_j).
$$

Bộ sinh chặn lỗ trong khoảng $[0.0001,0.16]$. Biết dạng phân nhóm của bài toán giúp ứng viên khi giả lập đúng cấu trúc. Trong [phần ước lượng](factors.py), hệ số và cận riêng của bộ sinh không đi vào bộ khớp. Dữ liệu cần là 24 nhãn nhóm và ma trận lịch sử có tỷ lệ lỗ dương.

1. Tính ma trận hiệp phương sai mẫu của logarit tỷ lệ lỗ. Gọi $v$ là trung bình đường chéo.
2. Lấy trung bình các hiệp phương sai giữa hai ô khác sản phẩm và khác vùng để ước lượng phương sai chung $v_0$. Giữa các ô chỉ cùng sản phẩm hoặc chỉ cùng vùng, trừ $v_0$ khỏi trung bình tương ứng để được $v_P,v_G$. Phần còn lại là $v_I=v-v_0-v_P-v_G$. Chặn từng thành phần âm về 0 và chuẩn hóa tổng về $v$.
3. Ước lượng mức lỗ của ô bằng $\exp(\operatorname{mean}(\log L_j)+v/2)$. Chiếu 24 mức này lên mô hình cộng theo sản phẩm, kỳ hạn và vùng. Trên lưới cân bằng, mức khớp là tổng ba trung bình nhóm trừ hai lần trung bình chung. Cách này dùng bảy bậc tự do và loại bỏ tương tác riêng giữa các nhóm. Chặn mức khớp $\mu_j$ trong $[10^{-10},1]$.
4. Xét hai mức $d\in\{0,0.5\}$. Phương sai chung tăng thêm $d(v_P+v_G+v_I)$, ba thành phần còn lại cùng nhân với $1-d$. Tổng phương sai logarit trước chặn giữ nguyên. Mức 0,5 là trung điểm giữa giữ cấu trúc khớp và chuyển toàn bộ phương sai riêng sang thành phần chung. Không dùng kịch bản chấm để chọn mức này.

Với mỗi mức $d$, dùng tổng bốn nhân tố chuẩn nhân căn phương sai tương ứng, gọi là $X_j$. Xây hàng lỗ theo $\min(1,\mu_j\exp(X_j-v/2))$. Dùng cùng lưới [Sobol](https://www.mathnet.ru/eng/zvmmf7334) 32 chiều qua hàm phân vị chuẩn, $2^{14}$ điểm, xáo trộn cố định với `rng=0`. Đây là tích phân số của mô hình đã ước lượng, không biến 800 quan sát thành 16.384 quan sát độc lập. Chênh lệch giữa dự báo và kết quả chấm vẫn có thể do sai dạng phân phối hoặc lưới tích phân.

## 3. Lợi thế thấp nhất và mặt phẳng cắt

Với hai ma trận khớp $L_0,L_1$, mục tiêu của ứng viên là

$$
\max_{w\in\mathcal W} H(w),\qquad
H(w)=\min_{d\in\{0,1\}}\{S_{L_d}(w)-S_{L_d}(w^0)\}.
$$

Chỉ số $d$ trong công thức này đánh số hai ma trận theo thứ tự ở trên. Vì $w^0$ khả thi, giá trị tối ưu ít nhất bằng 0. Cam kết này chỉ dành cho hai ma trận hữu hạn. [Zhu và Fukushima](https://www.amp.i.kyoto-u.ac.jp/tecrep/ps_file/2005/2005-006.pdf) xét CVaR xấu nhất dưới nhiều dạng bất định phân phối. [Huang và cộng sự](https://www.sciencedirect.com/science/article/pii/S0377221709005104) so với quyết định tốt nhất ứng với từng phân phối. Trong bài này mốc so sánh cố định là $w^0$, và ta chỉ xét hai ma trận, không bao trùm mọi hỗn hợp của chúng.

Tại một điểm thử $a$, chọn véc tơ trọng số đuôi $q$ đạt cực đại trong biểu diễn CVaR của ma trận $L_d$. Đặt

$$
f=F(r-\bar\ell_d-\lambda L_d^\top q),\qquad c=S_{L_d}(w^0).
$$

Với mọi $x$ khả thi, $H(x)\le f^\top x-c-k\lVert x-b\rVert_1$. Lý do là lấy một $q$ có thể đánh giá thấp CVaR ở $x$, do đó làm điểm cao hơn. Thêm bất đẳng thức $z\le f^\top x-c$ cho từng mặt phẳng. LP chính tối đa hóa $z-k\sum_j y_j$ với $y_j\ge\pm(x_j-b_j)$. Các mặt phẳng còn thiếu chỉ làm bài toán lỏng hơn, nên giá trị LP là cận trên. Lưu giá trị $H$ cao nhất từ các điểm đã chấm đủ hai ma trận làm cận dưới.

Khởi tạo bằng $w^0$. Mỗi vòng thêm hai mặt phẳng rồi giải LP chính. Dừng khi chênh cận không quá 0,025 triệu đồng quy đổi. Nếu hết 100 vòng mà chưa đủ cận, báo lỗi. [Künzi-Bay và Mayer](https://link.springer.com/article/10.1007/s10287-005-0042-0) mô tả hướng phân rã bài toán CVaR bằng phương pháp chữ L. Phiên bản ở đây xây các mặt phẳng trực tiếp từ thứ tự lỗ và xuất thêm bằng chứng để kiểm tra.

## 4. Kiểm chứng cận mà không giải lại

Chọn trọng số không âm tổng bằng 1 cho một số mặt phẳng. Gọi $\bar f,\bar c$ là trung bình có trọng số. Vì mỗi mặt phẳng cho cận trên, tổ hợp lồi của chúng vẫn cho cận trên. Với bất kỳ $\eta\ge0$ cho các hàng $Bx\le h$ và $\nu$ tự do cho tổng tỷ trọng, đặt $u=\bar f-B^\top\eta-\nu\mathbf1$. Khi đó

$$
H(x)\le \nu+\eta^\top h-\bar c+
\sum_j\max_{t\in\{0,b_j,0.10\}}\{u_jt-k|t-b_j|\}.
$$

Thật vậy, cộng $\eta^\top(h-Bx)+\nu(1-\mathbf1^\top x)$ vào cận trên không làm nó nhỏ đi tại $x$ khả thi. Cực đại riêng từng tọa độ trên đoạn $[0,0.10]$ chỉ cần xét hai đầu và điểm gãy $b_j$ do biểu thức tuyến tính trên từng đoạn.

- Ứng viên lưu từng điểm thử có trọng số dương trong chứng cứ, số hiệu ma trận, trọng số trộn và các giá đối ngẫu. Bộ kiểm lập lại các mặt phẳng, xác minh các trọng số, so cận trên với giá trị thật của nghiệm trên hai ma trận.
- LP lịch sử giữ nguyên tỷ trọng từ mã cũ. Một LP phụ chỉ tìm bằng chứng cho nghiệm đã có, gồm phân chia khối lượng đuôi giữa những hàng gần ngưỡng và các giá đối ngẫu. Bộ kiểm xác minh $q$ khả thi, áp dụng công thức với một ma trận và $\bar c=0$. Dung sai chênh cận là $10^{-5}$ triệu đồng quy đổi.
- Bài sửa chia đều dùng $\bar f=0,\bar c=0,k=1$. Cận áp dụng cho giá trị âm của khoảng cách L1. Dung sai là $10^{-8}$ theo tỷ trọng.

[Bộ kiểm](validator.py) tính lại tổng tỷ trọng, lợi nhuận, lỗ đuôi và điểm từ dữ liệu tái tạo. Nó dùng tổng phần vốn mua thêm thay cho một nửa tổng biến động tuyệt đối và xếp lỗ giảm dần thay cho hàm phân vị. Nó dùng chung hàm tạo dữ liệu và khớp nhân tố để tái tạo đúng bài toán, nên vẫn có rủi ro sai chung ở hai hàm đó. [Các phép thử](test_portfolio.py) dùng ma trận Hadamard trực giao để kiểm hệ số khớp đã biết và so cận với LP đầy đủ trên ba bài nhỏ. Đây là kiểm chứng số học có dung sai. Nó không chứng minh tối ưu ngoài mẫu.

## 5. Chi phí tính toán và giới hạn

Với $p=24$ ô, $n=800$ hàng lịch sử, $R=2$ ma trận khớp, $M=16\,384$ điểm một ma trận và $K$ vòng, ước lượng hiệp phương sai tốn $O(np^2)$. Mỗi vòng tính lỗ và xếp thứ tự tốn $O(RM(p+\log M))$, ngoài chi phí giải LP gồm $2p+1$ biến và tối đa $n+8+2p+RK$ bất đẳng thức. Bộ nhớ chứa dữ liệu và hệ số chính có bậc $O(np+RMp+p^2+RKp)$, chưa tính vùng làm việc nội bộ của HiGHS.

Ràng buộc lịch sử không loại được vi phạm tương lai. Mô hình gộp theo nhóm có thể bỏ sót các tương tác, giả định tỷ lệ lỗ dương và một cấu trúc lưới cân bằng. Không có phụ thuộc theo thời gian hay chi phí thanh khoản phi tuyến. Cần kiểm định độc lập trên cơ chế sinh khác, thử độ nhạy lưới tích phân và định lượng mất mát khi cấu trúc nhóm thay đổi trước khi cân nhắc áp dụng.
