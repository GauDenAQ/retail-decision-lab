# P09 · Giao thức phát triển trước đo

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Đặt trước khi tính lịch mới hoặc chạy bảng so sánh. Đã biết kết quả của [nghiên cứu trước](../p09_followup/README.md), kể cả mức giảm 279,95 hồ sơ/ngày của dự báo so với cố định khi đến sớm hai giờ. Dùng lại đúng 20 hạt 2201–2220. Không có mẫu xác nhận. Không đổi quy tắc theo kết quả.

## Một quyết định trước ngày làm việc

- Giữ nguyên P09 `standard`, 750 hồ sơ, 68 người thuộc bốn nhóm 0, 1, 2, 3, mỗi nhóm 17 người. Nhóm 3 làm được cả ba kỹ năng. Một người một ca dài 360 phút, bắt đầu phút 0 hoặc 240. Tất cả lịch dùng EDF của P09, gồm cả cách phá hòa theo giờ sẵn sàng và mã hồ sơ. Không thay luật nhận, quay lại, tính hạn hay chấm.
- Lập lịch trước khi sinh ngày, chỉ từ bảng lịch sử 3 × 10 và danh sách kỹ năng. Tái tạo đúng hai đầu vào công khai theo công thức của P09 và yêu cầu khớp với mọi ngày được sinh. Không cấp hạt, độ dịch thực, hồ sơ, hạn, thời lượng hay số rút quay lại cho hàm lập lịch. `fixed` dùng fixed_shifts. `roster` giữ optimize_shifts nguyên bản, yêu cầu OPTIMAL và đối chiếu với cực đại tại δ = 0. `balanced` dùng quy tắc dưới đây.
- Dịch toàn bộ tải lịch sử của giờ h sang max(0,min(9,h+δ)), cộng dồn khi trùng, δ theo thứ tự −2, −1, 0, 1, 2. Đổi mỗi phần tử đầu vào thành số nguyên đơn vị 1/100 phút trước khi cộng, từ chối nếu lệch quá 10⁻⁸ phút hoặc ngoài miền biểu diễn an toàn. Giữ nguyên tổng tải từng kỹ năng. Đây là dịch hồ sơ nhu cầu lịch sử, không dự báo lại dòng làm lại của ngày cụ thể.
- Duyệt đủ 18⁴ bộ số người vào ca sớm theo thứ tự nhóm (0,1,2,3). Tại mỗi giờ, dùng chuyên viên đúng kỹ năng tối đa rồi phân số phút đa năng cho phần còn thiếu. Phút chia nhỏ được, không chuyển qua giờ khác. Mỗi δ có mốc riêng là số phút phủ tối đa trong toàn bộ lưới nếu biết trước δ. Độ mất là mốc trừ mức phủ của lịch. Chọn bộ nhỏ nhất theo thứ tự từ điển của (mất lớn nhất, tổng mất, số người phải đổi ca ít nhất so với fixed, x₀, x₁, x₂, x₃). Với cùng bộ số, tối thiểu hóa số người đổi ca rồi lấy mảng ca theo mã nhân viên nhỏ nhất từ điển, sớm = 0. Không dùng bất cứ chỉ số hồ sơ nào để phá hòa. Cực đại theo δ là chuẩn đo phút, không đưa lịch biết trước vào bảng EDF.
- Kiểm chéo bằng cách tính độc lập tất cả mức phủ, tìm cực trị và kiểm quy tắc chọn. Vét cạn bài nhỏ bằng cách phân từng đơn vị hỗ trợ và xét từng lịch theo người. Chứng minh chính xác chỉ cho bài toán phút có thể chia nhỏ.

## Đánh giá trên ngày giả lập

Dùng cùng hạt cho năm mức dịch, giữ nguyên phút lẻ khi chặn giờ ở hai đầu. P09 tính lại hạn theo thời điểm mới và chặn ở phút 600. Giữ cùng nhiễu theo mã hồ sơ và số rút làm lại. Chỉ mở kết quả làm lại khi hoàn tất lần đầu. Vẫn tính trường hợp lần tiếp theo chưa kịp về trong ngày vào tồn. Đối chiếu mọi lịch cụ thể bằng bộ phát lại theo từng phút và sổ P09. Chấm lại từ nhật ký đã lưu. Kiểm lại cả 80 dòng EDF ở −2 và 0 trong nghiên cứu trước, gồm dấu đầu vào và dấu nhật ký. Báo riêng mọi khác biệt, không đổi nghiệm để khớp.

Chỉ tiêu hồ sơ chính là số hoàn tất đúng hạn trong ngày. Báo riêng từng δ, trọng tâm đến sớm hai giờ và ngày thường. So ghép `balanced − roster`, `balanced − fixed`, `roster − fixed`. Công bố trung bình, thắng/hòa/thua, hạt và hiệu nhỏ nhất, lớn nhất, khoảng t mô tả 95% cho 20 hiệu từng cặp, không hiệu chỉnh nhiều phép so. Báo thêm mức trung bình thấp nhất theo δ, trung bình đều năm tình huống chỉ để mô tả độ nhạy, không gán xác suất thật. Báo đúng hạn, xong muộn, tồn, số làm lại cần/xong, phút làm thực tế, chờ p50/p95 từng ngày và số chờ trên 120 phút, tính cả tồn theo P09. Báo ca có điểm thấp nhất. Không gộp thành 100 ngày độc lập. Không tuyên bố tối ưu hồ sơ, tác động ngoài mẫu hay hiệu quả vận hành thực.

## Hợp đồng bàn giao v1

Từ gốc kho, `python -B -m research.roster_balance --plan` in lịch và chứng cứ phút. `--check` dựng lại và so toàn bộ bằng chứng. `--case 2201 -2 balanced` kiểm một ngày. `--record` chỉ tạo bộ chứng cứ khi chưa có. Không ghi đè.

Dữ liệu chung nằm cạnh mã nguồn trong `evidence/`. Tất cả JSON và CSV mã hóa UTF-8, dùng LF. Các mảng năm giá trị luôn theo thứ tự δ tăng dần. Mọi bản ghi dùng `notice` hoặc `disclaimer`.

- `plans.json` gồm `scale`, `deltas`, `staff`, `history_units`, `vectors`, `oracle_units`, `policies`. Mỗi khóa `fixed`, `roster`, `balanced` chứa `early_counts`, `shifts`, `coverage_units`, `regret_units`, `max_regret_units`, `sum_regret_units`, `changed_staff`. Các giá trị có đuôi `_units` chia cho scale để ra phút. Không dùng số đơn làm đơn vị phủ.
- `days.csv` gồm 300 dòng theo `delta,seed,policy`, thêm `early,late,on_time,late_completed,backlog,p50_wait_min,p95_wait_min,long_wait_count,repeat_required,repeat_done,service_min,input_sha256,trace_sha256,notice`. Dấu đầu vào và nhật ký theo đúng `digest(dump(...))` của nghiên cứu trước. `late` là người ca muộn.
- `traces.zip` gồm 300 tệp `{delta}/{seed}/{policy}.json` (dùng số nguyên thường, không thêm dấu +), mỗi tệp chứa `notice,delta,seed,policy,shifts,trace`. Trong `trace` có `rows,queue,rework,on_time` như bộ mô phỏng P09. Dấu nhật ký chỉ tính trên `trace`.
- `summary.json` có `scenarios` khóa chuỗi δ, mỗi mục có `policies` và `contrasts`, ngoài ra có `sensitivity`, `legacy`. `manifest.json` ghi dấu mã, giao thức, nguồn cũ và dữ liệu. Dấu văn bản chuẩn hóa LF. Kiểm lại nội dung từng thành viên ZIP, không đòi thư viện nén khác phiên bản cho cùng chuỗi byte nén.
