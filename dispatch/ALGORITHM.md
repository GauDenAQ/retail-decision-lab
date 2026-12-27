# Điều phối lại với cận trên kiểm được bằng số nguyên

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Đầu vào và đơn vị](CONTRACT.md) · [Bộ lập lịch](optimizer.py) · [Bộ kiểm độc lập](AUDIT.md) · [Giao thức đánh giá](PROTOCOL.md)

Khi một nhân viên nghỉ, chuyển cuộc gọi sang đồng nghiệp có thể giữ được giá trị của cuộc hẹn nhưng chiếm mất chỗ của một việc khác. Bộ lập lịch chọn đồng thời đề xuất, kênh và người thực hiện. Nó chỉ đọc thông tin đã biết lúc quyết định. Một đơn vị điểm là một đồng giá trị dự báo trong kỳ 30 ngày, đã tính phí xáo trộn. **Cận trên chỉ giới hạn điểm kế hoạch**. Không dùng cận này để dự báo số tiền thu về sau khi thực hiện.

Ví dụ trong [hợp đồng](CONTRACT.md), khách thứ nhất đã hẹn gọi. Đổi sang tin nhắn giữ được 3.100 đồng, mất 200 đồng phí đổi, giải phóng chỗ gọi cho việc rà soát trị giá 5.000 đồng. Tổng là **7.900 đồng**. Hai lượt cần giữ chỗ 3.700 trong quỹ 5.000 đồng. Không trừ tiếp 3.700 vào điểm vì chi phí đã nằm trong `gain`. Bằng giá 0 cho ngân sách và phút, giá 1.900 đồng cho một lượt gọi và 0 cho hai kênh khác, cận cũng bằng 7.900. Đây là một chứng nhận có thể tính tay.

## Từ lịch cũ đến bài toán nguyên thưa

Gọi $A,B,C$ là phí hủy, đổi đề xuất và đổi người. Loại khách bị chặn khỏi cả lịch cũ lẫn danh sách lựa chọn. Với $h$ khách còn lại của lịch cũ, đặt $S_0=-Ah$, chính là điểm lịch trống. Mỗi lựa chọn tăng thêm một lượng $r$ so với lịch trống.

| Quan hệ với lịch cũ | Điểm tăng thêm |
|---|---:|
| Khách mới | `gain` |
| Giữ nguyên đề xuất và người | `gain` + A |
| Giữ đề xuất, đổi người | `gain` + A − C |
| Đổi đề xuất, kể cả khi đổi người | `gain` + A − B |

Bỏ lựa chọn không thể thực hiện độc lập và cột có $r\le 0$. Bỏ cột có điểm tăng bằng 0 có thể thay đổi lịch hòa điểm, luôn còn ít nhất một lịch tối ưu theo điểm. Một đề xuất có `gain` âm vẫn đáng giữ nếu phí hủy lớn hơn phần lỗ.

[opt_model.py](opt_model.py) gom các cuộc gọi theo vùng và sản phẩm thành tối đa 12 nhóm $g$. Mọi cuộc gọi cùng nhóm tốn $m_g$ phút như nhau và có cùng tập nhân viên đủ điều kiện. Mỗi đề xuất có một cột thông thường. Với cuộc gọi cũ có phí bàn giao dương, có thể thêm một cột riêng gắn đúng người cũ. Cột thông thường khi ấy tính đủ phí bàn giao, kể cả nếu sau này nó được ghép lại với người cũ. Nếu chỉ người cũ đủ điều kiện, giữ duy nhất cột riêng.

[opt_flow.py](opt_flow.py) dựng ma trận thưa. Biến $x_j$ chọn cột $j$. Biến $y_{ga}$ đếm số cuộc gọi thông thường nhóm $g$ mà nhân viên $a$ đảm nhận. Ký hiệu $J_i$ là cột của khách $i$, $G_g$ là cuộc gọi thông thường nhóm $g$, $F_a$ là cột riêng của người $a$. Các hạn mức là quỹ $Q$, lượt kênh $K_c$ và phút $T_a$. Mỗi cột có khoản giữ chỗ $b_j$ và kênh $c_j$.

$$
\begin{aligned}
\max\quad & S_0+\sum_j r_jx_j \\
\text{với}\quad
 & \sum_{j\in J_i}x_j \le 1 && \forall i\\
 & \sum_j b_jx_j\le Q,\qquad \sum_{j:c_j=c}x_j\le K_c && \forall c\\
 & \sum_{j\in G_g}x_j=\sum_a y_{ga} && \forall g\\
 & \sum_{j\in F_a}m_{g(j)}x_j+\sum_g m_gy_{ga}\le T_a && \forall a\\
 & x_j\in\{0,1\},\qquad y_{ga}\in\mathbb Z_{\ge 0}.
\end{aligned}
$$

**Vì sao phép gom bảo toàn điểm tối ưu?** Từ một lịch thật chỉ gồm lựa chọn có $r>0$, dùng cột riêng cho cuộc gọi giữ đúng người khi có phí bàn giao. Các cuộc còn lại vào nhóm tương ứng và đếm số việc từng người. Giá trị giữ nguyên. Chiều ngược lại, trong từng nhóm, ghép các cuộc vào đúng số chỗ đã phân cho từng người. Tất cả đều đủ kỹ năng và cùng vùng. Nếu người cũ được ghép lại qua cột thông thường, điểm thật còn có thể tăng do tiết kiệm phí bàn giao. Hai chiều cho cùng giá trị tối ưu. Tính chất này sẽ mất nếu thời lượng hay điều kiện ghép phụ thuộc riêng từng khách.

Với $J$ đề xuất đầu vào và $s$ người, số cột tối đa là $J+h+3s$. Mỗi cột có tối đa bốn phần tử khác 0. Ma trận không cần nhân số cuộc gọi với toàn bộ nhân viên. Thời gian tìm nghiệm nguyên vẫn có thể tăng nhanh do ràng buộc ngân sách và tổ hợp số phút.

## Cận kiểm độc lập và chi phí giảm

Bỏ yêu cầu nguyên, giải quy hoạch tuyến tính (LP) bằng HiGHS với thuật toán đơn hình đối ngẫu. Đảo dấu giá biên của các hạn mức vì thư viện tối thiểu hóa điểm âm. Chỉ lấy giá cho ngân sách, lượt và nhân viên. Gọi $H_t$ là hạn mức tài nguyên $t$, $u_{kt}$ là mức sử dụng của một cặp hợp lệ $k$ gồm đề xuất và người thực hiện. Kênh tự động dùng người rỗng. Với $D=10^6$, chọn giá $p_t$ không âm đã nhân $D$.

$$
d_k=D r_k-\sum_t p_tu_{kt},\qquad
M_i=\max\left(\{0\}\cup\{d_k:k\text{ thuộc khách }i\}\right).
$$

$$
U=D S_0+\sum_i M_i+\sum_t p_tH_t,\qquad
\text{ceiling}=\left\lfloor U/D\right\rfloor .
$$

Một nhóm gọi chỉ cần giá phút thấp nhất để tính phần đóng góp lớn nhất của cột thông thường. Nếu ứng viên rẻ nhất chính là người cũ và phải xét phí đổi người, cột riêng có lãi cao hơn hoặc bằng. Vì thế phép lấy cực đại vẫn khớp khi liệt kê từng cặp.

Thử làm tròn gần nhất, xuống, lên cho cả dãy giá trong $[0,10^{18}]$. Thử ba cách đó riêng cho giá ngân sách vì khoản giữ chỗ có thể rất lớn. So thêm phương án mọi giá bằng 0 và giữ tử số $U$ nhỏ nhất. Các tích giá với hạn mức có thể tới $10^{29}$. Tính lại bằng `int` Python và chia sàn bằng `//`, kể cả khi tử âm. Chất lượng số thực của LP có thể ảnh hưởng độ chặt, còn mọi bộ giá không âm đều cho cận hợp lệ.

Với bất kỳ lịch khả thi điểm $S$, đặt $d_{k(i)}=0$ nếu bỏ khách. Ta có đẳng thức

$$
U-DS=\sum_i (M_i-d_{k(i)})+
\sum_t p_t\left(H_t-\sum_{k\text{ đã chọn}}u_{kt}\right)\ge 0.
$$

Do mỗi khách chỉ có một lựa chọn, mọi số hạng vế phải đều không âm. Với cuộc gọi thông thường, tách mất mát thành phần so với cột tính theo người rẻ nhất và phần trả thêm cho người được chọn, $m_g(p_a-\min_{a'\in g}p_{a'})$. Dùng biểu diễn lịch giữ đúng người qua cột riêng nếu cần. Các số hạng này là cơ sở của phép lọc theo chi phí giảm.

Nếu đã có lịch điểm nguyên $L$, muốn tăng ít nhất một đồng, mỗi mất mát phải không vượt

$$
\Delta=U-D(L+1).
$$

- Nếu $\Delta<0$, điểm đã chạm cận.
- Loại cột hoặc cặp nhóm–người khi riêng mất mát đó **lớn hơn** $\Delta$. Giữ trường hợp bằng ngưỡng.
- Khách có $M_i>\Delta$ bắt buộc được phục vụ trong mọi lịch cải thiện. Nếu chỉ còn một cột và cột đó xác định sẵn người hoặc kênh tự động, chốt luôn và trừ tài nguyên. Khi còn cần chọn người, giữ ràng buộc phục vụ trong bài con.

Phép lọc này bảo toàn khả năng cải thiện. Bộ lập lịch có thể thu hẹp thêm để tìm nhanh, nhưng không dùng kết quả của phép thu hẹp thêm để hạ cận.

## Tìm lịch khả thi trong thời gian ngắn

1. Khởi tạo bằng lịch trống. Điền tham lam theo $r$ giảm dần và thử thêm cách ưu tiên đề xuất cũ. Từng lượt phải còn đủ quỹ, kênh, nhân viên và chưa chọn khách này.
2. Nếu còn khoảng cách, giải LP. Dùng trọng số LP để xếp lại thứ tự điền. Một lượt thử khác ưu tiên cột có trọng số ít nhất 0,5 rồi xét phần điểm tăng, để tránh một khoản nhỏ chiếm mất quỹ của đề xuất có giá trị cao. Với điểm hòa về trọng số, ưu tiên cột không cần ghép nhóm. Chỉ dùng lượng việc từng người của LP làm gợi ý.
3. Tìm nghiệm nguyên (MIP) khi còn khoảng cách. Lượt đầu thử ngưỡng $\tau\le\Delta$ chặt hơn. Cho mỗi khách còn cột, sắp các mất mát gồm cả lựa chọn bỏ, lấy số nhỏ thứ hai. Nếu có hơn 48 khách, chọn $\tau$ bằng số nhỏ thứ 48 trong danh sách này, tối đa bằng $\Delta$. Có thể có nhiều hơn 48 khách chưa chốt vì hòa điểm và các cột gọi vẫn cần ghép người. Đây là phép thử nhắm tới điểm cao, có thể bỏ qua một số lịch chỉ cải thiện ít. Sau lượt này, tính lại $\Delta$ bằng lịch tốt nhất. Nếu $\Delta>\tau$, thử lượt thứ hai với toàn bộ ngưỡng mới.
4. Trên **mỗi** lượt, nếu quá 480 khách cần tối ưu, chỉ mở 480 khách để đổi. Ưu tiên khách đang có cuộc gọi, tiếp theo là mức mất mát nhỏ nhất khi đổi và cuối cùng là mã khách. Với khách khác trong phần tự do, giữ lựa chọn đang có. Giới hạn này có thể loại nghiệm tốt nhất. Mỗi lượt có ngân sách 32 nút tìm kiếm, một luồng, hạt thư viện 0, khoảng cách dừng tuyệt đối và tương đối bằng 0, dung sai khả thi nguyên $10^{-9}$. Giới hạn nút không đảm bảo thời gian tính tối đa.
5. Dựng lại lịch bằng số nguyên từ thứ tự ưu tiên và số chỗ dự kiến, kể cả khi MIP dừng giữa chừng. Các trọng số bằng 0 được xét sau cùng để tận dụng phần còn trống nếu khả thi. Khi nghiệm gửi về nguyên khả thi, các cột trọng số 1 gắn người cụ thể được phục vụ trước các cột cùng trọng số cần ghép. Mỗi lượt ghép dùng đúng một chỗ còn lại nếu có. Không xuất trực tiếp một nghiệm số thực đã làm tròn.
6. Trong mỗi nhóm, giữ nguyên số chỗ của từng người và hoán đổi việc để giữ lại nhiều nhất cuộc hẹn cũ. Nếu người $a$ có $k_a$ chỗ và $h_a$ cuộc cũ cùng nhóm còn được chọn đúng đề xuất, số cuộc giữ được đúng người tối đa là $\sum_a\min(k_a,h_a)$. Đạt được đồng thời bằng cách giữ những cặp đã khớp, tiếp đó ghép thêm đến hết số chỗ hoặc hết các cuộc cũ của người ấy. Các việc còn thừa có thể ghép tùy ý cùng nhóm.

Sau từng lần thử, tính lại điểm từ lịch thật. Khi hòa, ưu tiên giữ nhiều cặp cũ hơn, rồi dùng ít quỹ hơn, sau đó giữ lịch gặp trước. Quy tắc này chỉ so các lịch đã tạo, không tối ưu toàn cục các mục tiêu phụ. Thử lặp lại trên cùng môi trường để kiểm tra tính ổn định. Không cam kết các phiên bản thư viện khác chọn cùng một trong nhiều nghiệm tối ưu.

## Phân biệt nguồn lịch, lý do dừng và bằng chứng

Luôn đối chiếu `score` với `ceiling` tính từ `proof`. Chỉ ghi `BOUND_MET` khi hai số bằng nhau. Mọi lịch khác ghi `FEASIBLE`, kể cả khi thư viện báo hoàn tất. Ví dụ có ba khách, mỗi đề xuất dùng 2 đồng, cho điểm 4, quỹ chỉ 3 đồng. Tối ưu nguyên là 4 nhưng LP cho phép chọn 1,5 lượt và cận đạt 6. Không dùng cận MIP thay cho chứng nhận giá.

Nhãn `strategy` tách bằng dấu `__`. Phần trái cho biết cách sinh lịch được giữ lại. Phần phải cho biết trạng thái LP và MIP. Ví dụ `greedy__lp_ok_mip_limit` cho biết lịch tham lam được giữ, LP cho được giá và MIP dừng ở giới hạn. Khi có hai lượt MIP, hai trạng thái xuất hiện theo thứ tự.

| Thành phần | Ý nghĩa |
|---|---|
| `empty`, `greedy`, `greedy_prior` | Lịch trống, tham lam theo điểm tăng hoặc ưu tiên việc cũ |
| `lp_repair`, `lp_value_repair` | Lịch dựng từ trọng số LP, cách thứ hai ưu tiên điểm tăng trong từng lớp trọng số |
| `price_fixed` | Chỉ dùng các lựa chọn đã chốt cho bài con |
| `lp_band_mip`, `lp_core_mip`, `lp_filtered_mip` | Lịch dựng từ bài nguyên dùng ngưỡng hẹp, giới hạn 480 khách hoặc lọc đầy đủ. Nhãn ngưỡng hẹp được ưu tiên khi có cả hai giới hạn. |
| `greedy_mip` | Tìm kiếm nguyên sau khi LP không cung cấp được giá |
| `lp_ok`, `lp_skip`, `lp_fail` | Lấy được giá, bỏ qua vì đã chạm cận, hoặc không lấy được giá |
| `mip_skip`, `mip_off` | Chưa cần tìm nguyên, hoặc tắt tìm nguyên trong phép đo |
| `done`, `limit`, `fail` | Thư viện báo hoàn tất bài con có vectơ sử dụng được, dừng ở giới hạn, hoặc gặp lỗi |
| `infeas`, `fixed` | Bài con bất khả thi, hoặc không còn cột cần tìm |

Nếu LP lỗi, giữ giá 0, lịch khả thi đã có và có thể tiếp tục tìm nguyên. Nếu MIP lỗi, giữ lịch tốt nhất đang có. Các ngoại lệ `RuntimeError`, `ValueError`, `ArithmeticError`, `MemoryError` phát sinh khi gọi bộ giải đều có đường dự phòng. Không thể phục hồi khi tiến trình bị hệ điều hành kết thúc. Loại vectơ nghiệm sai chiều hoặc chứa số không hữu hạn. Trạng thái thư viện không thể tự tạo ra chứng nhận. Bộ kiểm độc lập phải chấp nhận cả lịch lẫn cận.

## Đo trên hạt phát triển 3701

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Hạt này dùng để phát triển, tách khỏi mẫu xác nhận. Hai quy mô lần lượt có 1.000 khách với 8 người và 10.000 khách với 80 người. Mỗi quy mô dùng chung một lịch ban đầu do cấu hình mặc định tạo, sau đó mới so năm cấu hình trên cùng biến động kết hợp. Biến động giữ 80% quỹ, vắng một người, chọn 6% số khách để chặn. Điểm, cận và khoảng cách tính bằng đồng trên 30 ngày. Thời gian là một lần đo sau khi đã chạy thử, chỉ tính lập lịch, không gồm sinh dữ liệu hay kiểm toán. Số cột đếm các biến lựa chọn chuyển tới MIP, chưa bao gồm các biến đếm số việc. Dấu cộng phân tách hai lượt.

| Khách | Nút mỗi lượt | Độ rộng | Điểm sau lập lại | Cận | Cách cận | Cột | Giây |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.000 | 0 | 48 | 1.417.662 | 1.417.870 | 208 | 0 | 0,033 |
| 1.000 | 1 | 48 | 1.417.822 | 1.417.870 | 48 | 68 | 0,059 |
| 1.000 | **32** | **48** | **1.417.822** | 1.417.870 | **48** | 68 | 0,059 |
| 1.000 | 128 | 48 | 1.417.822 | 1.417.870 | 48 | 68 | 0,065 |
| 1.000 | 32 | 0 | 1.417.822 | 1.417.870 | 48 | 203 | 0,093 |
| 10.000 | 0 | 48 | 14.312.489 | 14.314.851 | 2.362 | 0 | 1,179 |
| 10.000 | 1 | 48 | 14.314.838 | 14.314.851 | 13 | 58+116 | 1,713 |
| 10.000 | **32** | **48** | **14.314.838** | 14.314.851 | **13** | 58+116 | 1,691 |
| 10.000 | 128 | 48 | 14.314.838 | 14.314.851 | 13 | 58+116 | 1,772 |
| 10.000 | 32 | 0 | 14.314.838 | 14.314.851 | 13 | 1.147 | 2,072 |

Nút bằng 0 tắt MIP, vẫn dùng LP. Độ rộng bằng 0 bỏ phép thử ngưỡng hẹp, vẫn giới hạn số khách tự do. Với 10.000 khách sau thay đổi, cấu hình mặc định tăng 2.349 đồng so với tắt MIP. Mức 1 nút cũng đạt cùng điểm trên hạt này. Tăng lên 128 nút giúp cả hai lượt kết thúc với `done` nhưng khoảng cách cận vẫn là 13 đồng. Không suy ra 32 là mức tốt nhất hay thời gian luôn dưới hai giây.

Trước thay đổi, cấu hình mặc định đạt 1.638.382 với cận 1.638.408 ở 1.000 khách, đạt 16.624.145 với cận 16.624.148 ở 10.000 khách. Ở quy mô lớn, bỏ phép thử hẹp làm điểm trước thay đổi thấp hơn 2 đồng trong cùng giới hạn nút. Các lịch được kiểm cả với `audit` và chính sách gốc `source_check`.

## Tái lập

Chạy từ gốc dự án bằng môi trường đã cài. Trong PowerShell, đặt một luồng cho các thư viện số.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'
.venv/Scripts/python.exe -B -m pytest dispatch/test_optimizer.py -q -p no:cacheprovider
.venv/Scripts/python.exe -B -m dispatch.opt_experiment --profile small --seed 3701
.venv/Scripts/python.exe -B -m dispatch.opt_experiment --profile standard --seed 3701
```

Đợt kiểm bổ sung dùng 2.000 bài nhỏ sinh độc lập với mẫu đánh giá. Tất cả khớp điểm vét cạn, 1.603 bài đạt cận, 397 bài vẫn chỉ có chứng nhận khả thi. Lặp lại mỗi bài thứ mười cho 200 đầu ra giống hệt. Kết quả hữu hạn này không chứng minh mọi bài sẽ đạt tối ưu. Có thể tái lập bằng đoạn Python sau.

```python
from dispatch.audit import audit, oracle
from dispatch.optimizer import solve
from dispatch.test_optimizer import random_campaign

met = 0
for seed in range(2000):
    problem = random_campaign(seed, 1 if seed < 1000 else 80_000_000)
    result = solve(problem)
    audit(problem, result)
    assert result["score"] == oracle(problem)
    met += result["status"] == "BOUND_MET"
    if seed % 10 == 0:
        assert result == solve(problem)
print("Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận")
print(met)
```

[Kiểm thử](test_optimizer.py) còn bao gồm ca buộc chuyển người để mở đúng kỹ năng, lịch có điểm âm, nhiều người đồng hạng, quỹ thiếu một đồng trên một tỷ, giả lập bộ giải hỏng và kiểm cận khi chỉ mở một khách. Bộ lập lịch không phân bổ giờ cụ thể, không biết kết quả sau thực hiện và có thể thua một đối chứng đơn giản. Cần so sánh theo [giao thức](PROTOCOL.md) trước khi diễn giải tác động.
