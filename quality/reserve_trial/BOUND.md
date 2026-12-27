# RDL-107 · Khi nào cận 38/1.025 đúng?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận có điều kiện.** Với mỗi dãy đã ấn định trước, nếu các giả thiết dưới đây đúng, xác suất vượt vốn khi lấy trung bình cả bước hiệu chỉnh và cú sốc mới không quá $38/1025$, tức khoảng **3,7073%**. Đây là hệ quả toán học của quy tắc dừng. Cận không nói rằng mọi nghiệm cụ thể đã chọn đều có rủi ro dưới mức ấy. Nó cũng không định lượng lợi ích kinh tế.

## Phải cố định điều gì?

Ký hiệu $\mathcal F$ là thông tin trước hiệu chỉnh, gồm danh mục, thứ tự 21 ứng viên, quy tắc thực hiện và mọi ngẫu nhiên đã dùng riêng để lập phương án. Cố định $\mathcal F$ rồi xét **một** trong hai dãy. Phương án thứ $j$ có xác suất vượt thật $p_j$ dưới đúng luật bao. Biến cố là thiếu tổng hoặc vùng khi xét mọi vị trí nóng trên cùng một lần bốc nhiễu.

1. Bộ phương án, thứ tự và cách xác định biến cố độc lập với mẫu hiệu chỉnh khi đã biết danh mục. Không sửa quyết định bên trong một ứng viên theo các số đếm vừa thấy.
2. Có $m$ lượt nhiễu độc lập cùng phân phối. Với từng ứng viên, kết quả là một chỉ báo mỗi lượt và tổng $X_j$ có phân phối nhị thức $(m,p_j)$. Có thể dùng chung một hàng nhiễu giữa các ứng viên và hai dãy. Không yêu cầu $X_j$ độc lập theo $j$, cũng không yêu cầu các $p_j$ tăng dần.
3. Chỉ được chọn phương án thuộc **tiền tố** có $X_j\le k$ ở mọi mức đã đi qua, hoặc phương án dự phòng rủi ro bằng 0. Mỗi dãy có ngưỡng $k$ cố định. Không lấy lại một ứng viên nằm sau lần trượt đầu tiên.
4. Cú sốc mới độc lập với việc hiệu chỉnh và có cùng luật. Trần vốn, đơn vị, sai số và định nghĩa vi phạm giống hệt nhau. Kết luận cũng áp dụng cho biến cố được chứng minh là tập con của biến cố bao.
5. Mọi danh mục đều được xử lý theo quy tắc đó. Nếu ngừng khi có lỗi thì không loại danh mục khó rồi áp dụng cận cho tập còn lại. Phân tích là trên mô hình lý tưởng các luồng ngẫu nhiên độc lập. Các phép tái lập theo hạt chỉ kiểm việc thực thi với thuật toán giả ngẫu nhiên. Chúng không phải chứng minh độc lập xác suất cho từng bộ hạt đã cố định.

Phương án bão hòa dùng xác suất sử dụng bằng 1 cho từng khoản. Với $\Delta,q\ge0$, vốn không giảm theo xác suất sử dụng. Nếu kế hoạch bão hòa thỏa trần gốc trên tổng và từng vùng thì bảo đảm không có biến cố theo mô hình, kể cả khi mức tăng theo vùng thay đổi. Giả thiết này cần kiểm cho cả tử số và quy ước sai số. Chỉ gắn nhãn “bão hòa” không đủ.

## Chứng minh theo từng ngưỡng

Gọi $J$ là chỉ số được chọn sau khi xem mẫu hiệu chỉnh và $P_*=p_J$, hoặc $P_*=0$ nếu lùi. Với một $t\in(0,1]$ bất kỳ, lấy $j_t$ là vị trí đầu tiên có $p_j\ge t$. Nếu không có vị trí ấy thì sự kiện $P_*\ge t$ rỗng. Nếu có, $j_t$ đã xác định khi biết $\mathcal F$, dù người lập lịch không biết giá trị $p_j$. Khi $P_*\ge t$, người chọn phải đi đến ít nhất $j_t$ và mức đó đã qua kiểm. Vì vậy

$$
\Pr(P_*\ge t\mid\mathcal F)
\le \Pr(X_{j_t}\le k\mid\mathcal F)
\le \sum_{j=0}^{k}{m\choose j} t^j(1-t)^{m-j}.
$$

Bất đẳng thức thứ hai do đuôi trái nhị thức giảm theo xác suất thành công. Có thể ghép từng phép thử bằng cùng $U_i$ đều trên $[0,1]$ và đếm số $U_i$ không vượt xác suất đang xét. Việc ứng viên được chọn theo giá trị dự báo lớn nhất, có phá hòa hoặc nằm giữa tiền tố không thay lập luận.

Lấy tích phân theo $t$ và dùng công thức kỳ vọng của biến không âm bị chặn bởi 1. Với $0\le j\le m$,

$$
{m\choose j}\int_0^1 t^j(1-t)^{m-j}\,dt
=\frac{m!}{j!(m-j)!}\frac{j!(m-j)!}{(m+1)!}
=\frac1{m+1}.
$$

Vậy $\mathbb E[P_*\mid\mathcal F]\le(k+1)/(m+1)$. Theo kỳ vọng lặp, vế trái là xác suất vượt trên một lượt chấm mới khi lặp lại cả việc hiệu chỉnh. Lấy tiếp kỳ vọng theo danh mục giữ nguyên cận. Với $m=1024$, $k=37$, kết quả là $38/1025$. Nếu không có ngưỡng nào qua được, quy ước $k=-1$ cho cận 0 khi luôn lùi an toàn.

Cũng có thể nhìn vế phải của bất đẳng thức đuôi là xác suất phần tử thứ $k+1$ theo thứ tự tăng của $m$ số đều độc lập lớn hơn $t$. Phân phối này là Beta$(k+1,m-k)$ khi $k<m$, xem [bài giảng về thống kê thứ tự của Duke](https://www2.stat.duke.edu/courses/Spring12/sta104.1/Lectures/Lec15.pdf). Phân phối đó **chặn trên theo thứ tự ngẫu nhiên**, không phải hậu nghiệm của chính sách. Nếu tập ứng viên rất dày với biến cố lồng nhau $U\le p_j$, chọn mức $p_j$ cao nhất đạt thì rủi ro chọn được có thể tiến gần biến thứ tự đó. Không cần giả định lồng nhau để có bất đẳng thức.

### Các con số dễ nhầm

| Mục tiêu thiết kế | Ngưỡng đạt trên 1.024 | Xác suất qua ở ngay biên | Cận rủi ro trung bình mỗi dãy |
|---|---:|---:|---:|
| 2% | 11 | 1,6027% | 12/1.025 |
| 3% | 19 | 1,5040% | 20/1.025 |
| 4% | 28 | 1,9114% | 29/1.025 |
| 5% | 37 | 2,0894% | 38/1.025 |

Bốn ngưỡng là bốn thủ tục riêng trên cùng mẫu. Không được chọn mức theo lợi ích quan sát được rồi áp dụng cận trung bình của chính mức đó. Với hai dãy chính, tại $t=0{,}05$ phép hợp cho xác suất có ít nhất một dãy chọn nghiệm rủi ro từ 5% trở lên không quá $2\times0{,}0208935844=0{,}0417871688$ trên một danh mục. Đây là xác suất do mẫu hiệu chỉnh, khác với rủi ro chính sách trên lần chấm mới. Không tuyên bố bao đồng thời cho 1.000 danh mục.

Dùng duy nhất ngưỡng 5% cho cận thô $0{,}05+0{,}95\times0{,}0208935844\approx0{,}069849$. Con số này vẫn lưu trong `archive.json` ở `one_policy_marginal_bound` để theo dõi lập luận ban đầu. Tích phân mọi ngưỡng đem lại cận mạnh hơn trong `math_preliminary.json` ở `expected_probability`. Không lấy trung bình giữa hai cận.

## Ba cách làm mất bảo đảm

**Nhảy sau lần trượt.** Cho $m=2,k=0$, bốn ứng viên có rủi ro $1/2$ và số đếm độc lập giữa ứng viên. Mỗi ứng viên qua với xác suất $1/4$. Nếu thử hết sau khi trượt và lấy một ứng viên qua bất kỳ, nếu không thì lùi, rủi ro trung bình là $(1-(3/4)^4)/2=175/512>1/3$. Quy tắc tiền tố đúng chỉ dùng ứng viên rủi ro dương nếu mức đầu tiên qua, nên có rủi ro trung bình $1/8$.

**Thay luật bao.** Với phần log chung $\sigma Z$, chọn đầu mút 0,095 nếu $Z<0$ và 0,15 nếu $Z\ge0$ là cực đại trên đoạn. Phép mũ, chặn, nhân hệ số dương, cộng vốn, lấy phần dương, rồi cực đại đều không giảm. Do đó ở mọi lượt và mọi vị trí nóng, biến cố thực trong đoạn nằm trong biến cố bao. Nếu dùng $\sigma Z-\sigma^2/2$ thì $Z=0{,}12$ cho cực đại trong đoạn tại $\sigma=0{,}12$. Lấy hai đầu mút khi đó không đủ. Đổi thành hai vùng nóng, tương quan theo vùng, hạ trần hay tăng hệ số sử dụng cũng cần chứng minh riêng.

**Đổi đối tượng suy luận.** Nếu chọn giữa hai dãy sau khi xem mẫu, chặn $38/1025$ cho từng dãy định trước không tự động là chặn cho chiến lược chọn dãy. Khi mẫu hiệu chỉnh đã cố định, xác suất có điều kiện $p_J$ của nghiệm đang giữ có thể cao hơn cận trung bình. Ví dụ một ứng viên có $p=0{,}08$ vẫn có xác suất dương quan sát không lần vượt trong 1.024 lượt. Chỉ từ quyết định đã chốt, không thể khẳng định $p_J\le 38/1025$.

## Hai cổng còn đo điều gì?

**Rủi ro.** Với 1.000 danh mục độc lập cùng luật, mỗi phương pháp góp đúng một chỉ báo trên mỗi danh mục. Đuôi trái nhị thức tại 5% là 0,043348 ở 38 và 0,059815 ở 39. Phải có cả hai số đếm không quá 38 để qua. Nếu giả thuyết không “ít nhất một phương pháp có rủi ro biên từ 5%” đúng thì xác suất qua cả hai không vượt xác suất bác sai phương pháp đó. Không đòi độc lập giữa hai phương pháp trên cùng danh mục. Xem [NIST về cận nhị thức chính xác một phía](https://www.itl.nist.gov/div898/software/dataplot/refman2/auxillar/exacbino.htm).

Trong đúng mô hình độc lập nêu trên, $q\le38/1025$ cho xác suất qua riêng tối thiểu $\Pr\{\operatorname{Bin}(1000,38/1025)\le38\}\approx0{,}60376$. Xác suất qua cả hai có cận dưới thô $2\times0{,}60376-1\approx0{,}20752$. Đây là các cận lý thuyết, không phải dự báo hay kết quả chạy. Chẳng hạn nếu $q=3\%$ ở cả hai thì cận dưới tương ứng là 0,87616. Cổng vẫn hữu ích kiểm thực thi và giả thiết của lần mô phỏng thực tế. Không được bỏ cổng, thay chỉ báo bằng 2.048 lần chẩn đoán hoặc mở lại sau đổi ngưỡng.

**Kinh tế.** Định nghĩa $U$ là trung bình ba chênh lệch điểm dùng cùng hiện thực của hai phương pháp trên **một danh mục**. Ba thế giới dùng nhiễu của P04 với độ lệch chuẩn chung 0,095 và một vị trí nóng cố định, khác luật bao của cổng rủi ro. Kiểm định trung bình ghép cặp ở cổng sau là xấp xỉ. Nếu cổng đầu trượt thì không mở cổng sau. Khi phương sai mẫu bằng 0 cũng không tự kết luận có lợi ích. Trong quy tắc kiểm theo thứ tự, xác suất tuyên bố sai không vượt xác suất bác sai giả thuyết đúng đầu tiên, với mức chính xác thực tế của phép kiểm tương ứng. Xem [Learn then Test](https://arxiv.org/abs/2110.01052) về dùng thứ tự cố định để kiểm soát rủi ro.

Phương sai hữu hạn không cho bảo đảm hữu hạn mẫu của kiểm t. Phản ví dụ toán học sau không phải dữ liệu P04. Cho $U$ bằng 0,9 hoặc 1,1 với xác suất 0,4995 mỗi mức và bằng −999 với xác suất 0,001. Kỳ vọng bằng 0. Xác suất 1.000 quan sát không có cực âm và có đủ hai mức dương là $0{,}999^{1000}-2(0{,}4995)^{1000}>0{,}3676$. Trên sự kiện này trung bình ít nhất 0,9, sai số chuẩn không quá $0{,}1/\sqrt{999}$, nên cận dưới t một phía dương. Ví dụ cho thấy có thể bác sai nhiều hơn 5% trong một họ phân phối bất đối xứng. Cần báo ảnh hưởng của các danh mục cực trị và giữ nhãn **xấp xỉ**.

Cận rủi ro và cận bài lập kế hoạch không cho biết chênh lệch thu nhập kỳ vọng dương. Ngay khi cả hai thỏa một trần, rủi ro của hai phương pháp vẫn có thể khác nhau.
