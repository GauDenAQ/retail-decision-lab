# P12 · Xem kết quả nhiều lần thì dễ báo nhầm đến đâu?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Khi cả ba nhóm đều không có tác động, lặp ngưỡng cố định cho tỷ lệ báo nhầm 11,78%.** Chỉ xem một lần cho 4,94%. Chia mức sai lầm theo thời gian và tính tới sự phụ thuộc của hai mốc liền nhau cho 4,76%. Giới hạn 5% của cách sau có chứng minh trong mô hình chuẩn đã chốt. Nếu độ lệch chuẩn thực bằng 1,5 lần dự kiến, chính cách này báo nhầm **27,02%**.

[Thiết kế trước đo](PROTOCOL.md) · [Chứng minh và phản ví dụ](MATH.md) · [Bảng đủ chín phương án](TABLES.md) · [Bài dạy](LESSON.md) · [Bằng chứng theo hạt](development.json) · [Bàn giao](HANDOFF.md)

## Một câu hỏi, ba quyết định

Nên dành bao nhiêu cặp cho mỗi nhóm, lúc nào đủ bằng chứng để chọn và có nên dừng sớm để tiết kiệm? [P12 gốc](../../projects/P12/README.md) đã chia mức sai lầm giữa nhóm và lượt. Nếu thử hai đợt, đợt sau chỉ kiểm dữ liệu **mới**. Cách làm sai trong bài này là dùng một ngưỡng cố định nhiều lần trên dữ liệu **tích lũy**, ký hiệu `peek`. Không gán sai lầm ấy cho V1.

Ở mỗi hạt, lấy 1.000 hồ sơ giả lập để ước lượng lưu lượng theo đúng [P12.generate](../../projects/P12/model.py). Không dùng chúng làm kết quả thử. Mỗi cặp thử có hai quan sát độc lập, một bên nhận thay đổi, bên kia làm đối chứng. Ba nhóm có độ lệch chuẩn mỗi nhánh 4, 7, 10 và dự báo hiệu ứng 0,65, 1,70, 1,90 nghìn đồng trên người. Cam kết tối đa 950 nghìn đồng. Mỗi nhóm nhận tối đa 240 cặp, theo khối 20 cặp và tối đa 28 ngày tuyển. Phí theo cặp và theo ngày đã khóa trong [giao thức](PROTOCOL.md). Không chuyển phần tiết kiệm sau khi dừng sang nhóm khác.

**Phân bổ mới.** Liệt kê các bộ ba cỡ mẫu để giảm phương sai của ước lượng mức tác động bình quân theo tỷ trọng lưu lượng, có tính ngày tuyển tròn. Mục tiêu này có nghĩa khi đi tới cỡ mẫu cố định. Dùng cùng kế hoạch cỡ mẫu trong năm cách dưới đây để so tác động của việc xem và dừng.

| Khóa | Cách đọc dữ liệu |
|---|---|
| `fixed` | Chờ đủ mẫu rồi kiểm một phía ở mức 0,05/3 mỗi nhóm. |
| `peek` | Dùng lại nguyên ngưỡng đó ở tối đa bốn lần xem tích lũy. Đối chứng cố ý sai. |
| `bonf` | Chia 0,05/3 theo gia số bình phương tỷ lệ thông tin. Kiểm riêng từng mốc theo phần được chia. |
| `adjacent` | Giữ cùng phần chia. Tính cận trên của xác suất vượt ngưỡng hiện tại mà mốc liền trước chưa vượt. |
| `guard` | Dùng ngưỡng trên của `adjacent` nhân 1,5, ứng với giả định có trần độ lệch chuẩn. |

Nếu thống kê thấp hơn −1,5 thì dừng không chọn nhóm. Đây là quy tắc tiết kiệm mẫu. Với `fixed` chỉ có mốc cuối. Mỗi quyết định chỉ đọc khối đã đến mốc, không nhận mã tình huống, hạt hay hiệu ứng thực. Khi nhãn đến muộn, số đã nhận có thể vượt số có mặt trong phép kiểm. Luôn tính phí và tác động của các cặp đã nhận.

**Bốn đối chứng V1.** Gọi trực tiếp bộ chọn gốc với cấu hình mặc định. `v1_equal` chia theo vòng. `v1_neyman` ưu tiên theo lưu lượng, độ lệch chuẩn và chi phí. `v1_interim` chia theo vòng với hai đợt độc lập. `v1_opt` tối đa hóa lãi dự báo trong thực đơn V1, cho phép bỏ thử. Đối chiếu quyết định, ngày, phí và tiền với chính [V1.simulate](../../projects/P12/model.py) ở `null`, `benefit` và `mixed`. Ở `delayed`, đối chứng đợi nhãn trước khi bắt đầu đợt mới. Ở `volatile`, áp sai số phương sai như nhau cho mọi quy tắc. Hai trường hợp này là phép mở rộng. Hiệu ứng được cố định theo bảng tình huống, khác phép rút sai lệch ngẫu nhiên trong `V1.evaluate`.

## Đọc kết quả

30 lịch phát triển từ 5201 đến 5230, mỗi lịch 10.000 lần thử ba nhóm. Mỗi ô có 300.000 lần thử, dùng chung nhiễu giữa các cách chấm. Các khoảng dưới đây chỉ đo sai số Monte Carlo có điều kiện trên những lịch đã chọn. Tỷ lệ tính theo %, chênh lệch tỷ lệ theo điểm phần trăm, tiền theo nghìn đồng cho 90 ngày.

### 1. Rủi ro báo nhầm trong họ ba phép thử

Một lần thử được tính là báo nhầm nếu chọn ít nhất một nhóm có hiệu ứng không dương. Tại toàn không, sự kiện này trùng với chọn sai. Bảng cho trường hợp chuẩn kế hoạch đúng, cùng cột phản ví dụ lệch chuẩn.

| Quy tắc | Mô phỏng toàn không | Khoảng xấp xỉ 95% | Tích phân độc lập | Khi độ lệch chuẩn tăng 50% |
|---|---:|---|---:|---:|
| Một lần | 4,937 | 4,859 đến 5,015 | 4,917 | 21,646 |
| Lặp ngưỡng | 11,784 | 11,668 đến 11,899 | 11,785 | 41,164 |
| Chia từng mốc | 3,372 | 3,307 đến 3,436 | 3,378 | 23,686 |
| Hai mốc liền nhau | 4,764 | 4,688 đến 4,841 | 4,744 | 27,023 |
| Có trần độ lệch chuẩn | 0,109 | 0,098 đến 0,121 | 0,111 | 4,759 |

Hiệu `peek − adjacent` là **7,019 điểm phần trăm**, khoảng ghép cặp 95% từ 6,928 đến 7,111. Trên từng lịch, tỷ lệ quan sát của `adjacent` dao động từ 4,33% tới 5,29%. Một lịch có thể vượt 5% do sai số lấy mẫu. Cận Hoeffding hai phía khá rộng, bán kính 0,248 điểm phần trăm cho cả ô. Cộng bán kính ấy vào 4,764% còn vượt 5%. Bảo đảm đến từ [chứng minh](MATH.md) và điều kiện mô hình, không thể suy ra chỉ từ tần suất mẫu.

`guard` kiểm soát được tình huống lệch chuẩn đã dựng nhưng phải đánh đổi. Khi cả ba nhóm thực sự có lợi và độ lệch chuẩn đúng dự báo, công suất bình quân chỉ còn 5,14%, so với 27,93% của `adjacent`. Không có cơ sở để cho rằng độ lệch chuẩn thế giới khác cũng bị chặn tại 1,5 lần.

### 2. Báo nhầm khác với chọn sai

Ở `mixed`, hiệu ứng thật là (0, 1,70, −1,90). Với `adjacent`, xác suất chọn từng nhóm lần lượt là 1,614%, 51,078% và 0,044%. Báo nhầm ít nhất một nhóm là 1,658%, bỏ sót nhóm tốt là 48,922%, còn sai ít nhất một quyết định là 49,767%. Hai biến cố đầu có thể cùng xảy ra nên không cộng trực tiếp. Khi cả ba nhóm dương, xác suất báo nhầm bằng 0 theo định nghĩa, trong khi `adjacent` vẫn bỏ sót ít nhất một nhóm ở 98,717% lượt.

Trên `mixed`, `guard` không chọn nhóm âm lần nào trong mô phỏng. Tích phân vẫn cho xác suất khoảng 0,000168%. Cận trên một phía 95% khi không thấy biến cố là 0,000999%. Không thể kết luận rủi ro bằng 0.

### 3. Dừng sớm có tiết kiệm và tăng lãi đồng thời không?

Các hàng dưới lấy `adjacent` trừ `fixed` trên cùng lần thử. Số cặp là tổng của ba nhóm. Khi không có nhóm dương, công suất không xác định.

| Tình huống | Δ cặp thực nhận | Δ công suất | Δ lãi | Khoảng ghép cặp 95% của Δ lãi |
|---|---:|---:|---:|---|
| Toàn không | −23,65 | — | +61,70 | 61,32 đến 62,08 |
| Ba nhóm dương | −28,15 | −2,394 | −416,87 | −433,19 đến −400,54 |
| Có lợi, không đổi và có hại | −47,00 | −3,570 | −139,18 | −153,64 đến −124,73 |
| Cùng hiệu ứng, nhãn trễ bảy ngày | −2,43 | −3,570 | −230,60 | −243,78 đến −217,42 |

Ở ba hàng có nhóm dương, `adjacent` thua `fixed` về lãi trung bình trên **cả 30 lịch**. So với `bonf` trong `mixed`, phương án hai mốc tăng công suất 6,149 điểm phần trăm và lãi 944,51, đồng thời tăng báo nhầm 0,465 điểm phần trăm. Mức báo nhầm thấp nhất không tự động đem lại nhiều quyết định đúng nhất.

Nhãn trễ không làm thay đổi cờ chọn vì giữ nguyên thứ tự và giá trị quan sát. Với `adjacent`, số cặp đã nhận nhưng chưa dùng khi chốt tăng từ 3,12 tới 47,70. Tỷ lệ có nhóm dừng trước mốc cuối vẫn là 69,46%. Lãi giảm 821,37 so với chính nó khi nhãn đến ngay. **Dừng xem sớm và dừng tuyển sớm là hai sự kiện khác nhau.**

Ở `mixed`, `adjacent` mất bình quân 9.942,92 so với biết trước dấu và chọn nhóm tốt ngay. Số này gồm phí 799,25, phần mất trong thời gian thử 1.767,89 và phần mất do chọn sai sau chốt 7.375,78. Chi tiết từng phương án nằm trong [bảng kết quả](TABLES.md).

### 4. Điều gì còn đúng ở V1?

Đọc kết luận **MIXED** của V1 cùng [ví dụ P12 gốc](../../projects/P12/README.md). Tối ưu lãi theo dự báo không bảo đảm tối ưu lãi khi hiệu ứng thật đổi dấu hoặc gần 0. Chỉ tiêu sai ít nhất một nhóm cũng phạt việc bỏ sót hiệu ứng dương gần 0 như bỏ sót một hiệu ứng lớn. Đặt dự báo bằng 0 từ trước có thể khiến bộ chọn bỏ thử, nên không đo được rủi ro báo nhầm của một kế hoạch đã mở. Thí nghiệm này giữ dự báo dương và đặt sự thật bằng 0 **sau khi** lập kế hoạch. Tên tình huống `mixed` ở đây chỉ ba dấu hiệu ứng. Kết quả phát triển mới không thay xếp loại cũ.


- Cùng số nhóm và nguồn dự báo, phương sai bình quân ở cỡ cuối giảm từ 0,269587 của `v1_neyman` xuống 0,267673 với phân bổ nguyên chính xác, giảm khoảng 0,71%. Kế hoạch khác ở 18/30 lịch. Trong `mixed`, lãi của `fixed` thấp hơn `v1_neyman` 508,59. Riêng hạt 5202, hai phân bổ tương ứng là (100,160,100) và (120,180,80). Phương sai giảm từ 0,262266 tới 0,257849, lãi giảm từ 7.549,60 tới 6.785,46.
- `v1_opt` chọn một lượt ở mọi nhóm được thử trong cả 30 lịch. `v1_interim` mới là đối chứng hai đợt thực sự trên dãy này. Trong `mixed`, `v1_opt` đạt công suất 70,35% và lãi 9.340,94, cao hơn 51,08% và 7.233,88 của `adjacent`. Hiệu lãi ghép cặp `adjacent − v1_opt` bằng −2.107,07 với khoảng 95% từ −2.131,49 tới −2.082,65. Khi toàn không, hiệu lãi lại dương 51,84 nhờ tiết kiệm chi phí. Chênh lệch này còn có tác động của cách phân bổ. Để tách riêng quy tắc dừng, dùng so sánh với `fixed`.
- [Bộ kiểm V1](../../projects/P12/audit.py) đối chiếu tính nhất quán của giá trị và cận tự khai. Ở 5201, gắn nhãn `OPTIMAL`, đặt cận bằng mục tiêu 8.363,81 và chênh lệch bằng 0 cho phương án chia đều vẫn qua bộ kiểm này. [Bộ vét cạn riêng](v1_check.py) tìm thấy 3.163 phương án khả thi và giá trị tốt nhất 10.798,92. Chênh 2.435,11 là giá trị **dự báo**. Trên 30 lịch, đã xét 92.334 phương án khả thi và xác nhận bộ chọn tối ưu V1 đạt đỉnh thực đơn của nó. Ca sửa nhãn chỉ ra giới hạn xác minh chứng nhận.
- Giới hạn chung là giả định biết σ, khối độc lập, nhãn trễ đồng đều, giá trị tuyến tính, không có nhiễu do khách tác động lẫn nhau, không có mất nhãn phụ thuộc kết quả. Tổn thất chỉ định giá bằng mức tăng giả định, không áp thêm phạt phát hành nhầm khi tác động bằng 0. Chưa khảo sát thiên lệch ước lượng sau chọn hoặc tác động ngoài kỳ.

## Chạy ngoại tuyến

Từ gốc kho với [môi trường đã khóa](../../requirements.lock), chạy tuần tự. Không cần cài thêm, không nhận tệp dữ liệu. Chỉ truyền tham số phát triển có trong giao thức.

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONIOENCODING = "utf-8"
$env:OMP_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -m research.sequential.demo --seed 5201 --scenario delayed --method adjacent --index 0
.\.venv\Scripts\python.exe -m pytest research/sequential -q -p no:cacheprovider
.\.venv\Scripts\python.exe -m research.sequential.experiment --verify
.\.venv\Scripts\python.exe -m research.sequential.report --verify
```

[Demo](demo.py) in JSON của một lần thử, chỉ ghi mốc đã tới, so lại bằng cách cộng vô hướng. [Thực nghiệm](experiment.py) không đối số tính lại tóm tắt. `--verify` kiểm mã băm nguồn và khớp toàn bộ kết quả ngoài `runtime` trên cùng môi trường. [Trình dựng bảng](report.py) kiểm nội dung bảng từ JSON. `--save` của hai lệnh chỉ tạo mới, từ chối ghi đè. Sai khác số thực giữa môi trường có thể làm khác dấu vân tay. Không thay hạt để khớp lại.

Trong [development.json](development.json), `traces` ghi lưu lượng, cỡ mẫu, mức cam kết, dấu vân tay nhiễu và trung bình từng hạt theo `fields`. `methods` ghi thống kê từng ô, `differences` ghi hiệu cùng lần thử. `mean` và `se` là trung bình và sai số chuẩn có điều kiện, `ci95` là khoảng xấp xỉ nếu SE dương. `zero_upper95` là cận trên một phía khi không thấy biến cố. `sd_seed`, `lo_seed`, `hi_seed` mô tả dao động của trung bình từng lịch. `integral` là giá trị đối chiếu số khi có. Xác suất ở thang 0–1, `_k` là nghìn đồng, `days` là số ngày đến lần chốt muộn nhất. Các tỷ lệ hàng loạt không thay thế cho quyết định của từng hạt.

## Nguồn và phạm vi đã đọc

Tra cứu công khai ngày 27/12/2026. Không lấy dữ liệu thử hay giả định thương mại từ tài liệu ngoài.

- Lan và DeMets (1983), [Discrete sequential boundaries for clinical trials](https://academic.oup.com/biomet/article-abstract/70/3/659/247777?login=false), Biometrika 70(3), 659–663. Đọc tóm tắt về lập biên theo ngân sách tích lũy và các thời điểm xem. Cận hai mốc, quy tắc chia theo bình phương và hằng số trong bài là thiết kế riêng minh họa.
- Johari, Pekelis và Walsh (2019), [Always Valid Inference](https://arxiv.org/pdf/1512.04922#page=13), bản v3, trang 12–13, công thức (1)–(3), mục 4, Định nghĩa 1 và đầu Định lý 1. Đọc phân biệt kiểm ở thời điểm cố định với suy luận hợp lệ tại mọi thời điểm dừng. Bài này chỉ dùng hữu hạn mốc đã chốt.
- Wright (2014), [A Simple Method of Exact Optimal Sample Allocation under Stratification with Any Mixed Constraint Patterns](https://www.census.gov/content/dam/Census/library/working-papers/2014/adrm/rrs2014-07.pdf#page=3), đọc tóm tắt và đầu mục 1 về phân bổ nguyên theo tầng và vấn đề làm tròn. Trường hợp ngân sách theo ngày ở đây được vét cạn riêng.
- Hoeffding (1963), [Probability Inequalities for Sums of Bounded Random Variables](https://userpages.cs.umbc.edu/lomonaco/f08/643/hwk643/Hoeffding.pdf), đọc phần tóm tắt về tổng biến độc lập bị chặn. [Phần toán](MATH.md) nêu cách áp dụng cho chỉ báo ở cấp lần thử và cận riêng cho trường hợp không thấy biến cố.

Chỉ dùng để học và kiểm toán mô phỏng. Không tư vấn thử nghiệm trên người thật hoặc triển khai sản phẩm.

