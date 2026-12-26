# Biên bản kiểm tra độc lập

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Reviewer chạy từ thư mục trống riêng từng lần. Dùng Python trong môi trường đã khóa. Lệnh `.venv/Scripts/python.exe tests/independent/review.py P01` tái lập một lần kiểm. Đổi mã để kiểm bài khác. Nhật ký được lưu tại `runs/reviewer_<mã>_<UTC>/`, gồm `review.json` (mã thoát thực, phiên bản, SHA256 của tệp quy về LF, số giây, dấu vết kiểm tra source có thay đổi), `pytest.txt` và dữ liệu dùng đối chiếu. Bản phát hành có thể chỉ kèm mã tái tạo. Kiểm độc lập một bài không thay cho kiểm tải, ký nghiệm thu kỹ thuật, kiểm định dữ liệu thực hoặc phê duyệt triển khai.

## Nhật ký trước tích hợp

- 27/12/2026, giờ Việt Nam. Ca vàng độc lập P01 tính được mức tham lam 150 và tối đa 225 nghìn đồng. Lời giải duy nhất nhắn A và C, gọi B. Vét cạn còn đối chiếu công suất và một chu trình đổi chỗ ba kênh có ràng buộc ngân sách. `.venv/Scripts/python.exe -m pytest tests/independent/test_p01.py -q -p no:cacheprovider` chạy hai ca chuẩn độc lập trước khi nối mã solver, mã thoát 0, `runs/reviewer_gold_v1/pytest.txt`. SHA256 tệp kiểm đầu tiên 896eccbc28d365588708fc4410108a39b6b0a0a5afda5e9b759a4547ba9b91e8. Kết quả này chưa xác minh mã dự án.

## Ca lỗi

### Q-001 · Cao · Leader · Khởi tạo HiGHS

Trong Python 3.10.7, SciPy 1.15.3 trên máy kiểm thử, gọi `doctor` với số luồng mặc định trước `milp(...,options={"threads":1})` trong cùng tiến trình trả trạng thái 4 “HiGHS Status 0: Not Set”. `doctor` ban đầu trả 0, kể cả khi OMP, MKL và OpenBLAS đặt một luồng. Lỗi ảnh hưởng khi dùng nhiều bộ giải chung tiến trình. Tách lệnh CLI thành tiến trình riêng không tự chứng minh còn lỗi này.

Tái hiện `.venv/Scripts/python.exe -m pytest tests/independent/test_highs.py -q -p no:cacheprovider`, mã thoát 1, `runs/reviewer_Q001/pytest.txt`. SHA256 doctor.py 06af6fbd74008114118696bd355b659cb6646f6592214e466a0a76ec1322206a. Yêu cầu đặt cùng số luồng từ lần gọi đầu, rà cả các dự án khác.


Đóng Q-001 sau khi sửa doctor.py, SHA256 f1bf56471b356bb5a3f0ce9a75ba9b6ac1347dbfa96d7833bea8cc05306c25ca. Chạy lại cùng lệnh trong tiến trình mới, 1/1 qua, mã 0, `runs/reviewer_Q001_fix/pytest.txt`.

### Q-002 và Q-003 · Solver · P01

- Q-002 mức trung bình. Giao diện nhận đề xuất ngày 30 và 999 ngoài chỉ số 0–29 của kỳ mặc định, vẫn chọn tiếp thị. Đã thêm kiểm tra kỳ.
- Q-003 mức thấp về tiền, ảnh hưởng ràng buộc cứng. Hai chi phí 0,5 và 0,5000009 nghìn đồng được nhận cùng lúc với quỹ 1. HiGHS báo tối ưu 10 thay vì mức khả thi tối đa 8. Đã siết dung sai bộ giải và hậu kiểm tổng chi, có phương án khả thi nếu cần sửa nghiệm.
- Tái hiện `.venv/Scripts/python.exe -m pytest tests/independent/test_p01.py -k "adapter_rejects or milp_tolerance" -q -p no:cacheprovider`, trước sửa mã thoát 1, ba ca hỏng, `runs/reviewer_Q002_Q003/pytest.txt` và `sha256.txt`. Sau sửa, cả ba đều qua trong lần kiểm P01 bên dưới.

### Q-004 · Chặn chạy · Solver · P01

Bộ sinh thiếu trường eligible trong khi mã chọn phương án yêu cầu trường này. `.venv/Scripts/python.exe -m pytest tests/independent/test_p01.py -k "simulation or adapter_rejects or milp_tolerance" -q -p no:cacheprovider` mã thoát 1, `runs/reviewer_Q004/pytest.txt` và `sha256.txt`. Đóng sau khi bổ sung trường ở phía bộ sinh và chạy lại cả mô hình trên dữ liệu giả lập.

## Đối chiếu mã dự án

- Dữ liệu chung. `.venv/Scripts/python.exe -m pytest tests/independent/test_world.py -q -p no:cacheprovider` qua 12/12, mã 0. Có phép thử đổi thứ tự, lỗi khóa, trùng và thiếu, miền tiền và xác suất, tách luồng ngẫu nhiên, xóa dữ liệu tương lai khi chuẩn hóa, tương quan kỳ vọng. `runs/reviewer_world_01/pytest.txt`.
- P01. Chạy `.venv/Scripts/python.exe tests/independent/review.py P01`, 12/12 qua, mã 0, `runs/reviewer_P01_20261226T182940030329Z/review.json`. Kiểm 16 cặp công suất cho ca vàng, 16 ma trận ngẫu nhiên × 5 mức ngân sách bằng vét cạn, cận khi lọc hoặc dùng đối ngẫu, hết giờ, từ chối, thứ tự bản ghi, công thức và giả mạo nghiệm có tổng điểm cộng lại đúng. Đối chiếu một lần ngoài mẫu ở 80 hồ sơ, seed 172391, cùng ba chính sách. Xếp phản hồi đạt 96,31, tham lam 138,09 và phương án đề xuất 151,79 nghìn đồng. Đây là kiểm hồi quy, chưa kết luận độ ổn định hay lợi ích kinh doanh. Q-002 đến Q-004 đều đã qua. Xác nhận độc lập riêng mô hình P01 trên phiên bản ký ở review.json, cần kiểm lại nếu đổi mã. Còn phụ thuộc nghiệm thu tải và tích hợp của Leader.


### Phản ví dụ ngoài mẫu P01

Lệnh `.venv/Scripts/python.exe tests/independent/p01_challenge.py`, mã 0, `runs/reviewer_challenge_P01_20261226T183144791173Z/challenge.json` và `cases.csv`. Trên 40 seed liên tiếp từ 80000 đến 80039, 32 hồ sơ mỗi lượt, bộ giải thắng tham lam 36 lượt, thua 4 lượt và không hòa. Chênh lệch trung bình +6,09 nghìn đồng trong mô phỏng. Seed 80032 cho thấy ngay cả khi tối ưu đúng điểm dự báo 51,22 so với 41,10, phần ngoài mẫu chỉ đạt 38,25 so với 44,23 nghìn đồng, thấp hơn 5,98 nghìn đồng. Chính sách được chốt trước khi chấm. Các seed này chỉ dành cho phản biện, tách khỏi tập đánh giá chính. Số liệu minh họa sai số dự đoán, không xác nhận lợi ích triển khai.

### Q-005 · Trung bình · Leader · Danh mục chung

`tests/independent/test_world.py` phát hiện bảng channels.csv của lệnh xuất dữ liệu mặc định có công suất (4, 15, 16) trên 100 hồ sơ, trong khi P01 dùng (6, 15, 22). Đơn giá, biên lợi nhuận và trường điều kiện sản phẩm cũng khác. `.venv/Scripts/python.exe -m pytest tests/independent/test_world.py -q -p no:cacheprovider`, mã 1, 14 qua 1 hỏng, `runs/reviewer_Q005/pytest.txt` và `world_sha256.txt`.

### Q-006 · Cao · Leader · Kiểm tệp bằng chứng sau chạy

`.venv/Scripts/python.exe -m pytest tests/independent/test_evidence.py -q -p no:cacheprovider`, mã 1, 5 qua 6 hỏng, `runs/reviewer_Q006/pytest.txt` và `engine_sha256.txt`. Lệnh audit chấp nhận metrics bị sửa, mã phiên bản cũ, trạng thái RUNNING sau gián đoạn, thiếu báo cáo test, thiếu metrics hoặc thiếu validator. Các bản đổi dữ liệu, đổi cấu hình, sửa nghiệm và thiếu phương án phụ đều bị chặn đúng. Thử trong bản sao riêng, giữ nguyên bằng chứng gốc.


Đóng Q-005 và Q-006. Lệnh `.venv/Scripts/python.exe -m pytest tests/independent/test_world.py tests/independent/test_evidence.py -q -p no:cacheprovider` qua 26/26 sau sửa, mã 0, `runs/reviewer_Q005_Q006_fix/pytest.txt` và `sha256.txt`. Bảng kênh và biên sản phẩm khớp P01. Kiểm cuối của lệnh audit đã từ chối cả sáu bộ bằng chứng bị sửa hoặc thiếu.

## Đợt kiểm chéo năm mô-đun đầu

Lệnh `.venv/Scripts/python.exe tests/independent/review.py P01 P02 P03 P04 P07` trả mã 0. Cả 43 ca đều qua, không bỏ qua ca nào. Mỗi lần kiểm ghi lại chữ ký mã theo cùng quy ước của ứng dụng ở trường code_hash trong review.json. Tất cả bài đã được thử trên một seed riêng với ảnh hưởng ẩn thay đổi, thứ tự hồ sơ đảo và một trường kết quả tương lai chèn vào. Ghi nhận kiểm định độc lập ở phạm vi mô-đun theo phiên bản ghi trong từng tệp. Tải, liên thông và đối chiếu chữ ký cuối thuộc vòng nghiệm thu sau.

| Bài | Ca | Kiểm chứng thêm | Thư mục trong runs |
|---|---:|---|---|
| P01 | 12 | Ma trận chuẩn, giới hạn ngân sách, kênh, thời điểm, tham lam, khoảng cách cận và đối chiếu dòng tiền | reviewer_P01_20261226T183851068971Z |
| P02 | 6 | Chấm từng tháng với một mẫu số, xét trọn lưới 1.872 hoặc 144 danh mục, ngưỡng miễn sát biên, phí ngoài lưới và quy đổi theo tháng | reviewer_P02_20261226T183852384402Z |
| P03 | 16 | Sáu mốc cuối tháng và năm nhuận, 360/365, dịch chuyển nội bộ và 1.000 tổ hợp mỗi kịch bản, có nhóm chắc chắn tự tái tục | reviewer_P03_20261226T183853114303Z |
| P04 | 5 | 19 danh mục vét cạn, nới lần lượt bốn giới hạn, từ chối trừ tổn thất hai lần, ẩn cú sốc PD, chỉ phát đề nghị xem xét | reviewer_P04_20261226T183853765368Z |
| P07 | 4 | Quy hoạch động độc lập trên 23 bài ngẫu nhiên, năm lịch giả mạo, thay một phút công suất, nới ràng buộc và không còn nhân sự | reviewer_P07_20261226T183854684439Z |

P07 có ca 5 hồ sơ trong đó một chuyên viên đa kỹ năng và một chuyên viên hẹp cùng có 30 phút. Tham lam nhận 80. Đổi người và nộp phí 6 cho việc 80, dành người đa kỹ năng cho hai việc 42 và 24, thu 140. Nếu mất một phút ở người đa kỹ năng, chỉ còn 116. Việc 999 sai vùng và việc có giá trị âm phải để chờ. Bộ chấm phát hiện được phương án báo 146 gồm người làm quá tải nhưng cộng đúng tổng đã khai.


## Vòng kiểm liên thông và mô-đun bổ sung

Kiểm riêng bằng `.venv/Scripts/python.exe tests/independent/review.py MÃ` cho từng dòng. Lệnh `.venv/Scripts/python.exe -m pytest tests/independent -q -p no:cacheprovider` tổng hợp 88 ca, qua 88, mã 0, nhật ký `runs/reviewer_sweep_01/pytest.txt`. Đây là một mốc phát triển, không phải kết quả cuối.

| Mã | Ca | Đối chiếu độc lập | Bằng chứng trong runs |
|---|---:|---|---|
| P05 | 3 | Vét cạn 4 thế giới × 7 quỹ phút. Xác minh đủ các bước, đồng ý, tuổi hồ sơ, độ trễ và chi phí | reviewer_P05_20261226T184305188365Z |
| P08 | 6 | Nghiệm đóng hai tài sản, chuyển chính sách do phí hoặc rủi ro, đuôi phân số, bài vô nghiệm sát biên và tính lại từ 24 trọng số | reviewer_P08_20261226T184008843533Z |
| P10 | 4 | Thay cả đặc trưng lẫn nhãn hai hàng đến trễ, kiểm gradient tối ưu, Brier và ECE tính tay, vét cạn 729 phương án, thử cú sốc âm và tác động bằng 0 | reviewer_P10_20261226T184239177807Z |
| integrated | 5 | Đối chiếu sổ chi, hồ sơ trùng, từ chối, quá hạn, vượt tải, phí trừ hai lần, quỹ 0 và hậu kiểm kỳ vọng chi so với hai kết cục chi trả | reviewer_integrated_20261226T184159412635Z |

### Phản ví dụ liên thông có phát sinh hành động

Tại phiên bản `runs/reviewer_integrated_20261226T184159412635Z/staff_bottleneck.json`, mỗi kênh có một suất gọi hoặc nhắn. Khách 0 có phương án gọi giá trị ròng 11 và nhắn 10, ba khách khác đều cần gọi nhưng thuộc vùng không có người phục vụ. Cách xử lý trùng chọn cuộc gọi cho khách 0, đạt 11. Khi phối hợp, mỗi lần P01 chọn tin nhắn và một cuộc gọi không xếp được. Sau ba vòng loại dần, phương án phối hợp chỉ đạt 10 và vẫn khả thi. Cho phép vòng thứ tư đạt 11. Đơn vị nghìn đồng. Đây là ca tự tạo, không phải tỷ lệ thất bại thực tế. Nên loại trước những cuộc gọi không có bất kỳ nhân sự nào phù hợp, hoặc xét luôn phương án đã xử lý trùng khi kích hoạt dự phòng.


### Phương án dự phòng và kiểm tra tính toàn vẹn

Sau khi bổ sung lựa chọn `preferred`, chạy `.venv/Scripts/python.exe tests/independent/review.py P06 integrated`. Tại `runs/reviewer_integrated_20261226T184606634893Z`, 5/5 kiểm liên thông đều qua. Ca nghẽn nhân sự phía trên vẫn lộ rõ kết quả 10 và 11, phương án được ưu tiên nay giữ 11. Thử gán lại toàn bộ khoản thưởng ở hai cực, lấy trọng số 60% và 40%, giá trị cùng tiền chi trở về đúng kỳ vọng. Với P06, 8/8 kiểm độc lập qua tại `runs/reviewer_P06_20261226T184606221782Z`. Đã thử năm lưới gồm quỹ 0 và hoàn trả 100%, ngưỡng lệch một đồng, dồn chi, mọi người đạt trần và giả mạo sổ chi một đồng.

- Giao diện tính lại. `.venv/Scripts/python.exe -m pytest tests/independent/test_demo.py -q -p no:cacheprovider` qua 7/7, mã 0, `runs/reviewer_panel_01/pytest.txt`. Đã gọi trực tiếp hàm xử lý tác vụ giao diện, đổi hai tham số trên từng bài P01–P04 rồi đọc lại số liệu từ tệp. Ba đầu vào lỗi bị chặn trước khi tạo thư mục. Phần này chưa đánh giá thao tác thật trên trình duyệt.
- Nguồn nhân sự. Tệp staff.csv nay khớp người, kỹ năng, địa bàn và thời lượng tạo bởi P07 cùng seed. Bộ kiểm `tests/independent/test_world.py` qua 15/15 sau khi thêm đối chiếu này.
- Tính toàn vẹn. `tests/independent/test_aggregation.py` xác minh trung bình và khoảng bất định chênh lệch cặp, kiểm tra tệp đã bị thay đổi và không lùi về lượt cũ khi lượt mới nhất bị ngắt. Sau khi đóng băng phiên bản, chạy `.venv/Scripts/python.exe tests/independent/review.py all` rồi `.venv/Scripts/python.exe tests/independent/review.py --check-latest all`. MATCH đòi hỏi mã ứng dụng, mã kiểm, kết quả kiểm và các tệp bằng chứng khớp phiên bản hiện hành. RECHECK hoặc MISSING cần đối chiếu và chạy lại. Đây là kiểm toàn vẹn cục bộ, không phải chữ ký số của bên thứ ba.


## Chất vấn độc lập trước khi đóng phiên bản

Đây là các câu hỏi do reviewer tự đặt trên dữ liệu giả lập. Mỗi ô nêu điều cần giải trình và cách đối chiếu, không đại diện cho ý kiến của một ngân hàng.

| Bài | Sản phẩm | Rủi ro | Kỹ thuật | Tài chính |
|---|---|---|---|---|
| P01 | **Ai nên nhận cuộc gọi duy nhất?** B, vì A còn phương án nhắn 95. Kiểm `test_gold_without_solver`. | **Có chắc tăng lợi ích?** Bốn lượt thua trong phép thử 40 seed riêng. Xem `p01_challenge.py`. | **Thiếu thời gian thì chọn gì?** Tham lam khả thi được đánh dấu hết giờ, không có chứng nhận tối ưu. Kiểm `test_timing_out_pruning_loss_neither_can_claim_optimality`. | **Đã chi hết quỹ đặt trước chưa?** Chỉ chi ưu đãi khi sử dụng. Đối chiếu chi kỳ vọng với cam kết tại `test_simulation_cash_booking_eligibility_and_hidden_response`. |
| P02 | **Có thêm bậc ba không?** So cả danh mục hai và ba bậc, cùng mẫu số cho từng hồ sơ. Kiểm `test_exhaustive_menus`. | **Nếu mọi người đều được miễn phí?** Lợi ích có thể âm dù tối ưu. Một ca biên đặt cả ngưỡng và mức dùng về 0, so toàn lưới. | **Nhãn sau ngày chốt có tham gia không?** Đảo dữ liệu đầu vào và chèn nhãn tương lai vẫn ra cùng danh mục ở `test_independent_hidden_replay_and_malformed_bundle`. | **Trừ phí vận hành mấy lần?** Một lần trong bài mở danh mục. Đề xuất một gói đã mở dùng giá trị biên quy tháng, kiểm `test_candidates_exclude_rollout_and_normalize_one_month`. |
| P03 | **Giữ sổ hay trả thêm?** Khi không tạo thêm tái tục, bỏ ưu đãi. Vét cạn ở `test_independent_deposit_sweep`. | **Rủi ro quỹ nào dễ bỏ sót?** Cả người tự tái tục cũng nhận thưởng, cần giữ đủ cam kết. Kiểm `test_transfer_limited_by_account_balance_and_preexisting_renewals`. | **Làm tròn tháng thế nào?** Ngày đáo hạn tháng đích bị chặn ở ngày cuối tháng, kiểm năm nhuận và cuối năm tại `test_calendar_clipping`. | **Thêm 10.000 ở sản phẩm có phải vốn mới 10.000?** Nếu 1.200 chuyển nội bộ thì chỉ 8.800 là tăng ròng, kiểm cả ACT/360 lẫn ACT/365. |
| P04 | **Tăng hạn mức có phát sinh lời mời không?** Đầu nối chỉ chuyển hồ sơ xem xét, kiểm `test_adapter_never_releases_credit_increases`. | **Khi nào đánh giá gây hại?** Cú sốc PD làm giảm giá trị cùng danh mục. Cần kiểm hiệu chỉnh khi có dữ liệu thật. | **Thay phân khúc có đổi điều kiện đủ?** Với hồ sơ tài chính và vùng giữ nguyên, danh sách đề xuất bất biến ở ca tám hồ sơ. Kiểm `test_credit_eligibility_loss_charged_once_and_counterfactuals`. | **Trừ tổn thất mấy lần?** Một lần trên dư nợ khi vỡ nợ nhân PD và LGD. Phiếu trừ hai lần trong `loss_twice.json` bị bác. |

## Đợt 10 mô-đun và liên thông

Ngày 27/12/2026 lúc 01:47 giờ Hà Nội, `.venv/Scripts/python.exe tests/independent/review.py P01 P02 P03 P04 P05 P06 P07 P08 P10 P11 integrated` trả 0. Chạy lại lệnh với `--check-latest` cho kết quả MATCH ở cả 11 mục tại mốc đó. Các thư mục có tên `runs/reviewer_*_20261226T18473*Z`. P11 được đối chiếu với truy hồi từng ngày cho 72 tổ hợp vùng, phân khúc và gói ở ba cấu hình, vét cạn 343 phương án ở 10 mức quỹ, thử giới hạn bộ nhớ và toàn bộ dòng tiền dịch chuyển nội bộ. P09 và P12 chưa nằm trong đợt này. Khi mã thay đổi phải lấy biên bản mới.


### Q-007 · Cao trên API mô phỏng · Solver · P09

Mô phỏng trực tiếp với một việc dài 20 phút, một chuyên viên linh hoạt và thời gian chờ xử lý lại −10 cho phép cùng người làm việc 0–20 rồi sửa 10–20. Ca −1 bị hiểu thành ca muộn, còn ca 2 phát sinh lỗi chỉ mục. `.venv/Scripts/python.exe -m pytest tests/independent/test_p09.py -q --tb=short -p no:cacheprovider` trước sửa trả mã 1, 3/5 hỏng, `runs/reviewer_Q007/pytest.txt` và `queue_sha256.txt`. Bộ sinh chuẩn đã từ chối độ trễ âm. Lỗi nằm tại hàm mô phỏng công khai khi gọi trực tiếp.


Đóng Q-007 sau khi kiểm độ trễ và mã ca ở chính giao diện mô phỏng. Lệnh `.venv/Scripts/python.exe tests/independent/review.py P09` qua 9/9, mã 0, `runs/reviewer_P09_20261226T184954262326Z/review.json`. Thử cả vét cạn mọi cách bố trí 1–7 người, đổi tương lai và giữ ca đã chốt, khách trở lại sau lần đầu, đúng phút cuối ca và ràng buộc kỹ năng mới.

### Q-008 · Trung bình · Solver · P09

Khi hai việc đến đồng thời, việc 0 mất 20 phút hạn 60, việc 1 mất 10 phút hạn 15, ưu tiên hạn gần đạt 2 và FIFO theo mã chỉ đạt 1. Đổi nhãn lịch xử lý hạn gần thành FIFO qua được validator nghiệp vụ, mặc dù thay nhãn khiến bước chấm ngoài mẫu áp dụng quy tắc khác. Lớp dấu vân tay của CLI vẫn phát hiện tệp quyết định đã thay. Thử trực tiếp `.venv/Scripts/python.exe -m pytest tests/independent/test_p09.py -q --tb=short -p no:cacheprovider`, mã 1, 8 qua 1 hỏng, `runs/reviewer_Q008/pytest.txt` và `audit_sha256.txt`.


Đóng Q-008. Vòng kiểm tra ở từng phút đã được viết độc lập với hàng đợi sự kiện của bộ giải. `.venv/Scripts/python.exe tests/independent/review.py P09` qua 10/10, mã 0, `runs/reviewer_P09_20261226T185113449455Z/review.json`. Kiểm nhãn sai trực tiếp trong quyết định đã lưu nay phát hiện được.


## Đối chiếu đủ 12 bài lần đầu

Ngày 27/12/2026 lúc 01:53 giờ Hà Nội, lệnh `.venv/Scripts/python.exe tests/independent/review.py P11 P12` qua 2 bài đã thay đổi. Tiếp theo `.venv/Scripts/python.exe tests/independent/review.py --check-latest all` trả 0 với 13 MATCH cho 12 bài và liên thông. Phiên bản P11 và P12 tương ứng ở `runs/reviewer_P11_20261226T185311529435Z` và `runs/reviewer_P12_20261226T185311874009Z`. Bài P12 được đối chiếu đủ tổ hợp kế hoạch ở tám cấu hình, kiểm phân bổ sai số khi xem kết quả hai lần, dừng sớm do hiệu ứng âm và dương, chặn lần xem thứ ba. Dưới giả thuyết không có tác động, xác suất phát hành nhầm ở ít nhất một nhóm qua 15.000 mô phỏng nằm trong khoảng năm sai số chuẩn quanh xác suất tính độc lập.

Lệnh `.venv/Scripts/python.exe -m pytest tests/independent -q --tb=short -p no:cacheprovider --basetemp=runs/reviewer_sweep_20261226T185318457765Z/pytest` chạy thêm các kiểm tra dùng chung, qua 131/131, mã 0. Xem `runs/reviewer_sweep_20261226T185318457765Z/pytest.txt`. Mỗi lần chạy lại cần đổi sang thư mục trống mới để giữ nguyên biên bản cũ. Kết quả chỉ áp dụng cho mã tại mốc đó. Luồng chia khối P01 và bản phát hành cuối cần được kiểm tra riêng.


### Q-009 · Trung bình · Leader · Tái lập từ nhật ký

Lệnh `.venv/Scripts/python.exe -m pytest tests/independent/test_evidence.py -q -k "seed or profile or command or missing_log or evidence[n] or original_run"` trên phiên bản có dấu vân tay tại `runs/reviewer_Q009_20261226T185438029658Z/subject_sha256.txt` trả 1. Bản gốc hợp lệ. Khi thay riêng seed, n, profile, command trong run_manifest.json hoặc bỏ command.log, CLI audit vẫn trả mã 0 cho cả năm ca. Kết quả thuật toán không bị thay đổi, nhưng người kiểm có thể lấy nhầm quy mô hoặc lệnh tái tạo. Lần chạy ban đầu ở `runs/reviewer_Q009_20261226T185415490661Z` trùng lúc mã thay đổi. Lần thứ hai có xác nhận phiên bản ổn định.


Đóng Q-009 sau khi ghim nhật ký và run_manifest qua integrity.sha256 và đối chiếu cấu hình. Lệnh `.venv/Scripts/python.exe -m pytest tests/independent/test_evidence.py -q --tb=short -p no:cacheprovider` qua 16/16, mã 0, `runs/reviewer_Q009fixed_20261226T185604937996Z`. Dấu vân tay dùng để phát hiện hỏng hoặc thay đổi cục bộ. Cơ chế này không xác thực danh tính tác giả.


### Q-010 · Cao · Leader · Báo cáo kết quả gần nhất

Ở `runs/reviewer_Q010_20261226T185641108673Z`, lệnh `.venv/Scripts/python.exe -m pytest tests/independent/test_report.py -q --tb=short -p no:cacheprovider` trả mã 1, ba ca hỏng trên năm. Thay thời điểm sửa thư mục của lượt thành công cũ có thể nâng nó lên thay thế lượt thất bại mới hơn. Ngoài ra, run_manifest.json sai kiểu nhưng hợp cú pháp (danh sách rỗng hoặc null) làm hỏng cả lệnh báo cáo do AttributeError, không tạo bảng đầy đủ cho các bài còn lại.

### Q-011 · Trung bình · Solver · Sổ quỹ khi chia khối P01

Lệnh `.venv/Scripts/python.exe -m pytest tests/independent/test_p01.py -q --tb=short -k stream -p no:cacheprovider` tại `runs/reviewer_Q011_20261226T185746372757Z` trả mã 1, năm qua và ba hỏng. Việc sửa riêng config.json, đổi số lỗi validator hoặc đổi mã thoát thành 1 vẫn qua bước replay. Sửa dữ liệu chi hoặc đổi trạng thái trong metrics đều bị phát hiện. Dấu vân tay mã ở subject_sha256.txt. Mô hình hiện hành tính bậc theo chi vượt ngưỡng riêng của họ sản phẩm có chi tối thiểu 4.000. Phép thử phiên bản đầu ghi ở `runs/reviewer_stream2_20261226T185717123120Z` đã dùng quy tắc phân bậc cũ. Sau khi đối chiếu độc lập, đã cập nhật ngưỡng và thêm kiểm chi vượt ngưỡng không âm.


Đã đóng cả hai lỗi. Q-010 được sửa bằng mốc giờ trong tên lượt chạy và kiểm kiểu tệp trước khi đọc từng trường. Lệnh kiểm lại qua 5/5, mã 0 tại `runs/reviewer_Q010fixed_20261226T185805280844Z`. Q-011 được sửa bằng đối chiếu cấu hình, thông tin trình kiểm tra, nhật ký lệnh và mã thoát. Lệnh kiểm luồng qua 8/8, mã 0 tại `runs/reviewer_Q011fixed_20261226T185844571773Z`.

### Kiểm soát biên và phân rã

Thêm 48 tình huống ở hồ sơ smoke, thay đồng thời tham số về hai đầu miền và đan xen đầu thấp, đầu cao. Với P10 chỉ dùng lịch sử tối đa 960 dòng trong nhóm thử biên này. Lệnh `.venv/Scripts/python.exe -m pytest tests/independent/test_contract.py -q --tb=short -p no:cacheprovider` qua 24/24 gồm kiểm tra chéo thông thường và kiểm biên bốn cấu hình cho mỗi bài. Xem `runs/reviewer_controls_20261226T185838162080Z`.

Phép kiểm P01 mới dùng quy hoạch động trên từng khách hàng. Trạng thái gồm số suất đã dùng ở ba kênh và tiền cam kết tính từng đồng. Đầu tiên chỉ giới hạn tổng tài nguyên. Lần thứ hai áp thêm trần lũy kế theo thứ tự khối, vẫn cho phép nhìn trước toàn bộ. Đối chiếu thêm bộ giải từng khối và cận với một bộ giá đối ngẫu chung. Cỡ thử 17 khách, 50 mã sản phẩm, khối 5 khách, khối cuối 2 khách, cùng quần thể trong từng hàng. Đơn vị là nghìn đồng ròng dự báo.

| Seed thử riêng | Tối ưu toàn cục | Tối ưu với trần lũy kế | Tối ưu từng khối | Xấp xỉ từng khối |
|---|---:|---:|---:|---:|
| 3392 | 29,96 | 22,98 | 20,70 | 22,67 |
| 3394 | 29,38 | 29,38 | 23,77 | 23,77 |

Ở seed 3392, riêng trần lũy kế làm mất 6,98. Quyết định tối ưu cục bộ thêm 2,28 tổn thất vì không dành nguồn lực cho lượt sau. Xấp xỉ từng khối có thể thắng tối ưu từng khối. Ở seed 3394, trần lũy kế không làm mất điểm tối ưu nhưng hai chính sách theo khối vẫn cùng thua. Đây là hai ca chọn có chủ đích trong dải 3391–3399 để tách cơ chế, không phải ước lượng chênh lệch bình quân hay hiệu quả ngoài mẫu. Có thể tái lập bằng `tests/independent/test_p01.py::test_stream_global_dp_prefix_loss_bound_and_replay`, dữ liệu `stream_3392.json` và `stream_3394.json` trong lần review P01 tương ứng.


## Biên bản kiểm định 01:59 ngày 27/12/2026, Hà Nội

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đã kiểm bộ mã ứng dụng và mã kiểm riêng ở môi trường Python 3.10.7 hiện có. Dấu vân tay mã của từng bài tính độc lập khớp hàm `retail_lab.engine.code_hash`. Lệnh `.venv/Scripts/python.exe tests/independent/review.py all` trả mã 0 trên 13 tiến trình riêng, 115 phép thử được báo qua, không bỏ qua hay đánh dấu lỗi dự kiến. Lệnh `.venv/Scripts/python.exe tests/independent/review.py --check-latest all` trả mã 0 với 13 MATCH. Lệnh `.venv/Scripts/python.exe -m pytest tests/independent -q --tb=short -p no:cacheprovider` với thư mục tạm mới qua 161/161, gồm 115 phép thử trên và 46 phép thử dùng chung. Xem log `runs/reviewer_sweep_20261226T185928422081Z/pytest.txt`.

Đường dẫn mỗi biên bản cục bộ theo mẫu `runs/reviewer_<bài>_20261226T<UTC>Z/review.json`. Cột dấu vân tay bên dưới chỉ ghi 12 ký tự đầu để dễ đọc. Mã đầy đủ của tệp nguồn, mã thử và bằng chứng kèm theo ở từng biên bản. Công cụ không dùng Git commit để thay thế việc so từng tệp.

| Bài | UTC | Dấu vân tay | Số phép thử | Kết luận kiểm định |
|---|---|---|---:|---|
| P01 | 185915379685 | ef93174f8c6c | 21 | INDEPENDENT_PASS |
| P02 | 185917124573 | 8fc43eed4f27 | 7 | INDEPENDENT_PASS |
| P03 | 185917888098 | 3e8419e1a994 | 17 | INDEPENDENT_PASS |
| P04 | 185918535148 | ce76bd26bae9 | 6 | INDEPENDENT_PASS |
| P05 | 185919437098 | 72d6b333f3bb | 4 | INDEPENDENT_PASS |
| P06 | 185919835437 | cc4ccd19f567 | 9 | INDEPENDENT_PASS |
| P07 | 185920282210 | d4f0c7ce16ee | 5 | INDEPENDENT_PASS |
| P08 | 185921012354 | 89cfeaf06ab3 | 7 | INDEPENDENT_PASS |
| P09 | 185921736754 | 387d12d86a17 | 11 | INDEPENDENT_PASS |
| P10 | 185922460938 | 5d34761c882a | 5 | INDEPENDENT_PASS |
| P11 | 185923041398 | 7245763f6900 | 6 | INDEPENDENT_PASS |
| P12 | 185923457394 | a1e4b96841e0 | 12 | INDEPENDENT_PASS |
| integrated | 185924309038 | P01–P04, P07 | 5 | INDEPENDENT_PASS |

Các kết luận trên chỉ áp dụng cho đúng phiên bản đã đối chiếu ở cỡ thử độc lập. Thay đổi mã sau mốc này phải chạy kiểm lại. Leader quyết định riêng trạng thái kỹ thuật và đối chiếu tải, độ nhạy, ngoài mẫu, bản phát hành và môi trường sạch. Các lượt kiểm tra này không được dùng để chứng minh hiệu quả kinh doanh thực.
