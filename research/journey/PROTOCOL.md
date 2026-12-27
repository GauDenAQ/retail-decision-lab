# RDL-61 · Giao thức trước khi chạy P05 tuần tự

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Câu hỏi và quy ước

Người điều phối chốt hỗ trợ ở giờ 0 và 24. Chờ có thể giúp tập trung vào những hồ sơ chưa tự hoàn tất nhưng cũng có thể làm mất quyền liên hệ. Cải thiện chính cần đo là số **hoàn tất tăng thêm thực hiện đến ngày 7** của phương án đặt chỗ rồi lập lại lịch so với quy hoạch động tối ưu riêng từng ngày, trong môi trường base. Đối chiếu ghép cặp theo hạt, báo cả khi thua. Giả định mới ở mức D. Không dựa trên dữ liệu khách hàng.

- Dùng [P05](../../projects/P05/model.py) với 180 hồ sơ, 4 bước bắt buộc, tuổi dừng 1–72 giờ, quyền liên hệ, dưới 2 lần gần đây, chỉ nhắn khi mức dùng số từ 0,25. Không gia hạn 72 giờ dù đổi bước. Tối đa một hỗ trợ trên cả hai ngày. Chỉ được hỗ trợ đúng bước hiện tại. Thời lượng chat là 3,5,4,3 phút và call là 7,11,8,6 phút theo bước. Chi phí nghìn đồng bằng 1,2 lần phút cộng 0,3 hoặc 2,5 tương ứng. Mỗi ngày có 75 phút riêng, tương đương một người làm liên tiếp trong một phiên, không chuyển phút thừa. Hai phiên được xem như hai lần ra quyết định nguyên khối. Trạng thái đóng băng trong mỗi phiên. Mốc 72 giờ áp dụng lúc chốt phiên.
- Lấy xác suất qua từng bước p của P05. Tỷ lệ nâng phần chưa qua cho từng kênh và mốc là (after − p)/ (1 − p) tại bước gốc. Dùng lại tỷ lệ này trên bước mới vào ngày hai, thay thời lượng, chi phí theo bước. Số qua sớm khi chưa giúp có xác suất r = p × (0,40 + 0,25 × digital). Tại từng bước dùng một số đều U cố định chung cho các chính sách. Một bước đã qua sớm được giữ nguyên. Sáng ngày hai thấy tiền tố liên tiếp đã qua, dừng tại bước j đầu tiên chưa qua. Nếu chưa can thiệp, xác suất qua j đến ngày 7 có điều kiện bằng (p − r)/(1 − r). Các bước sau dùng p, không bỏ bước. Chỉ xác nhận hoàn tất tại 24 hoặc 168 giờ. Có 8% xác suất độc lập rút quyền trước phiên hai, giữ nguyên đối với mọi phương pháp cùng thế giới. Phần còn lại được hỗ trợ khi còn hạn và chưa hỗ trợ.
- Ở cả hai mốc giá trị dự báo là mức tăng xác suất của bước đang dừng nhân tích xác suất qua các bước sau. Quyền gọi ngày hai đặt trước dùng số phút lớn nhất của kênh trong các bước còn lại. Giá trị đặt trước bằng tổng có trọng số các mức tăng có điều kiện, trọng số là xác suất đi qua sớm đến bước đó rồi dừng, nhân 0,92. Đây là dự báo cho quyền giữ chỗ, không phải giá trị tối ưu của việc thay lịch về sau.

## Phương án cố định

| Mã | Chính sách |
|---|---|
| none | Không giúp. Đối chứng tự hoàn tất của từng hồ sơ. |
| fifo | Cả hai ngày xếp tuổi dừng giảm dần, chọn hỗ trợ có lợi nhất còn đủ phút, hòa ưu tiên ít phút. |
| rate | Mỗi ngày xếp tăng thêm trên phút giảm dần, lấy việc còn vừa và chưa chọn. |
| rolling | Quy hoạch động tối ưu từng phiên độc lập theo dự báo tại mốc hiện hành. Đối chứng chính. |
| booked | Quy hoạch động hai quỹ, một lựa chọn mỗi hồ sơ. Phiên hai chỉ thực hiện quyền đặt trước còn hợp lệ trên bước đã cập nhật, không lấp chỗ trống. |
| candidate | Giống booked ở phiên một. Tại phiên hai tối ưu lại toàn bộ quỹ riêng từ thông tin vừa nhận. |
| timing_now, timing_wait | Chọn cùng danh sách hồ sơ và kênh có thể chờ, xếp bằng lợi ích sớm trên số phút đặt tối đa, cùng trần 75. Thực hiện ngay hoặc hoãn cả nhóm tới giờ 24, bỏ qua người rút quyền hoặc đã xong. So theo nhóm ban đầu, không chỉ người nhận được hỗ trợ. |

Không chọn điểm dự báo không dương. Xếp hồ sơ đồng hạng theo mã tăng dần, kênh nhắn trước gọi. Quy hoạch động đọc toàn bộ lựa chọn từ hàng trước. Duyệt hồ sơ theo mã, phương án ngay trước đặt chỗ, chat trước call. Giữ phương án cũ khi bằng điểm. Làm tròn lợi ích dự báo từng lựa chọn theo đơn vị một phần tỷ trước tối ưu. Không dùng số ngẫu nhiên, hạt, nhãn tình huống, kết quả phản thực hoặc cờ rút chưa lộ để chọn. Không học tham số từ mẫu đang đo.

## Thế giới ẩn và độ nhạy

Xác suất thật ở bước gốc bằng p nhân hệ số demand ẩn, chặn trên 0,99, các bước khác dùng p. Tỷ lệ nâng thật nhân sensitivity ẩn. Khi giúp ngay, thay xác suất bước đó bằng p thật cộng (1 − p thật) nhân tỷ lệ nâng thật, chặn vào [0,1], dùng cả khi tính tiến triển sớm. Khi giúp muộn, chỉ thay xác suất có điều kiện trên phần chưa qua. Dùng cùng U theo bước nên ngưỡng muộn là r cộng (1 − r) nhân xác suất mới có điều kiện.

- base dùng quy tắc trên.
- fast tăng tỷ lệ qua sớm thêm 0,34, chặn ở 0,96. Dự báo giữ nguyên.
- late_harm trừ 0,38 vào tỷ lệ nâng thật của lần hỗ trợ ở giờ 24, kể cả trường hợp tác động âm. Không đổi sự kiện trước đó.
- null đặt hiệu lực mọi hỗ trợ bằng 0. Điểm tăng thêm phải bằng 0, chi phí vẫn phát sinh.

Báo riêng số hoàn tất tự nhiên, cùng hoàn tất, cứu được, mất do hỗ trợ, tăng ròng, bỏ dở, chi phí, phút từng mốc, lượt hỗ trợ theo bước và kênh, đổi bước, hủy đặt, thời điểm hoàn tất theo lưới hai mốc. So dự báo đã thực hiện với hiệu xác suất thật có điều kiện của từng hành động và số tăng thực hiện. Không diễn giải tác động từng người như đại lượng có thể đo trực tiếp trong đời thực. Xác suất thật và ghép cặp các kết quả đối lập là giả định mô phỏng.

## Thử, khóa và xác nhận

- Phát triển 12 hạt 6101–6112. Vét cạn bài nhỏ và so mốc biết trước riêng, thử thiếu trường, giả mạo sổ, đảo thứ tự, hết hạn, rút quyền, sai quỹ riêng, thay tương lai. Đánh giá kích thước 80, 180 và 500 trên hạt phát triển đầu, không dùng để chọn lịch. Mọi chạy số một luồng.
- Trước khi mở xác nhận, ghi khóa SHA-256 nguồn chuẩn hóa LF, giao thức, phụ thuộc chính và danh sách 100 hạt khác sinh xác định bằng 128 bit đầu SHA-256 của chuỗi ASCII RDL61-confirm-v1-i (i từ 0 tới 99). Không dùng tệp hạt của vòng khác. Nếu thay chính sách sau khi xem kết quả, lưu thất bại và yêu cầu mẫu mới, không viết đè đợt cũ.
- Mỗi hạt dùng chung hồ sơ, U và cờ rút quyền giữa bốn tình huống. Lưu dấu đầu vào và bản ghi, số liệu từng ngày, cách tái lập tất cả quyết định và thời gian, bộ nhớ. Kiểm toán độc lập tính lại đường đi và chỉ số, thẩm tra quyết định. Lỗi phải dừng. Không trộn hạt phát triển với xác nhận.
- Thống kê theo 100 cụm độc lập mô phỏng. Một so sánh chính candidate trừ rolling trong base, khoảng t 95% hai phía trên các hiệu nếu không suy biến. Báo trung bình, độ lệch chuẩn mẫu, trung vị, phân vị 10% nội suy, cực trị và số thắng/hòa/thua. Các so sánh khác gồm candidate trừ booked, timing_wait trừ timing_now và dịch chuyển là mô tả. Không gộp kịch bản hay chọn lại đối chứng.
