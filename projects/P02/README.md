# Nên thay đổi phí, mức miễn và quyền lợi nào khi khách có thể chuyển gói?

```powershell
.\.venv\Scripts\python.exe lab.py run P02 --profile small --seed 42
.\.venv\Scripts\python.exe lab.py run P02 --profile small --seed 42 --set elasticity=1.8 --set waiver_scale=0.7
```

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Bài tự chấm · Gói mới và phí gói cũ](../../training/labs/p02/README.md)**

## Kiến thức cần biết

Nhóm sản phẩm chốt danh mục ngay trước tháng đầu. Khách chọn đúng một phương án cho cả kỳ 12 tháng, có thể giữ gói hiện tại, dùng dịch vụ lẻ hoặc ngừng dùng. Nhà thiết kế chào hai bậc gói đầu và có thể thêm bậc thứ ba. Mỗi bậc chỉ có một mức phí, một ngưỡng số dư để miễn phí và một mức quyền lợi, áp dụng chung. Mục tiêu là lãi đóng góp tăng thêm, đơn vị nghìn đồng trong 12 tháng. Các phương án đối chứng dùng biểu cố định và tối ưu riêng từng gói rồi ghép. Mọi tham số là giả định. Tham khảo [bản đồ nguồn, P02](../../RESEARCH.md) và các mã PACK, JOB26, MNL, COST.

Phải kiểm tra **mẫu số chung**. Ví dụ ba lựa chọn bên ngoài có tổng trọng số 3, tổng lãi đã nhân trọng số là 12. Hai gói mới mỗi gói có trọng số 1, lãi 10 và 14. Lãi kỳ vọng sau khi bán cả hai là (12 + 10 + 14)/5 = 7,2. Mốc trước khi bán là 12/3 = 4. Tăng thêm chỉ 3,2. Cộng riêng 1,5 và 2,5 thành 4 là sai vì dùng cùng một người hai lần. Khoản vận hành danh mục còn phải trừ riêng.

## Đề bài giao cho kỹ sư

Cho bảng một dòng mỗi khách giả lập tại ngày chốt, gồm mã, phân khúc, thu nhập, số dư, chi tiêu tháng, mức hoạt động và tỷ lệ dùng kênh số. Lưới 3 mức phí × 2 ngưỡng × 2 mức quyền lợi cho từng bậc. Chọn một cấu hình ở mỗi bậc bắt buộc. Bậc ba có thể bỏ. Mỗi khách có xác suất chọn theo sức hấp dẫn tương đối kể cả ba phương án bên ngoài. Tính thu phí thực thu sau miễn giảm, phần tăng sử dụng và chi phí quyền lợi thực dùng theo tháng. Trừ lãi kỳ vọng từ những lựa chọn cũ và chi phí vận hành. Báo tỷ lệ miễn, tỷ lệ chọn gói mới, thay đổi ở lựa chọn cũ và trường hợp thêm gói làm giảm lãi.

Nộp tệp JSON với `rows` mô tả gói theo thứ tự tăng, `objective` là tổng lãi dự báo tăng thêm, `status`, `bound`, `gap`. Cấm dùng dữ liệu trong lớp chấm ẩn. Tự chứng minh kết quả trên bài ba khách và phát hiện cả lỗi sửa phí lẫn sửa điểm. Kiểm tra khách có số dư đúng ngưỡng, toàn bộ được miễn phí, mức sử dụng quá cao và hiệu ứng đổi chiều. Nếu hòa chọn theo thứ tự duyệt cố định. Dữ liệu sai, thiếu, trùng mã hoặc yêu cầu số bậc ngoài 2–3 phải bị từ chối. Danh mục cơ sở luôn tồn tại đối với cấu hình hợp lệ.

## Mô hình toán và quy ước kiểm định

Đặt $w_{ij}=\exp(V_{ij})$, $m_{ij}$ là lãi 12 tháng nếu khách $i$ chọn gói $j$. Với tập $S$ và lựa chọn bên ngoài $O$, lãi kỳ vọng là $M_i(S)=\sum_{j\in S\cup O} w_{ij}m_{ij}/\sum_{j\in S\cup O} w_{ij}$. Chọn một mã phương án ở mỗi bậc theo ràng buộc trên để cực đại hóa $\sum_i[M_i(S)-M_i(\varnothing)]-12n h |S|$ với $h$ là phí vận hành tháng trên mỗi hồ sơ và mỗi gói được mở. Xác suất lựa chọn là trọng số chia tổng trọng số kể cả ngừng dùng. Không có lựa chọn đồng thời hai gói. Phần thay thế chính là tỷ trọng đã bị lấy khỏi phương án khác khi mẫu số tăng.

Trước khi chấm, khóa cách làm. Duyệt hết lưới (12² × 13 = 1.872 danh mục khi cho phép ba bậc) làm nghiệm chuẩn, so biểu phí cố định, tối ưu riêng và tìm kiếm thay từng bậc. Cùng một hạt ngẫu nhiên cho từng phép so sánh. Không chọn lại cấu hình theo điểm ẩn. Không gắn nhãn tối ưu cho tìm kiếm cục bộ. Trường hợp biên có thể không có lợi ích dù thuật toán giải đúng.

## Bài giải tham khảo

- [market.py](market.py) định nghĩa dữ liệu và kinh tế. Chỉ số bậc $k=0,1,2$ tương ứng **Giao dịch**, **Tiện ích**, **Toàn diện**. Bậc đầu thử 15, 25, 39 nghìn đồng/tháng và miễn khi đạt số dư 15 hoặc 30 triệu đồng. Bậc hai thử 49, 65, 79 với ngưỡng 45 hoặc 70 triệu. Bậc ba thử 95, 119, 149 với ngưỡng 85 hoặc 120 triệu. Nhân mức phí với `fee_scale`, các ngưỡng với `waiver_scale`. Dùng số dư tại ngày chốt cho toàn kỳ. Mọi giá trị tiền trong tệp lưu theo **nghìn đồng**.
- Gọi $e$ là 0 hoặc 1 nếu gói có quyền lợi thường hoặc tăng cường. Trong tháng $t$ có trọng số mùa vụ $s_t$, xác suất sử dụng là $q_t=\min(1,s_t u D (0{,}08+0{,}42a+0{,}28d))$ với $a$ là mức hoạt động, $d$ là mức dùng kênh số và $u$ là hệ số sử dụng. Chi phí quyền lợi là $q_t c_k(1+0{,}5e)$ với $c_k=10,25,48$. Nếu chi tiêu tháng gốc là $x$, lượng chi tiêu phát sinh thêm là $x s_t q_t(0{,}05+0{,}025k+0{,}025e)$. Chỉ ghi 0,9% phần ấy vào lãi. Lãi cơ sở là 0,15% chi tiêu theo mùa, cộng phí thực thu, trừ chi phí quyền lợi và chi phí phục vụ $2+k$. Các hệ số mùa có tổng 12. Quyền lợi tăng cường có giá trị lớn hơn và tốn nhiều hơn mỗi lần sử dụng.
- Sức hấp dẫn tăng cùng hoạt động, độ quen kênh số, thu nhập và quyền lợi dự kiến. Hình phạt phí bằng mức thực thu nhân $\lambda R(0{,}063-0{,}017g-0{,}004d)$ với $g$ là phân khúc 0–2 và $\lambda$ là hệ số nhạy phí. Ngoài phạt chênh lệch bậc $0{,}68|g-k|$, điểm có thêm $\log D$. Ba trọng số bên ngoài là $\exp(0{,}20+a-0{,}20d)$, $\exp(0{,}05+0{,}50d)$ và 1, lãi tháng tương ứng $0{,}0015x+5$, $0{,}0012x+1$ và 0. Tất cả kỳ vọng có cùng mẫu số. Do đó tổng số khách kỳ vọng chọn gói mới, ở lại, dùng lẻ và ngừng dùng bằng đúng dân số.
- Dự báo đặt $D=R=1$. Khi chấm, bộ mô phỏng thay bằng hệ số nhu cầu và nhạy phí ẩn của từng khách. Đây là kiểm tra trong thế giới có sai lệch mô hình, chưa huấn luyện hoặc hiệu chỉnh từ giao dịch thật. Không có giả định rằng mô hình lựa chọn là nhân quả. Lãi âm nghĩa là kém hơn giữ ba lựa chọn cũ. Nếu không buộc mở danh mục, lúc đó có lý do dừng.
- [model.py](model.py) so biểu phí cố định, tối ưu độc lập, thay từng bậc tối đa năm vòng và duyệt chung. Nhánh độc lập chấp nhận bậc ba khi bản thân nó tạo lãi, sau đó **tính lại** danh mục ghép. Cách nhanh lưu hai mảng $w$ và $wm$ trên từng lựa chọn, cộng chung hai bậc bắt buộc trước khi thử bậc cuối. Với $n$ khách và $r=12$ cấu hình mỗi bậc, thời gian $O(nr^2(1+r))$ và bộ nhớ $O(nr)$. Khi hòa, duyệt phí, ngưỡng và quyền lợi theo thứ tự tăng, thử phương án bỏ bậc ba trước khi thêm. Trạng thái tối ưu chỉ áp dụng cho đúng lưới và dự báo này.
- [audit.py](audit.py) dựng lại từng tháng bằng số học vô hướng. [Bộ kiểm tra](test_p02.py) tự tạo toàn bộ lưới nhỏ, đọc bản sửa sai, kiểm số dư sát ngưỡng và thử đổi thứ tự. Lỗi đã bắt được khi đối chiếu tích hợp là hàm kiểm một gói lẻ từng suy bậc từ vị trí trong danh sách. Giờ luôn đọc trường `tier`. Ca hồi quy là `test_candidates_single_plan_increment_and_no_double_cost`.

### Đo thực tế và phản ví dụ

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

[Thử nghiệm phát triển](study.csv) dùng 250 hồ sơ mỗi hạt 8, 17, 42. Đo trung vị ba lượt trong cùng tiến trình cho từng hạt, sau đó lấy trung bình. Mọi điểm là thay đổi lãi 12 tháng theo nghìn đồng. Đây là phép kiểm cơ chế trước lượt nghiệm thu.

| Cách chọn | Lãi dự báo | Lãi chấm ẩn | Thời gian giải (ms) |
|---|---:|---:|---:|
| Biểu cố định | −1.530 | 72 | 0,21 |
| Tách từng gói | 5.428 | 7.778 | 1,25 |
| Thay từng bậc | 5.468 | 7.777 | 5,44 |
| Duyệt, tính lại từng gói | 5.468 | 7.777 | 121,89 |
| Duyệt, lưu các hạng tử | 5.468 | 7.777 | 7,60 |

Giữ nguyên lưới và lấy lại các hạng tử cho cùng kết quả, giảm thời gian ở phép đo này. Phương án tách từng gói gần như hòa ở điểm chấm, dù thua về dự báo. Bỏ độ nhạy phí khỏi bước chọn, giữ nguyên bộ chấm, lãi còn 4.865. Bỏ mức dùng quyền lợi còn 5.787. Bỏ chi phí vận hành không đổi đáp án trên mẫu này. Giới hạn hai bậc làm giảm lãi chấm còn 5.897.

Nếu giảm một nửa ngưỡng miễn, lãi chấm trung bình của danh mục tối ưu còn −769. Với độ nhạy phí tăng lên 1,8 lần, lãi chấm là −1.649. Khi tăng mọi giá 25%, lãi biểu cố định từ 72 xuống −860. Ngược lại, ở hạt 8 với tám hồ sơ, quy tắc riêng mở ba bậc, đạt 147,14 dự báo. Duyệt chung chỉ mở hai bậc, đạt 165,43. Không thể suy ra mở thêm gói luôn tốt hơn.

## Thực hành và chấm

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m pytest projects/P02 -q
.\.venv\Scripts\python.exe -m projects.P02.experiment
```

1. Tạo lỗi đem cộng lãi từng gói độc lập. Viết phản ví dụ có hai quyền lợi gần giống nhau và chứng minh quy tắc bảo toàn số khách bị phá khi cộng xác suất riêng. Đạt 30 điểm nếu tự bắt lỗi bằng dữ liệu mới.
2. Cho phép số dư thay đổi từng tháng. Cập nhật kiểm định riêng và thử số dư đúng ngưỡng, lệch một nghìn đồng và tất cả được miễn. Đạt 40 điểm nếu khớp tính tay 12 tháng.
3. Đo 1.000, 10.000 rồi mới tăng tải. So lưu hạng tử với chia khối khách, kiểm tra cùng danh mục và sai số tổng tiền dưới 0,001 nghìn. Bảo vệ lý do có thể từ chối mở gói ngay cả khi nghiệm tốt nhất thắng biểu cố định. Đạt 30 điểm khi có số đo, phép kiểm, lập luận. Lộ dữ liệu ẩn hoặc ghi kép thì chưa đạt.

## Triển khai và chất vấn

**Sản phẩm.** Chính sách thay đổi phí, ngưỡng, mức quyền lợi và lựa chọn bậc ba. Trong mô phỏng liên thông, chỉ chào một gói có kỳ vọng dương so với giữ các lựa chọn cũ. Cách này đánh giá tình huống chào độc lập, không cộng lại toàn bộ lãi của thực đơn.

**Rủi ro.** Chuẩn logit cố định tỷ số xác suất giữa hai phương án khi có thêm lựa chọn. Cần kiểm tra ở các gói thay thế sát nhau. Số dư cố định và chọn một lần không mô tả việc đổi gói giữa kỳ. Theo dõi dịch chuyển, yêu cầu hủy, khiếu nại và phần lãi giảm ở người dùng cũ.

**Kỹ thuật.** Chỉ đọc bảy trường nêu ở đầu. Nếu thiếu điều kiện ngày hiệu lực hoặc dữ liệu sai, giữ biểu hiện tại. Muốn kiểm định thực phải có lịch sử đăng ký, từ chối, miễn phí, giá vốn quyền lợi và nhóm đối chứng phù hợp. Chỉ thử nghiệm có giám sát, dừng khi lãi ròng hoặc chỉ số bảo vệ không đạt ngưỡng hai bên đã chốt.

**Tài chính.** Bộ điều phối quy ước 30 ngày bằng 1/12 kỳ. Phí quyền lợi kỳ vọng đã trừ trong giá trị, trường chi phí xuất ra chỉ phục vụ quỹ. Phí vận hành là chi phí đã cam kết khi mở gói, không trừ lại cho từng lần chào. Chi phí liên hệ do bộ điều phối phụ trách. Không cộng số đo của hai kịch bản.
