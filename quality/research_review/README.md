# RDL-63 · Kiểm tra chéo hai nghiên cứu phát triển

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Kết luận nội bộ.** Các điểm và hành động đã lưu khớp trong phạm vi kiểm. Bản kiểm liên thông ban đầu không nhận ra hai thay đổi chủ động trên bản sao trong bộ nhớ. Bản RDL-64 đã chặn được cả hai. Không thay bất kỳ tệp thí nghiệm nào. Chưa có xác nhận bên ngoài, chưa kiểm trên dữ liệu vận hành. Không gộp tiền của hai bài vì khác kỳ và đối tượng.

[Thống kê tính lại](results.json) · [Ca thử bổ sung](test_review.py) · [Lệnh kiểm](#cách-chạy)

## Liên thông P01 và P07

[Thiết kế chính](../../research/coordination_limits/PROTOCOL.md) giữ một thị trường 1.000 hồ sơ, một chiến dịch 30 ngày. Mục tiêu là giá trị dự báo. Chênh thu ròng thực hiện phải chấm **sau** khi chọn. Đọc [bảng gốc](../../research/coordination_limits/development/pairs.jsonl), dùng lần thứ nhất cho chất lượng. Cả hai lần trên mỗi đề được dùng khi tính thời gian bằng giây. P95 nội suy ở vị trí 0,95 nhân số quan sát trừ đi một, theo chỉ số từ 0.

| Số đo | 40 người | 4 người |
|---|---:|---:|
| Đề phát triển, mỗi đề lặp hai lần | 30 | 30 |
| Trùng danh sách đề xuất giữa hai cách giải | 28 | 30 |
| Trùng cả người được phân công | 0 | 30 |
| Mới trừ gốc, dự báo bình quân, nghìn đồng | −0,000238 | 0 |
| Mới trừ gốc, thực hiện bình quân, nghìn đồng | −0,041714 | 0 |
| Trần dự phòng lớn nhất đã dùng, trên mức 1.650 | 1.649,999913 | 1.649,999837 |
| Trung vị gốc khi chạy trước / sau | 0,277 / 0,272 | 0,292 / 0,306 |
| Trung vị mới khi chạy trước / sau | 0,431 / 0,432 | 0,457 / 0,460 |
| Từng chạm trần nút / đã giải tiếp thành công / dừng ở trần cuối, đếm theo đề | 26 / 16 / 10 | 24 / 21 / 3 |

[Đối chiếu thống kê](limits.py) kiểm đủ 123 cặp, gồm ba lượt của ca đã biết 313893907. Con số bằng không ở hàng phân công không mâu thuẫn với tính lặp được của từng cách giải. Mỗi cách lặp đúng lịch của nó, nhưng hai cách có thể chọn mã người khác nhau mà cùng lợi ích mô phỏng. Chưa tính chi phí đổi người.

### Tính lại từng lịch

[Bảng phát triển](../../research/coordination_limits/development/report.json) chỉ lưu tóm tắt và dấu vân tay. [Lệnh phát lại](replay.py) dùng chính hai bộ giải để sinh lại 60 cặp đề. Đã chạy hai lượt rà. Trong mỗi lượt, 60/60 bản ghi đầy đủ trừ thời gian đều trùng dấu của lần đầu. [Sổ riêng](ledger.py) tính lại 300 phương án của mỗi lượt, gồm năm cách trên từng đề. Nó còn đọc trực tiếp chín phương án có sẵn của ca ngoại lệ trong [bản cũ](../../quality/reproduction/limit/record.json.gz) và [bản đầy đủ](../../research/coordination_limits/development/exception.json.gz). Không cộng số lần phát lại vào mẫu thời gian hoặc số đề.

- Cả hai bộ giải cùng nhận lịch khả thi dự phòng tốt hơn theo dự báo giữa cách sửa trùng và cách phản hồi. Dữ liệu đưa vào không chứa biến chấm. Trong [phép so](../../research/coordination_limits/api.py), lần lấy biến chấm để thanh toán đặt sau hai lần giải. Bộ sinh chung cũng dựng biến ẩn khi tạo đề nhưng không chuyển chúng vào bộ chọn. Kiểm lại điều này bằng cách đọc mã và bằng phép tính sổ riêng, chưa có cách ly tiến trình giữa chọn và chấm.
- Sổ riêng dựng lại nhu cầu và biến thanh toán từ luồng thứ ba của hạt, kiểm quyền liên hệ, trùng khách, tần suất, hạn, vùng, kỹ năng, thời gian từng người, trần kênh 100/150/170 và dự phòng. Phí mỗi lượt gọi, nhắn và ứng dụng lần lượt 3, 0,7 và 0,18 nghìn đồng. Với P02 và P03, phần quỹ ngoài phí bằng 5/3 lần chi phí kỳ vọng, chi khi biến thanh toán nhỏ hơn 0,6. P04 chỉ là mời rà soát, tính trọn chi phí kiểm tra. Không lặp phí vốn, chấm lợi ích gộp theo nhu cầu rồi trừ chi thực hiện.
- Đơn vị 30 ngày là quy ước của chiến dịch. P02 lấy 1/12 giá trị năm, P03 quy đổi tuyến tính phần đầu kể từ khi tái tục, P04 ghi nhận giá trị thông tin của việc rà soát. Vì vậy tổng này chưa phải thu nhập kế toán phát sinh đúng trong tháng.
- Mốc 313893907 có cùng thị trường. Lịch mới thay chín đề xuất so với bản chạm trần cũ. So với cách giải gốc hoàn tất, danh sách đề xuất khớp nhưng 13 người phụ trách cuộc gọi được đổi mã. [Chứng nhận](../../research/coordination_limits/certificate.json) riêng do nhóm tác giả tính lại khi chạy `verify` xét 1.460.312 tổ hợp. Đường kiểm của chúng tôi tính lại giá trị khả thi 1.701,085817. Không tự vét cạn lần thứ hai bằng thuật toán khác.

### Sai lệch do thời gian dừng

Giới hạn của cách cũ áp dụng cho từng lần gọi, cách mới dùng đồng hồ an toàn chung và trần nút từng pha, nên cùng ghi 5 giây không hàm ý ngân sách tính toán bằng nhau. Trong [56 lượt thăm dò](../../research/coordination_limits/sensitivity.json), 14/28 lượt cũ có thời gian tổng lớn hơn tham số, tỷ số lớn nhất 2,21 lần. Chỉ 13/28 lượt kết thúc ở trạng thái giới hạn. Một lượt ở mốc 4 giây kết thúc sau 4,029 giây vẫn báo đã giải vì đồng hồ của mỗi lần gọi riêng có thể chưa hết. Cách mới có 17/28 lượt dừng vì nút, không lượt nào vượt tham số thời gian.

Ở đề 3701 cơ sở, lượt thăm dò mới dừng tại 16/16 nút, pha tiếp theo đạt tối ưu tại 70/128. Hàng cuối ở bảng trên chỉ tính một lần theo đề. Khi thiếu người, hạt 3704 có hai pha cùng dùng 16 nút, nhưng pha sau có hạn 128 nên đã giải xong. Kết luận theo trạng thái cuối khác kết luận “đã từng chạm trần”. Trên ca ngoại lệ ở hạn 4 giây, cách cũ có hai danh sách đề xuất khác nhau qua ba lần.

Các mốc độ nhạy được chọn có chủ đích sau lần đo đầu. Đổi thứ tự giải giữa hai lần giảm sai lệch do chạy trước, chưa khống chế tải máy, bộ nhớ đệm hay thời gian tạo đề. Không ngoại suy từ một ca nhanh hơn sang cả hệ thống. Không dùng điểm thực hiện cao của một lượt dừng sớm để chọn ngưỡng. Không thể suy ra thời gian thực hay số nút từ dấu vân tay quyết định.

### Hai lỗi kiểm chứng đã được sửa

1. Trên bản sao hạt 313893907, thay lịch mới bằng lịch dự phòng, tính lại dấu quyết định, chỉ tiêu và khoảng cách tới cận. Ghi mọi lá là vô nghiệm thư giãn, để trống các pha và giữ trạng thái toàn bài đã giải. Bộ kiểm trước sửa trả danh sách lỗi rỗng. Lịch 1.666,204325 bị lịch khả thi 1.701,085817 trong cùng hồ sơ vượt 34,881492. Thêm nữa, nhánh không ép chọn luôn chứa lịch rỗng. Sau sửa [kiểm chứng](../../research/coordination_limits/audit.py) phát hiện có lịch tốt hơn.
2. Chỉ thay điểm thực hiện đầu tiên trong tệp độ nhạy bằng 100 triệu, không đổi các tệp khác. Trước sửa, kiểm chứng vẫn kết luận ổn định. Sau sửa [trình kiểm](../../research/coordination_limits/verify.py) từ chối vì sai dấu. Sổ riêng cũng loại điểm ngoài khoảng khả thi. Vì nhu cầu nhân tối đa 2 và dự phòng không quá 1.650, điểm thực hiện không vượt 2 × (dự báo + 1.650).

Bản kiểm RDL-64 tách [phiên bản rà soát](../../research/coordination_limits/review_lock.json) khỏi mã đã đo. Dấu của tệp độ nhạy chuẩn hóa LF trước và sau là `089414bbff6f9fffea3cc57ff2a50ec20c32b870c2d61e3d726fba8de4b00f4b`. Các phép thay đổi chỉ diễn ra trong bộ nhớ. Đối với 56 lượt độ nhạy không lưu chi tiết từng lịch, chỉ kiểm thứ tự, bảng giới hạn, phương pháp, số liệu, cận khả thi và tính nhất quán trước khi đối chiếu dấu.

## P02 · Quyền chờ

[Thiết kế](../../research/menu_option/PROTOCOL.md) dùng tiền nghìn đồng cho 1.000 hồ sơ trên 12 tháng. [Bộ kiểm](option.py) đối chiếu 42 [bảng quyết định](../../research/menu_option/tables.json), 168 [dự toán](../../research/menu_option/planning.csv), 1.260 [dòng điểm mặc định](../../research/menu_option/scores.csv) và 48 [hàng tổng hợp độ nhạy](../../research/menu_option/sensitivity.csv). Tổng cộng tính lại 5.220 điểm gồm cả độ nhạy. Chênh lệch tuyệt đối lớn nhất so với điểm mặc định được lưu có làm tròn là 5,20 × 10⁻⁹ nghìn đồng.

| Tự chọn trừ quyết định ngay | Chênh lệch bình quân | Khoảng t 95% mô tả | Thắng / hòa / thua |
|---|---:|---:|---:|
| Cơ sở | −3.948,15 | −5.075,42 đến −2.820,89 | 1 / 0 / 11 |
| Bất lợi | +20.257,06 | +17.056,12 đến +23.458,01 | 12 / 0 / 0 |
| Đảo chiều | −8.954,89 | −9.957,20 đến −7.952,58 | 0 / 0 / 12 |
| Bình quân đều theo hạt | +2.451,34 | +740,37 đến +4.162,31 | 10 / 0 / 2 |

**Phản ví dụ cho việc coi lợi ích là chắc chắn.** Hai trong ba tình huống riêng có chênh âm. Gọi q là tỷ trọng bất lợi và chia đều phần còn lại. Giữ nguyên hai chính sách đã học, chênh bình quân xấp xỉ −6.451,52 + 26.708,59q. Hòa vốn ở q ≈ 24,16%. Tại q = 10%, chờ mất 3.780,66. Ngay cả khi chia đều, nếu nhãn bị đảo 15% mà bên mua phép thử không biết, chênh còn −5.538,58. Nếu chờ hai tháng, còn −250,17. Đây đều là giả định, chưa có ước lượng tần suất thật.

- Học trên 4601–4618, chấm trên 4619–4630. Mỗi hạt đóng góp một giá trị bằng trung bình ba chênh lệch. Kiểm phụ năm vòng giữ ngoài sáu hạt liên tiếp cho +2.323,85. Các vòng có dữ liệu học chung. Không cộng 30 lượt này vào 12 hạt chính. Cả dãy đã được biết trong công trình phát triển trước.
- Danh mục thử cố định 676. Trước thử chỉ dùng bảng danh nghĩa của hạt mục tiêu và phần dư đã ghép đúng cặp từ ba trạng thái của mỗi hạt lịch sử. Kiểm từng dấu thị trường và mọi hành động ứng với K, kể cả phần đuôi. Số đếm dùng nhị thức có hoàn lại, xác suất dương là chọn gói và thực trả phí. Bảng được chọn chung trước khi tính điểm ba tình huống. Đối chứng chính cũng có quyền bỏ, cùng phân phối ban đầu. Cận biết trước chỉ được dùng khi chấm.
- Tất cả 12 hạt chính đều chọn 144, mức lớn nhất được cho phép. Chi phí 250 + 150 + 5 × 144 = 1.120 kể cả khi bỏ. Chỉ khi mở mới ghi 11/12 giá trị năm. Điều này thu hẹp cả khoản âm khi triển khai ngắn hơn. Tách việc không mở ngay từ đầu có giá trị 0 khỏi hủy sau khi đã trả 1.120. Mô hình không cho trần quỹ riêng ngoài các cỡ thử hữu hạn và phí đã nêu. Không suy ra 144 là cỡ tối ưu ngoài lưới.
- [Kiểm phụ lục](appendix.py) tính lại 145 phiếu theo K của hạt 4625, gồm xác suất từng đuôi dương theo sai số tương đối, cùng 96 tỷ lệ nhóm từ trọng số từng hồ sơ. Tỷ lệ phí cao của nhóm theo dõi giảm bình quân nhưng tăng ở cơ sở. Không suy ra công bằng cho từng cá nhân.
- Sử dụng lại bộ sinh dân số và [sổ P02](../menu/oracle.py) mà phép kiểm của tác giả cũng dùng. Phép tính độc lập ở đây là ghép hạt, dựng phân phối, tính nhị thức bằng truy hồi, chọn biểu, tính phí và diễn giải thống kê. Số tiền cơ sở dùng chung sổ có thể có lỗi chung. Khoảng t tính bằng [công thức riêng](../adaptive/reference.py), không phải kiểm định xác nhận.

## Cách chạy

Chạy từ gốc kho với môi trường dự án. Các lệnh dưới đây chỉ đọc tệp bằng chứng. Lệnh phát lại chạy lại hai bộ giải, mất nhiều thời gian và có thể khác vì đồng hồ.

~~~powershell
$env:PYTHONUTF8 = "1"
$env:OPENBLAS_NUM_THREADS = $env:OMP_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
$py = ".venv/Scripts/python.exe"
& $py -B -m quality.research_review
& $py -B -m quality.research_review.replay
& $py -B -m pytest -q -p no:cacheprovider quality/research_review research/coordination_limits research/menu_option
& $py -B -m research.coordination_limits.verify
& $py -B -m research.menu_option.experiment --check
& $py -B -m research.menu_option.explain --check
~~~

Mã thoát quan sát là 0 cho từng lệnh. Có 31 phép thử bổ sung và 195 phép thử khi gộp hai nhóm nguồn. Lệnh phát lại trả 2 nếu dấu quyết định đầy đủ khác bản đo. Một kết quả khác cần tách nguyên nhân do nguồn đầu vào, lựa chọn hay thời gian dừng. Không tự chọn lần khớp để thay lần khác.
