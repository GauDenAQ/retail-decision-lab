# Khi nào có thể tách lịch mà vẫn giữ được nghiệm tốt nhất?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Bộ lập lịch v3 dùng hàm mục tiêu và các ràng buộc trong [hợp đồng điều phối](../../dispatch/CONTRACT.md). Điểm lớn hơn tốt hơn. Tiền giữ chỗ làm giảm hạn mức còn lại. Điểm ròng đã tính chi phí nên không trừ giữ chỗ thêm lần nữa. Đơn vị là đồng dự báo trong kỳ 30 ngày.

## 1. Quy về một quyết định cho mỗi khách

Đặt $C$ là tập khách còn quyền liên hệ và đã có lịch cũ, $A$ là phạt hủy, $B$ là phạt đổi đề xuất và $F$ là phạt đổi người. Lịch rỗng có điểm $S_0=-A|C|$. Với khách $i$, mỗi hành động $a$ biểu diễn cả đề xuất và nhân viên thực hiện, nếu cần. Một hành động bổ sung là bỏ qua, điểm tăng thêm và nhu cầu đều bằng 0.

Nếu $i$ là khách mới, mức tăng $r_{ia}$ là giá trị ròng. Nếu $i\in C$, cộng lại $A$ rồi trừ $B$ khi đổi đề xuất, hoặc trừ $F$ khi chỉ đổi người. Giữ nguyên cả hai thì không có khoản trừ. Một đề xuất ghi giá trị âm vẫn có thể được chọn vì giúp tránh phạt hủy. Khách bị chặn không có phạt hủy và không thể được chọn.

Viết $u_{ia}$ là vectơ gồm khoản giữ chỗ, một đơn vị trên đúng kênh, số phút của đúng người. Mỗi tọa độ không âm. Với hạn mức $H$ và $a_i$ là lựa chọn cho từng khách,

$$
\max S=S_0+\sum_i r_{i a_i}, \qquad \sum_i u_{i a_i}\le H.
$$

Đây là dạng ba lô nhiều lựa chọn, nhiều tài nguyên. Xem [Kellerer, Pferschy và Pisinger, Knapsack Problems](https://link.springer.com/book/10.1007/978-3-540-24777-7) về hai mở rộng này. Hàm `_candidates` dùng biểu diễn nhóm nhân viên của v0 rồi mở từng người đủ điều kiện. Với cuộc gọi cũ có thưởng giữ người, nhân viên cũ được xét riêng đúng một lần.

## 2. Loại lựa chọn không thể giúp cải thiện

Lấy điểm v2 đã kiểm là $L$, giá nguyên không âm $p$ theo hợp đồng, hệ số $D=10^6$. Đặt

$$
m_{ia}=D r_{ia}-p^\top u_{ia},\qquad M_i=\max_a m_{ia},\qquad
U=D S_0+p^\top H+\sum_i M_i.
$$

Đồng nhất thức sau đúng trên mọi lịch khả thi.

$$
U-D S=\sum_i(M_i-m_{i a_i})+p^\top\left(H-\sum_i u_{i a_i}\right).
$$

Mọi hạng vế phải đều không âm. Vì điểm là số nguyên, lịch tốt hơn phải đạt ít nhất $L+1$. Do đó nếu $M_i-m_{ia}>U-D(L+1)$ thì không lịch tốt hơn nào dùng được $a$. Phải giữ trường hợp bằng, kể cả đối với hành động bỏ qua. Hành động có $r_{ia}\le0$ có thể thay bằng bỏ qua mà không hại điểm hoặc khả thi. Lập luận này bảo toàn **giá trị tốt nhất nếu có thể cải thiện**. Các lịch đồng điểm với v2 không cần bảo toàn bởi v2 luôn thắng hòa.

## 3. Bỏ tài nguyên dư và tách thành phần

Với các lựa chọn còn lại đặt $l_{it}=\min_a u_{iat}$, $h_{it}=\max_a u_{iat}$. Nếu $\sum_i l_{it}>H_t$ thì nhánh cải thiện bất khả thi. Thay $u_{iat}$ bằng $u_{iat}-l_{it}$ và $H_t$ bằng $H_t-\sum_i l_{it}$. Phép trừ hợp lệ vì mỗi khách chọn đúng một hành động, có thể là bỏ qua. Khi $\sum_i h_{it}\le H_t$ theo số liệu trước phép trừ, tài nguyên $t$ đủ cho mọi tổ hợp còn lại. Bỏ tọa độ này không làm mất một xung đột thực nào.

Khi hai lựa chọn của cùng một khách đã trở thành cùng vectơ dùng tài nguyên, giữ lựa chọn điểm cao nhất. Nếu khách chỉ còn một lựa chọn, đưa vào phần cố định. Các khách còn lại nối với tài nguyên có nhu cầu dương trên ít nhất một lựa chọn. Hai thành phần liên thông khác nhau không chung khách và không chung bất kỳ hạn mức còn ràng buộc nào. Ghép nghiệm của các thành phần vì vậy bảo toàn khả thi. Điểm tối ưu được cộng theo thành phần. Trường hợp khách duy nhất có thể nhận tin hoặc cuộc gọi, hai phương án của khách vẫn là hai lựa chọn trên cùng một đỉnh, không được tách theo kênh.

### Nén các khách có cùng hai mẫu tiêu hao

Với $b$ khách cùng hai vectơ $x,y$ và lợi ích tương ứng $g_i^x,g_i^y$, chọn $q$ người theo $y$ thì mức dùng tổng là $(b-q)x+qy$. Sắp xếp chênh lệch $g_i^y-g_i^x$ giảm dần. Lấy $q$ người đầu là tốt nhất do đổi bất kỳ người đang chọn với một người có chênh lệch lớn hơn chỉ tăng điểm. Nén thành $b+1$ lựa chọn bằng tổng tiền tố, đồng thời lưu thứ tự để khôi phục từng khách. Vectơ đã loại các tài nguyên luôn dư, vì vậy phép đổi không thể phá một điều kiện vừa bỏ. Mỗi nhóm nhiều hơn hai lựa chọn được xử lý riêng từng khách.

## 4. Quy hoạch động theo tài nguyên còn dùng

Tính lại $U'$ theo lựa chọn nhóm và phần cố định, chỉ giữ giá các tài nguyên còn hoạt động. Đây là cận của nhánh cải thiện. Với mỗi nhóm, chi phí khi chọn một phương án là chênh lệch giữa lãi giảm trừ cao nhất của nhóm và lãi giảm trừ phương án. Chi phí này luôn không âm.

Mỗi lớp quy hoạch động lưu mức dùng của các tài nguyên còn có thể ảnh hưởng đến nhóm sau, cùng tổng chi phí thấp nhất và đường truy vết. Tại lần sử dụng cuối có thể có của tài nguyên $t$, cộng $p_t$ nhân phần chưa dùng rồi bỏ tọa độ $t$ khỏi khóa. Từ sau lớp này mọi cách nối đều độc lập với tọa độ đã bỏ. Hai tiền tố cùng khóa có đúng cùng các đuôi khả thi và cùng chi phí nối. Giữ tiền tố ít chi phí hơn là chính xác. Đây là ứng dụng nguyên lý loại biến theo thứ tự của [Dechter, 1999](https://www.sciencedirect.com/science/article/pii/S0004370299000594). Cách bỏ phần không còn ảnh hưởng có liên hệ với [Kawahara và cộng sự, 2017](https://globals.ieice.org/en_transactions/fundamentals/10.1587/transfun.E100.A.1773/_p) về tìm kiếm theo biên trong bài toán đồ thị.

Nếu tổng chi phí đã vượt $U'-D(L+1)$ thì mọi đuôi đều thất bại. Giải từng thành phần độc lập, trừ chi phí tối thiểu của phần vừa giải khỏi mức còn cho phép. Những thành phần chưa xét luôn có chi phí không âm. Khi đã hết thành phần, phần dư chia $D$ chính là số đồng vượt $L+1$. Bộ kiểm khả thi tính lại trực tiếp theo lịch xuất ra.

**Trội theo ngân sách.** Hai trạng thái có cùng số phút và lượt đã dùng, chỉ khác mức giữ chỗ $b$. Gọi $d$ là chi phí đã cộng. Khi ngân sách còn hiệu lực, $d-p_b b$ khác với $-D$ nhân điểm tiền tố đúng một hằng số chung. Nếu trạng thái chi ít hơn và có $d-p_b b$ không lớn hơn, nó thực hiện được mọi đuôi và đạt ít nhất cùng điểm. Có thể bỏ trạng thái tốn hơn. Đây là lý do phải trừ phần giá ngân sách, thay vì chỉ so $d$.

**Mã hóa không tràn.** Với hạn mức còn lại $h$, chọn $m=\operatorname{bitlength}(h)$ và một trường $m+1$ bit. Hai số hạng cộng riêng lẻ không vượt $h$, sau cộng thêm độ lệch $2^m-1-h$ thì tổng nằm trong $[0,2^{m+1}-2]$. Bit cao bật đúng khi tổng hai số vượt $h$. Không có nhớ sang trường kề. Khi $h=0$, cả hai số đầu vào bắt buộc bằng 0. Python xử lý số nguyên độ dài tùy ý. Các giá và cận không chuyển qua số thực trong phần bổ sung.

## 5. Đường dự phòng khi số trạng thái quá lớn

Phép tìm đầy đủ dừng khi đạt một trần, đánh dấu trên `stats` và tuyệt đối không dùng phần đã duyệt làm chứng cứ. Khi nguyên nhân là số trạng thái, liên kết hoặc phép chuyển, chạy một lượt bổ sung từ đầu.

- Với đúng một tài nguyên trong thành phần, chia dãy nhóm làm hai. Trong mỗi nửa, giữ điểm cao nhất ứng với từng lượng dùng. Ghép bằng cách quét lượng dùng nửa trái giảm dần và nửa phải tăng dần, giữ điểm tốt nhất ở nửa phải trong phần còn đủ chỗ. Khi chưa giảm số mức, mọi cặp khả thi đều được xét trực tiếp hoặc bị một cặp có điểm tốt hơn thay thế. Xem phương pháp ghép hai nửa của [Horowitz và Sahni](https://ecommons.cornell.edu/entities/publication/99202636-b9ee-4c26-b472-37512313c0bb). Nếu một lớp có hơn 4.096 mức, phương pháp giữ các thứ hạng trải đều theo lượng dùng, bổ sung trạng thái điểm cao nhất và lấp đủ 4.096 mức. Từ đó có thể bỏ sót cách ghép tối ưu.
- Với nhiều tài nguyên, giữ tối đa 96 trạng thái một lớp sau loại trội. Lấy 48 trạng thái chi phí thấp nhất và thêm 48 trạng thái có điểm tiền tố tốt nhất trong số còn lại. Các trạng thái khác có thể cho lời giải toàn cục tốt hơn. Bộ đếm `discarded` ghi số bị bỏ.

Bất kỳ kết quả nào thay được lịch cũ đều phải qua kiểm trực tiếp các điều kiện và đạt điểm cao hơn. Nếu hết hạn, hết nguồn lực hoặc lỗi trong phần bổ sung, giữ lịch khả thi tốt nhất đã kiểm. Các ngoại lệ ngoài nhóm được xử lý sẽ làm dừng hàm chứ không sinh ra lịch đã chứng minh.

## 6. Chứng minh độc lập và ý nghĩa từng cận

[review.py](review.py) xác minh lại hồ sơ v2, gọi bộ kiểm gốc để tính lại điểm và cận giá. Khi cần chứng nhận bổ sung, bộ kiểm dựng lại hành động trực tiếp từ đề, kể cả nhân viên, khả năng giữ lịch và mức phạt. Bộ kiểm không dùng nén nhóm hai lựa chọn tổng quát, mã hóa bit, thứ tự tìm kiếm hoặc trạng thái đã thăm của bộ lập lịch.

Đặt điểm lịch cuối là $P$, cận theo hợp đồng là $C=\lfloor U/D\rfloor$. Vì $U\le D(C+1)-1$, ngưỡng $D(C-P)-1$ trong `_raw` lớn hơn hoặc bằng ngưỡng cần giữ $U-D(P+1)$. Dùng ngưỡng rộng hơn không làm mất phản ví dụ. Bộ kiểm cố định khách chỉ còn một phương án, bỏ tài nguyên luôn đủ. Nếu chỉ có chọn hoặc không chọn với cùng chi phí, tối đa $q$ lượt có thể vừa hạn mức. Chỉ giữ $q$ người có lợi ích cao nhất vì có thể đổi người mà giữ nguyên tất cả tài nguyên. Từng người vẫn được tính ở một lớp riêng.

Quy hoạch động phản biện lưu **điểm thực cao nhất theo số dư**. Tại mỗi lớp, nếu số dư là $h$ và điểm hiện có là $V$, mọi lời giải nối đều không vượt

$$
\left\lfloor\frac{D V + p^\top h + \sum_{i\in R}\max_a(D r_{ia}-p^\top u_{ia})}{D}\right\rfloor,
$$

trong đó $R$ là tập khách còn lại. Tài nguyên không còn dùng được bỏ khỏi biểu thức. Nếu chỉ có một tài nguyên, số dư cũng có thể hạ đến tổng mức sử dụng lớn nhất của các khách còn lại vì mọi đuôi đều nằm dưới mức đó. Với một tọa độ, tiền tố điểm thấp hơn mà số dư không nhiều hơn luôn bị trội. Nếu không còn đường đạt $P+1$, bộ kiểm chứng minh $P$ tối ưu. Nếu bộ kiểm chạm trần thì giữ nguyên cận trước, kể cả khi nghiệm trùng công thức của đề kiểm soát.

| Thành phần | Ý nghĩa |
|---|---|
| `result.ceiling` và `status` | Giữ nguyên cận giá công khai của v2. Chỉ khi điểm bằng cận này mới ghi `BOUND_MET`. |
| `summary.upper` | Cận mạnh nhất của v2 hoặc điểm đã được kiểm độc lập là tối ưu. |
| `certificate = portfolio` | Điểm cuối bằng cận đã chứng minh trong hồ sơ v2. |
| `certificate = separation` | Bộ kiểm độc lập đã loại được mức hơn một đồng. |
| `certificate = open` | Lịch đã kiểm khả thi. Còn khoảng cách cận. |

Quy tắc không giảm điểm là hệ quả của so sánh trực tiếp. Ở chế độ chặt, v2 có chứng minh tối ưu hoặc hồ sơ v0 hợp lệ. V3 giữ lịch v2 hoặc thay bằng lịch điểm cao hơn. Nếu v0 hoặc v2 không tái lập tất định cùng đầu vào, bất đẳng thức chỉ áp dụng cho lần đã đối chiếu hoặc một cận tối ưu độc lập. Không tự nhận danh tính của lần chạy gốc chỉ qua dấu băm hay lời khai trong hồ sơ. Tùy chọn `reference` và `prior` nhận kết quả mới từ bên ngoài để kiểm lại đầy đủ. Cần môi trường đáng tin nếu xác minh thời gian thật, mã thực thi hay nguồn gốc lượt chạy.

## 7. Chi phí tính toán và giới hạn

Gọi $n$ là số khách, $a$ số hành động đã mở, $r$ số tài nguyên, $t_j$ số trạng thái trước lớp $j$, $b_j$ số lựa chọn ở lớp đó. Việc mở ứng viên có thể cần duyệt mọi cặp cuộc gọi và nhân viên đủ điều kiện trước lọc. Sắp xếp nhóm nhị phân tốn tối đa $O(n\log n)$ trong mô hình so sánh, phân thành phần tuyến tính theo số đỉnh và cạnh sau nén. Lượt chính dự trù $\sum_j t_j b_j$ phép chuyển, cộng chi phí sắp xếp để loại trội theo từng lớp và xử lý giá của các tài nguyên đóng. Số phép tính trên mỗi chuyển phụ thuộc cả số bit của khóa và số tài nguyên. Bộ kiểm dùng vectơ số dư thông thường, có thể tốn $O(r)$ cho một chuyển. Kích thước lớp chưa chặn có thể tăng theo tích số mức dùng của các tài nguyên cùng hoạt động.

Giới hạn mặc định từng lượt tính được khai báo ở [limits.py](limits.py) và [giao thức](PROTOCOL.md). Các trần là ngân sách thao tác, không phải hạn mức RAM do hệ điều hành cưỡng chế. Có thể tồn tại đồng thời lớp cũ và lớp mới, bản sao đề, các hồ sơ có trước, phương án truy vết và vùng nhớ của thư viện số. Đỉnh bộ nhớ quan sát là toàn bộ tiến trình, không cộng các đỉnh của từng giai đoạn. Thời hạn 12 giây kiểm tra định kỳ tính cho từng phần tìm, cứu và kiểm mới. Việc sao chép, vào thư viện, thao tác dài giữa hai mốc, xác minh v2, kiểm ngoại tuyến và chính v0/v2 không có cam kết thời gian thực. Không diễn giải tổng các trần mềm thành thời gian tối đa.

## 8. Vì sao một số đề có đáp án biết trước?

- Trong 601 SMS, không thể mua hai khoản 51 triệu cùng lúc. Cặp tốt nhất là khoản 51 triệu đầu tiên với khoản 50 triệu cuối, tổng điểm 10.074.999. Cuộc gọi riêng thêm đúng một đồng. Với các đề nối vùng, không có thay đổi lịch sử hoặc cuộc gọi nào gắn các khách 1–599. Hạn mức luôn dưới 102 triệu. Chỉ cần giữ khách 1 tốt nhất trong nhóm này rồi dùng `dispatch.audit.oracle` trên đề nhỏ.
- Với `powers`, tất cả cuộc gọi có thể ghép với cặp SMS tốt nhất. Với `proportional` và `ragged`, các cuộc gọi cho đúng một đồng điểm trên mỗi đồng giữ chỗ. Có tập cuộc gọi đạt đúng số dư sau cặp SMS, lần lượt là 16 khoản lũy thừa đầu hoặc nửa đầu dãy sinh. Tổng tất cả chi phí gọi dưới một triệu, nên chỉ chọn một SMS không thể đuổi kịp cặp tốt nhất. Cặp SMS có chi phí cao hơn cần ít nhất 102 triệu, vượt quỹ.
- Trong `teams`, phương án cơ sở từng khách là lấy điểm ứng dụng dương nếu có. Mỗi nhân viên có dưới 36 phút, tối đa hai cuộc gọi. Liệt kê từng khách và từng cặp cùng vùng, so phần tăng sau khi trừ điểm ứng dụng bị thay thế. Cộng các tối đa độc lập.
- Với `last_k`, $k$ khách thường không vừa quỹ. Để đủ $k$ khách phải lấy khoản cuối và $k-1$ khách thường có chi phí thấp hơn, bắt đầu ở chỉ số $k-1$. Chọn những người đầu tiên trong nhóm này có điểm cao nhất. Với $k=48,64$, lợi ích người cuối 3.290.000 lớn hơn chênh lệch $(k-1)^2$ giữa hai dãy thường. Dừng ở $k-1$ người không thể tốt hơn.

Công thức chỉ dùng trong kiểm soát phép đo. Chúng không được truyền vào phương pháp lập lịch hay bộ kiểm chứng nhận chung.
