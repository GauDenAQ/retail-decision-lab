# RDL-70 · Kiểm chéo Journey và Merchant

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**Hai chỉ tiêu chính tái lập được.** Chưa có căn cứ chọn phương án mới trong cả hai bài. Có ba điểm yếu ở kiểm tra hoặc cách đếm, chưa làm sai các bảng đã khóa. Một vấn đề riêng trong phép ghép giao dịch ảnh hưởng cách diễn giải Merchant.

| Mẫu riêng 100 hạt | Hiệu đã chốt | Khoảng t 95% | Thắng / hòa / thua |
|---|---:|---:|---:|
| [Journey](../../research/journey/RESULTS.md), base, candidate trừ rolling | +0,09 lượt hoàn tất tăng thêm / 180 hồ sơ / 7 ngày | [−0,072244, 0,252244] | 27 / 51 / 22 |
| [Merchant](../../research/merchant/evaluation.json), bình quân ba hiệu candidate trừ reference trong từng hạt | −281,85 nghìn đồng / 320 hộ / 90 ngày | [−351,46, −212,24] | 25 / 0 / 75 |

Đơn vị thống kê là hạt. Cả hai phép tính giữ nguyên đối chứng, mẫu và trọng số. Journey chưa phân biệt được hiệu trung bình với 0. Merchant có hiệu âm khi ba tình huống có trọng số bằng nhau. Từng hiệu trung bình ở stable, cycling, switch lần lượt +1.618,46, +1.323,43 và −3.787,44 nghìn đồng. Không có bằng chứng về tần suất thị trường của ba tình huống.

## Các ca bác bỏ và giới hạn

**1. Merchant ghép cả giao dịch không thể là tiền quay lại.** Theo [bộ sinh, dòng 121–125](../../research/merchant/world.py#L121), khoản vòng cần có hoạt động ngày trước. [Bộ ghép, dòng 12–39](../../research/merchant/allocator.py#L12) nhận hai đa tập mà không dùng cờ này. Ở hạt đánh giá đầu tiên, hộ chỉ số 4, ngày −56, ghi nợ hôm trước và ghi có hôm sau cùng mã 1607. Ngày −57 không hoạt động. Khoản 5.000 nghìn này hoàn toàn là mua thật. Vì xác suất đối soát của hộ là 0,5716, trọng số nghịch đảo quy khoản ghép ấy thành khoảng 8.748 nghìn trước khi chặn tổng.

Đối chiếu nhãn lịch sử giả lập sau khi chốt. Trong 198.518 ô hộ-ngày có tiền ghép, 31.582 ô ghép thừa. Tổng ghép 993.875.450 nghìn, phần quay lại thật quan sát được 923.138.350 nghìn. Riêng 18.162 ô có ngày trước không hoạt động chiếm 40.837.750 nghìn, bằng 57,73% giá trị ghép thừa. Ghép nhầm nằm trong [thiết kế](../../research/merchant/PROTOCOL.md). Trọng số nghịch đảo không khắc phục được sai nhãn. Nên đăng ký riêng thử nghiệm lọc ngày xuất phát nếu mở vòng sau. Chưa đo lãi của bộ lọc mới.

**2. Merchant cho qua hai ca sai nhỏ.** [Kiểm chứng tối ưu, dòng 108–110](../../research/merchant/audit.py#L108) dùng dung sai 10⁻⁶ cho giá trị, trong khi [bộ chọn](../../research/merchant/allocator.py#L89) so với 10⁻⁹. Bài một hộ, quỹ một đơn vị, lợi ích QR 15 ngày bằng 5 × 10⁻⁷ nghìn, mọi lựa chọn khác bằng 0. Bộ chọn lấy QR, nhưng bộ kiểm vẫn nhận quyền bỏ và trả giá trị tốt nhất. [Kiểm sổ, dòng 235](../../research/merchant/audit.py#L235) cũng nhận 0,0000005 ngày bán hàng cho phương án không cấp ở ngày đầu stable, hạt 5801. Cần kiểm riêng lựa chọn và số đếm nguyên. Bộ kiểm chéo so từng gói và đòi khớp đúng số đếm, không thấy sai lệch này trong lô đã lưu.

**3. Journey bỏ sót liên hệ ngoài danh sách khi chưa đặt được chỗ.** Gọi `run(6101, "base", n=9, caps=(0,3))`. Candidate không đặt chỗ, đến giờ 24 nhắn hồ sơ 6 ở bước 0. Theo nghĩa “liên hệ mới ngoài danh sách đặt trước”, phải đếm 1. [Chấm dòng 49](../../research/journey/api.py#L49) và [đối soát dòng 249](../../research/journey/check.py#L249) cùng trả `reallocated = 0` nếu danh sách rỗng. Nên tính hiệu hai tập mã riêng cho candidate hoặc định nghĩa rõ chỉ số này chỉ áp dụng khi đã có chỗ. Trong 448 bản ghi chuẩn, candidate luôn có ít nhất 16 chỗ. Ca phụ dùng hạt phát triển, không đưa vào kết quả chính.

**4. Đổi mẫu số có thể đảo kết luận Journey.** Trong base, giúp ngay được 323 lượt tăng trên 1.872 hồ sơ, tương ứng 17,25 trên 100. Chờ được 245 trên 1.385 người thực nhận, tưởng tốt hơn ở mức 17,69. Giữ cùng 1.872 người ban đầu thì chỉ còn 13,09. Bảng gốc giữ đúng nhóm ban đầu. Có 14 hạt mà candidate hơn booked ở base rồi kém ở late_harm dù quyết định không đổi. Chỉ số 24 đảo từ +1 sang −3 lượt. [Kiểm tay hồ sơ 5 ở chỉ số 47](test_customer_journey.py) cho ngưỡng sớm 0,20627, ngưỡng sau hỗ trợ bất lợi 0,22291, số đều 0,31961 và ngưỡng tự nhiên 0,34871. Hồ sơ này sẽ tự qua nhưng bị mất khi hỗ trợ muộn.

## Đã kiểm gì

- [Khóa và hạt](test_customer_lock.py). Khớp mã SHA-256 chuẩn hóa LF với [khóa Journey](../../research/journey/evidence/lock.json) và [khóa Merchant](../../research/merchant/LOCK.json). Mỗi nghiên cứu có 12 hạt phát triển và 100 hạt riêng. Cả 224 hạt khác nhau, 896 trạng thái khởi tạo luồng con khác nhau. Tái sinh đúng danh sách Journey theo giao thức, mốc giờ tệp kê khai theo đúng thứ tự. Merchant đúng khoảng và dấu [danh sách](../../research/merchant/cohort.json), khóa không có giờ. Không xác minh được từ tệp rằng hạt đến từ nguồn hệ điều hành, chưa từng được nhìn hoặc chưa dùng ở nghiên cứu khác.
- [Journey](journey_replay.py). Dùng lại dân số chung và đầu vào P05, tính độc lập tiến độ 0–24–168 giờ, quyền, chi phí, lịch và kết quả phản thực. [Kiểm đủ](test_customer_journey.py) 3.584 phương án, dấu bản ghi và các thống kê. Thay phần ngẫu nhiên sau bước chưa qua đầu tiên làm đổi kết quả cuối mà giữ nguyên quyết định candidate ở ca thử.
- [Merchant](merchant_replay.py). Từ dân số chung, dựng riêng lịch sử, nguồn tiền, đối soát, danh mục và tương lai. Dùng bộ lọc tuyến tính riêng cho tiền thật từng phân khúc, so từng hộ từng ngày, tiền rút hôm trước về hôm sau. [Kiểm đủ](test_customer_merchant.py) 3.024 dòng phương án, gồm cận biết trước, và 272.160 ngày-phương án trước gộp. Thay tương lai giữ nguyên gói. Dời ngày hoàn tiền dù giữ tổng và tráo hai phương án kèm tính lại mã băm đều bị bác.
- [Bộ tính chung](shared.py) giải lại bằng cách so mọi lựa chọn theo từng mức quỹ, đối chiếu thêm vét cạn nhỏ. Tính lại khoảng t, phân vị và tỷ lệ gộp từ kết quả theo hạt. Dùng mã worker để lấy bản ghi cần kiểm và tái hiện phản ví dụ. Không dùng bộ kiểm worker làm chuẩn. Còn phụ thuộc cùng bộ sinh dân số và các giả định đã công bố. Không tái đo thời gian gốc hoặc kiểm thử trên dữ liệu thật.

## Tái kiểm tại gốc kho

```powershell
$env:OMP_NUM_THREADS = $env:OPENBLAS_NUM_THREADS = $env:MKL_NUM_THREADS = $env:NUMEXPR_NUM_THREADS = "1"
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider quality/customer_review -q --tb=short --durations=4
```

Kết quả 13/13 đạt trong 42,87 giây, mã thoát 0. Các ca kiểm lỗi xác nhận hành vi của phiên bản khóa, gồm cả trường hợp bộ kiểm gốc chấp nhận sai. Cần đánh giá lại các ca này nếu đổi phiên bản. Không thay nguồn hoặc bằng chứng đã khóa. Quyết định nghiệm thu thuộc Leader.

