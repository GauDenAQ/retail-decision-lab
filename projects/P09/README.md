# P09 • Bố trí ca và chọn hồ sơ tiếp theo khi có nhiều kỹ năng thế nào?

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

**[Tự phản biện · Giải phóng nhân viên có đồng nghĩa đã xử lý xong?](../../training/defense/questions.md#p09)**

Chạy `.\.venv\Scripts\python.exe lab.py run P09 --profile small --seed 42`.

## Kiến thức cần biết

Trước ngày làm việc, trưởng nhóm phân người vào ca sớm hoặc muộn dựa trên nhu cầu lịch sử theo giờ. Khi có hồ sơ đến, nhân viên rảnh hoặc hồ sơ quay lại, điều phối viên chỉ nhìn hàng chờ đã mở và lịch đã xếp. Có thể để hồ sơ chờ, không được giao người thiếu kỹ năng hoặc vượt ca. Đo số hồ sơ hoàn tất đúng hạn, kèm thời gian chờ, số trễ và tồn. Đối chứng là lịch cố định với đến trước xử lý trước và ưu tiên hạn gần nhất.

Hai việc cùng sẵn sàng, một người đủ cả hai kỹ năng. A mất 20 phút và hạn ở phút 60, B mất 10 phút và hạn ở phút 15. Nếu nhận A trước thì chỉ A đúng hạn. Nhận B trước thì cả hai đúng hạn. Nếu B chưa đến, không được để máy biết có B rồi trì hoãn A.

## Đề bài giao cho kỹ sư

Ngày dài 600 phút, gồm 10 khoảng một giờ. Ca sớm chạy từ phút 0 đến 360, ca muộn từ phút 240 đến 600. Mỗi người làm một ca, có một trong ba kỹ năng hoặc dùng được cả ba. Không chia việc đang xử lý. Hồ sơ cần sửa chỉ lộ sau khi xử lý lần đầu. Quay lại tối đa một lần, cần kỹ năng tiếp theo và giữ nguyên hạn gốc.

Gọi xₖ là số người nhóm kỹ năng k trực ca sớm, trong [0,Nₖ] và nguyên, kể cả nhóm linh hoạt. Tại giờ h, số nhân viên khả dụng nₖₕ bằng xₖ, Nₖ hoặc Nₖ−xₖ theo vùng phủ ca. Gọi yₖₕ là số phút tải dự báo được phủ, zₖₕ là phút hỗ trợ từ người linh hoạt. Tối đa hóa Σ yₖₕ với 0 ≤ yₖₕ ≤ tải dự báo, yₖₕ ≤ 60nₖₕ + zₖₕ, zₖₕ ≥ 0 và Σₖ zₖₕ ≤ 60n_linh_hoạt,h.

Mô hình ca cho cận phủ lý tưởng theo giờ, chưa mô hình hóa đầy đủ tồn và hạn. Phải đưa lịch qua mô phỏng sự kiện để so chính sách. Không có nhân viên vẫn cho được phương án hợp lệ với toàn bộ hồ sơ chờ. Nộp ca, quy tắc điều phối, các lượt xử lý theo kịch bản dự báo, mã hồ sơ tồn và số hoàn tất đúng hạn.

## Bài giải tham khảo

[Lịch và điều phối](model.py) • [Mô phỏng](queueing.py) • [Tái tính từ nhật ký](audit.py) • [Ca đối chiếu](test_p09.py)


Hàm `optimize_shifts` chỉ nhận nhân lực, dự báo tải lịch sử và thời hạn tính. Dự báo gồm phần sửa lại trung bình, không đọc danh sách hồ sơ hôm nay. Mỗi nhóm kỹ năng được cấp ca theo tổng số nguyên tính ra. Khi có nhiều lịch cùng mức phủ, lấy nghiệm HiGHS trên thứ tự cột ổn định rồi xếp theo mã. Nếu hết giờ chưa có nghiệm, dùng lịch luân phiên cố định. Chỉ mô hình phủ giờ có chứng nhận tối ưu khi bộ giải kết luận như vậy. Mọi chính sách ngày làm việc đều ghi FEASIBLE hoặc TIME_LIMIT_FEASIBLE.

Hàng đợi sự kiện chứa hồ sơ đến, thời điểm rảnh và giờ vào ca. Tại cùng một phút, thu nhận đủ sự kiện rồi phân cho người chuyên môn hẹp trước người đa kỹ năng, sau đó ưu tiên ca kết thúc sớm và mã nhỏ. Các quy tắc chọn việc gồm đến trước (FIFO), hạn gần nhất (EDF) và ít thời gian dư nhất (hạn trừ thời lượng). Hòa điểm xét phút sẵn sàng và mã hồ sơ. Chỉ duyệt hàng đã đến, đủ kỹ năng và còn đủ thời gian liên tục. Với E sự kiện, S người và K nhóm kỹ năng–thời lượng, thao tác trên hàng đợi ưu tiên tốn O(log E), xét ứng viên cho một người tốn O(K), một mốc có thể cần sắp và duyệt S người. Mô hình nguyên ca có 4 biến nguyên và 60 biến liên tục.

Kịch bản dự báo lưu lịch và nhật ký khi chưa biết trường hợp cần sửa. Bộ kiểm định tái hiện theo từng phút độc lập với hàng đợi sự kiện, kể cả quy tắc ưu tiên. Khi chấm ngoài mẫu, giữ nguyên ca và chính sách nhưng gọi lại mô phỏng với việc sửa chỉ được tiết lộ lúc hoàn tất lần đầu. Lần sửa đến sau 12 phút, bằng nửa thời lượng làm tròn lên. Trình kiểm định đọc nhật ký mới, kiểm cả lần sửa và bảo toàn số hồ sơ. Lưu dấu vân tay nhật ký trong chỉ số đánh giá để đối chiếu khi tái tạo.

Thời gian chờ tính từ lúc sẵn sàng đến khi được phục vụ, cộng phần chờ sửa, không tính 12 phút chuẩn bị. Với hồ sơ còn tồn, đo đến cuối ngày nên thời gian chờ thực sau này có thể cao hơn. p50 và p95 dùng phân vị nội suy tuyến tính trên các hồ sơ trong ngày, không phải phân vị tốc độ chạy mã. Hạn không vượt quá cuối ngày. Tỷ lệ trễ gồm hoàn tất muộn và tồn. Hồ sơ hoàn tất đúng phút hạn vẫn tính đúng giờ. Chờ trên 120 phút được ghi riêng.

### Đảo chiều khi dịch giờ cao điểm

Tái tạo bằng lệnh đầu bài, đổi sang `--seed 473`, rồi thêm `--set peak_shift=-2`. Cùng 220 hồ sơ và các kết quả ẩn, chỉ dời phân bố giờ đến.

| Số hoàn tất đúng hạn | Giờ gốc | Đến sớm hơn hai giờ |
|---|---:|---:|
| Ca cố định, FIFO | 148 | 180 |
| Ca cố định, EDF | 151 | 196 |
| Tối ưu ca, EDF | 198 | 167 |
| Tối ưu ca, ít thời gian dư nhất | 189 | 163 |

Giờ gốc, phương án cuối có 189 đúng hạn, 2 hoàn tất muộn và 29 tồn. Thời gian chờ p50 là 8 phút, p95 là 100 phút. Phân ca nhờ dự báo giúp tăng số đúng hạn nhưng đổi quy tắc ưu tiên từ EDF sang ít thời gian dư lại làm giảm 9 hồ sơ. Khi cao điểm đến sớm và dự báo không đổi, lịch cố định thắng. Các lỗi đã chặn gồm độ trễ âm làm đồng hồ chạy lùi, mã ca ngoài phạm vi và nhật ký đúng giờ nhưng khai sai thuật toán ưu tiên.

## Thí nghiệm tự làm

Bổ sung cơ chế gọi người dự phòng nếu lượng hồ sơ đã đến trong hai giờ đầu vượt dự báo. Mọi quyết định chỉ dùng sự kiện đã lộ. Thử các mốc ngay trước giờ hết ca, hồ sơ quay lại phút cuối và không có nhân viên. Chạy `.\.venv\Scripts\python.exe -m pytest projects/P09 -q`. Chấm 30 điểm tính nhân quả, 30 điểm bảo toàn và ca biên, 20 điểm lịch so với vét cạn và 20 điểm thảo luận hậu quả. Không đạt nếu đọc trước lần sửa, làm hai việc cùng phút hoặc làm mất hồ sơ.

## Thực tế triển khai

Cần nhật ký từng bước, giờ nghỉ và kỹ năng còn hiệu lực, lịch sử sửa, cách xác định hạn và hồ sơ từ ngày trước. Hiện chưa có nghỉ giữa ca, dự báo thời lượng sai hoặc chuyển tồn giữa nhiều ngày. Kiểm tra trên nhiều tuần gồm ngày cao điểm. Khi lượng đến khác thường, không tự động khóa ca theo lịch tối ưu, chuyển trưởng ca điều động và giữ lịch cũ làm dự phòng.
