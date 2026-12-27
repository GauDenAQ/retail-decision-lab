# RDL-57 · Giao thức phát triển trước đo

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Chốt ngày 27/12/2026 trước khi sinh dữ liệu, đo kết quả hoặc tinh chỉnh. Thí nghiệm số học độc lập trên P12, không phải đề xuất thử trên người thật. Không dùng tập xác nhận. Mọi chi phí và giả định vận hành thuộc mức D.

## Câu hỏi và phép so sánh

- Khi mọi tác động bằng 0, xác suất trong một lần thử có ít nhất một báo thắng sai (FWER) của `adjacent` có được chặn trên bởi 5% theo mô hình không? Kiểm bằng chứng minh và đối chiếu mô phỏng. Đo hiệu ghép cặp `peek − adjacent` về FWER. `peek` đã điều chỉnh giữa ba nhóm, chỉ cố ý bỏ điều chỉnh giữa các lần xem.
- So `adjacent − fixed` trên cùng phân bổ về số cặp đã nhận, công suất, chọn sai, lãi, thời gian và tổn thất cơ hội. Đọc riêng từng tình huống và báo cả trường hợp thua. So thêm `adjacent − bonf` để tách giá trị của việc biết phụ thuộc, `fixed − v1_neyman` để tách phân bổ, `adjacent − v1_opt` để đối chiếu mục tiêu khác. Không chọn một thước đo tổng hợp sau khi chạy.
- Kiểm giới hạn bảo đảm khi độ lệch chuẩn bị đánh giá thấp. Trình bày cả đánh đổi nếu dùng `guard` với trần độ lệch chuẩn lớn hơn trong tất cả tình huống. Phân tích phụ mang tính mô tả, không kiểm định nhiều giả thuyết hay suy luận ngoài mẫu.

## Dữ liệu và thiết kế

Dùng đúng 30 hạt gốc 5201–5230. Mỗi hạt dùng `make_world(1000, seed)` và `projects.P12.model.generate` ở mặc định cho lưu lượng và công suất. Không dùng đầu ra ẩn của P12 để chọn phương án. Không coi 1.000 quan sát lập kế hoạch là mẫu thử. Ba phân khúc độc lập, hiệu ứng chênh lệch trung bình cố định, chuẩn với độ lệch chuẩn mỗi nhánh σ = (4, 7, 10). Nhiễu chuẩn theo khối 20 cặp dùng `default_rng(SeedSequence(seed, spawn_key=(57,0)))`, thứ tự lần thử, nhóm, khối. Mỗi hạt sinh 10.000 lần thử độc lập, kích thước (10000,3,12). Các cách chọn, phép xem và các tình huống dùng chung tiền tố nhiễu để so theo cặp. Không thay hạt nếu thất bại. Không dùng hạt khác ngoài ca nhỏ tất định.

| Tên | Hiệu ứng thật, nghìn đồng trên người | Độ lệch chuẩn thật / σ | Trễ nhãn mỗi mốc |
|---|---|---:|---:|
| null | 0, 0, 0 | 1 | 0 ngày |
| benefit | 0,65 / 1,70 / 1,90 | 1 | 0 ngày |
| mixed | 0 / 1,70 / −1,90 | 1 | 0 ngày |
| delayed | 0 / 1,70 / −1,90 | 1 | 7 ngày |
| volatile | 0, 0, 0 | 1,5 | 0 ngày |

Dùng hiệu ứng kế hoạch dương mặc định của P12 cho tất cả phương án bất kể tình huống. V1 trong bài là thiết kế gốc và phép chấm điều kiện theo các hiệu ứng trên. Không rút thêm một hiệu ứng ẩn trên mỗi hạt. Không dùng `effect_scale=0` để chọn kế hoạch trong thế giới không, vì biết trước điều đó có thể làm bỏ thử.

## Phương án khóa

- Kỳ 90 ngày. Trần tuyển 28 ngày riêng từng nhóm, tối đa 240 cặp mỗi nhóm. Chi phí một cặp lần lượt 1, 2, 3 và phí một ngày tuyển 4, 6, 8 nghìn. Cam kết tối đa 950 nghìn cho cả ba nhóm dù không dừng sớm. Không dùng tiền tiết kiệm để mở thêm lượt. Phân bổ mới tối thiểu một khối mỗi nhóm để ước lượng được trung bình có trọng số toàn danh mục. Chọn bộ ba bội 20 tối thiểu hóa Σ 2w²σ²/n với w là tỷ trọng lưu lượng. So chi phí tròn ngày của toàn bộ cỡ mẫu. Khi hòa ưu tiên cam kết thấp rồi thứ tự từ điển số cặp. Nếu không đủ thử cả ba thì không mở. Tính tối ưu này áp dụng cho cỡ mẫu cuối cố định.
- `fixed` dùng một lần xem sau đủ số cặp, xác suất đuôi một phía α/3 với α = 0,05. Các phương án tiếp theo giữ đúng phân bổ đó. Chọn L = min(4, số khối B), các lần xem sau ceil(jB/L) khối, j = 1,...,L. Lấy Z tích lũy trên các cặp đã có nhãn đến mốc. Vượt ngưỡng trên thì báo thắng, dưới −1,5 thì dừng không chọn, còn lại đợi mốc sau hoặc kết thúc không chọn. Không gọi ngưỡng dưới là bằng chứng có hại.
- `peek` lặp ngưỡng như `fixed` tại mọi mốc. `bonf` và `adjacent` chia ngân sách α/3 theo gia số bình phương tỷ lệ thông tin t = số cặp đã xem / cỡ cuối. `bonf` dùng xác suất đuôi từng mốc. `adjacent` dùng xác suất vượt tại mốc này nhưng không vượt mốc ngay trước theo chuẩn hai biến tại tác động 0. Khóa cận trên tích phân bằng tổng trái với bước 1/128 trên đoạn từ ngưỡng tới ngưỡng cộng 4 và thêm cả phần đuôi còn lại theo cận trái, hệ số an toàn 1−10⁻⁸ khi tìm ngưỡng. `guard` nhân các ngưỡng trên của `adjacent` với 1,5 khi dùng Z theo σ kế hoạch. Không dùng thông tin kết quả để cập nhật ngưỡng.
- Bốn đối chứng từ mã gốc là `v1_equal` (chia vòng), `v1_neyman` (xấp xỉ theo phương sai và giá), `v1_interim` (hai khối độc lập) và `v1_opt` (tối đa giá trị dự kiến). Giữ nguyên quy tắc V1, mỗi lượt chỉ xem khối mới, hai ngưỡng đối dấu. Kiểm khớp trực tiếp `model.simulate` khi phân phối và thời gian tương thích.
- Với năm phương án mới, nhận liên tục theo công suất c mỗi ngày cho tới khi dừng hoặc đạt trần. Xem mốc m cặp vào ngày ceil(m/c) cộng trễ nhãn. Nếu đến ngày d mới dừng, tính đủ min(n, cd) cặp thực sự đã nhận dù không dùng để kiểm, kể cả phần dư trong ngày. Mốc cuối không mở thêm cặp. Trả phí những ngày có tuyển. Đối chứng V1 nhận trọn từng đợt và đợi nhãn mới mở đợt sau. Ở `delayed` đây là mở rộng V1, giữ quỹ và trần ngày tuyển, không trả phí ngày chỉ đợi. Trễ đồng đều, biết trước và không phụ thuộc dấu kết quả.

## Chấm, bất định và kiểm tra

Đơn vị thống kê là một lần thử gồm ba quyết định. FWER đếm báo thắng ở ít nhất một nhóm có hiệu ứng ≤ 0. Chọn sai đếm bất kỳ quyết định nào khác dấu dương thật, gồm cả bỏ sót. Công suất là phần nhóm dương được chọn trong một lần thử, kể cả nhóm chưa thử, bỏ trống nếu không có nhóm dương. Báo cả xác suất chọn nhóm âm, bỏ sót và tỷ lệ chọn từng nhóm. Báo số cặp đã nhận, cặp chưa dùng khi chốt, ngày chốt nhóm muộn nhất, chi thực, cam kết, xác suất dừng sớm ở ít nhất một nhóm và lãi. Lãi bằng Σ hiệu ứng thật nhân số cặp nhận cộng phần triển khai sau ngày chốt trên lưu lượng nhóm được chọn, trừ phí. Tổn thất cơ hội so triển khai ngay mọi nhóm dương từ đầu kỳ gồm cả phí và phần mất do chờ. Không dùng nhiễu để tự chấm doanh thu.

Mỗi ô có 300.000 lần thử, tổng hợp trung bình đều theo hạt. Tính sai số Monte Carlo có điều kiện trên 30 lịch bằng căn của Σ phương sai mẫu trong hạt chia cho (30² × 10.000), dùng cả cho hiệu cùng lần thử. Báo khoảng xấp xỉ 95% và cận Hoeffding hai phía cho xác suất báo nhầm, tách biến thiên giữa các hạt. Một tỷ lệ mẫu dưới 5% không chứng minh kiểm soát. Mức độ chính xác dự kiến quanh 5% là khoảng 0,04 điểm phần trăm cho một sai số chuẩn. Không coi nhiều phương pháp dùng chung nhiễu là mẫu độc lập.

Kiểm độc lập bằng liệt kê phương án nhỏ, so với V1 khi tương thích, kiểm xác suất cắt ngưỡng bằng tích phân khác, tính lại xác suất chọn từ mật độ còn tiếp tục, kiểm định bằng tay quyết định và chi phí. Thử sửa chỉ tiêu, thay phần dữ liệu tương lai sau dừng và kiểm cả trường hợp hết ngân sách. Lưu dấu vết theo hạt và mã băm nguồn, lệnh chạy lại, báo hạn chế trước bàn giao.

