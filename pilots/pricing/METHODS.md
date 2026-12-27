# P02 · Mô hình, thuật toán và kiểm cận

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Một danh mục, ba lựa chọn ngoài

Cố định trạng thái kế hoạch $w$. Mỗi hồ sơ $i$ có khối lượng $q_i>0$, chuẩn hóa $\sum_i q_i=n$. Hồ sơ có thể giữ gói cũ, dùng dịch vụ lẻ hoặc ngừng dùng. Gọi $z_i$ là tổng trọng số của ba lựa chọn này và $g_i$ là tổng lãi cả năm nhân trọng số tương ứng. Khi chưa mở danh mục mới, lãi kỳ vọng là $b_i=g_i/z_i$. Lãi khi ngừng dùng bằng 0, trọng số bằng 1.

Một lựa chọn $j$ có phí tháng niêm yết $f_j$, mức số dư miễn phí $h_j$ và quyền lợi theo bậc. Số dư đại diện $B_i(w)$ đã chịu biến động. Phí phải trả khi chọn là $p_{ij}=f_j\,\mathbf{1}\{B_i(w)<h_j\}$. Trọng số lựa chọn theo [P02](../../projects/P02/market.py) viết gọn thành

$$
a_{ij}=\exp(A_{ij}-\beta_i p_{ij}), \qquad
P_{ij}(D)=\frac{a_{ij}}{z_i+\sum_{k\in D}a_{ik}}.
$$

$A_{ij}$ gồm mức phù hợp, sở thích, sức hút quyền lợi và cầu. Khi thay riêng phí của một gói và giữ miễn phí cố định, độ co giãn xác suất chọn theo giá niêm yết là $-\beta_i p_{ij}(1-P_{ij})$ với giá dương. Dùng quy tắc đạo hàm thương cho $P_{ij}$ sẽ thấy ngay hệ số $1-P_{ij}$. Nhạy phí $\beta_i$ và độ co giãn là hai đại lượng khác nhau. Người đang được miễn không thay trọng số theo phí niêm yết trong mô hình này.

Đặt $m_{ij}$ là lãi năm nếu chọn gói. Tiền thu thêm gồm phí thực trả và biên đóng góp trên chi tiêu tăng thêm, đã trừ phí phục vụ và chi phí cấp quyền lợi theo số lần sử dụng trong 12 tháng. Xác suất dùng được chặn từng tháng trước khi cộng. Mỗi bậc mở còn tốn $12\times0,85$ nghìn trên mỗi hồ sơ, kể cả hồ sơ không nhận gói. Lãi tăng thêm là

$$
G(D,w)=\sum_i q_i\left(\frac{g_i+\sum_{j\in D}a_{ij}m_{ij}}
{z_i+\sum_{j\in D}a_{ij}}-b_i\right)-10{,}2n|D|.
$$

Trong [policy.py](policy.py), quy đồng để thay tử số tăng thêm bằng $\sum_j a_{ij}(m_{ij}-b_i)$. Việc trừ lãi cũ một lần là cần thiết vì người chuyển từ gói cũ đã mang lại lợi nhuận trước khi chuyển. [audit.py](audit.py) tính dòng tiền tuyệt đối rồi trừ lãi cũ ở cuối. Hai phép tính có thứ tự khác nhau nhưng cùng phải cho một giá trị trong dung sai.

**Kiểm tay.** Một hồ sơ, $z=3$, $g=12$, hai gói có trọng số đều bằng 1 và lãi nếu chọn lần lượt 10, 14. Bỏ qua chi phí mở, lãi tăng thêm khi chào cả hai là $36/5-4=3,2$. Tính riêng từng gói rồi cộng cho $1,5+2,5=4$, thừa 0,8. Trừ chi phí mở, kết quả đúng của danh mục hai gói là $3,2-20,4=-17,2$.

[Train, chương 3, mục 3.1 và 3.3.2](https://eml.berkeley.edu/books/choice2nd/Ch03_p34-75.pdf) giải thích công thức logit và giả định độc lập với lựa chọn không liên quan. Trong mỗi hồ sơ, tỷ số xác suất của hai gói không đổi khi thêm gói thứ ba. Nếu hai gói thay thế gần hoàn hảo thì mô hình có thể phóng đại tỷ lệ chọn chung. [Nghiên cứu về chi phí sản phẩm trong bài chọn danh mục](https://arxiv.org/abs/2109.03357) là tài liệu phương pháp, không phải nguồn hệ số.

## Giảm mức bỏ lỡ hay bảo vệ mức lãi thấp nhất?

Giả sử $W$ gồm sáu trạng thái đã chốt trong [giao thức](PROTOCOL.md), $\mathcal D$ là lưới 1.872 danh mục. Với từng trạng thái tính $U_w=\max_{d\in\mathcal D}G(d,w)$. Đặt

$$
R(d)=\min_{w\in W} (G(d,w)-U_w), \qquad
F(d)=\min_{w\in W} G(d,w).
$$

`candidate` tối đa hóa $R$, `worst` tối đa hóa $F$. Với `guard`, giới hạn có thêm trần phí và mức số dư miễn ở hai bậc đầu. Cả hai bậc đầu đều còn $2\times1\times2=4$ cấu hình. Bậc ba giữ 13 lựa chọn kể cả trống, còn $4\times4\times13=208$ danh mục. Vẫn lấy $U_w$ trên toàn bộ 1.872 danh mục để đo cái giá bỏ lỡ do áp dụng trần.

**Phản ví dụ.** Với hai trạng thái và hai danh mục có điểm A là $(100,-10)$, B là $(70,0)$, ta có $U=(100,0)$. A có $R=-10$, B có $R=-30$. A thắng theo mức bỏ lỡ nhưng thua theo sàn vì $-10<0$. Mục tiêu nào cũng có thể chấp nhận một trạng thái lỗ khi bắt buộc mở gói.

[Bản nghiên cứu của Rusmevichientong và Topaloglu, phần mở đầu](https://people.orie.cornell.edu/huseyin/publications/logit_robust.pdf) dùng tập bất định của tham số lựa chọn và tiêu chí trường hợp xấu nhất. Thử nghiệm ở đây dùng sáu điểm hữu hạn, so thêm mục tiêu bỏ lỡ và giữ chi phí thực hiện. Không áp dụng kết quả về nghiệm dạng đặc biệt của bài báo cho bài nhiều nhóm và nhiều mức miễn.

## Chứng nhận trên lưới

1. Tính trước 36 gói riêng cho mỗi trạng thái. Với mỗi cặp bậc đầu, tạo khối 13 hàng cho mọi tùy chọn bậc ba. Hàng thiếu bậc ba có trọng số và lãi bằng 0, không tính chi phí mở bậc đó.
2. Mọi danh mục tương ứng duy nhất với chỉ số $156a+13b+c$, trong đó $0\le a,b<12$ và $0\le c\le12$. Vì mỗi khối đúng 13 hàng và có 144 cặp, lưới được duyệt đủ, không trùng.
3. Ghi sáu cận $U_w$, chỉ số và sáu giá trị của từng quyết định. Áp dụng mục tiêu đã chốt, làm tròn tới sáu chữ số thập phân nghìn đồng và lấy chỉ số nhỏ nhất khi hòa. Mục tiêu gốc mất nhiều nhất $10^{-6}$ nghìn do làm tròn nếu bỏ qua sai số dấu phẩy động.
4. [Bộ kiểm](audit.py) tạo lại lưới từ giá, ngưỡng, quyền lợi bằng tích Descartes. Nó tính lại dòng tiền theo từng tháng và mọi bất đẳng thức so với nghiệm đã giao trong khối 32 hàng, kiểm cả phương án đồng điểm xuất hiện trước. Không nhập `policy.py`, `score.py`, `api.run` hay gọi bộ giải. Bộ kiểm chia sẻ tham số, bộ sinh thế giới và cách băm đầu vào. Sai giả định chung vẫn có thể lọt qua.
5. Bộ kiểm sinh lại nhiễu, đối chiếu điểm và tất cả thống kê nhóm. Từ chối khóa thừa, thiếu, sai kiểu, số vô hạn, NaN và chênh tuyệt đối trên $10^{-7}$ với trường số thực. Không coi kiểm định dạng hay băm tệp là bằng chứng tối ưu.

Với $S$ trạng thái, $M$ danh mục, $L$ gói và $n$ hồ sơ, cả hai đường tính dùng thời gian $O(Sn(L+M))$. Bộ nhớ gồm bảng điểm $O(SM)$ và vùng làm việc $O(n(L+B))$ với khối $B$ bằng 13 hoặc 32. Chứng nhận chỉ đúng trong lưới này và sáu trạng thái, không chứng minh tối ưu khi giá liên tục, khách đổi gói nhiều lần hoặc thị trường nằm ngoài tập.

## Biên thông tin và kiểm chứng

- `run` chỉ gửi bản sao bảy cột P02 tới `plan`. Không có hạt, mã tình huống hay nhãn nhóm trong đối số. Bộ chấm nhận trạng thái ẩn sau khi đã chốt. `input_hash` băm dữ liệu đã sắp theo mã hồ sơ và tham số kế hoạch, chuẩn hóa độ rộng, thứ tự byte. `summary.json` ghi thêm mã băm nguồn.
- `score` đo kỳ vọng theo xác suất, không ném đồng xu cho từng khách. Biến động qua hạt phản ánh thế giới giả lập và cơ cấu hồ sơ. Bảng `by_seed.csv` lưu một dòng cho từng hạt và tình huống. Mã danh mục có thể giải thành các hàng bằng `pilots.pricing.policy.rows(index)`.
- `experiment` chỉ tính cận biết trước sau khi kiểm bản ghi, không chuyển cận cho người quyết định. Các phép thay riêng một yếu tố giữ nguyên các biến còn lại, không nhận diện nhân quả ngoài bộ sinh. Hạt là đơn vị lặp, không coi 90 lượt là 90 mẫu độc lập.
- [Các phép thử](test_pricing.py) so trọn lưới trên ví dụ nhỏ với cách chấm không lưu đệm, đối chiếu P02 gốc, kiểm điểm đúng tại ngưỡng miễn, thay kỳ tương lai, hoán vị thứ tự, nhóm trống và làm giả một nghiệm khả thi nhưng thua theo tiêu chí. Chi tiết kết quả có trong [biên bản](HANDOFF.md).
