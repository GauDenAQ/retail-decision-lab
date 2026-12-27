# P07 · Sửa lịch sau khi ca đã bắt đầu

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

## Câu hỏi và phạm vi

Một trưởng ca có nên sửa lịch theo phân phối thời lượng khi một số chuyên viên vừa xin nghỉ, hay dùng cùng dữ liệu để xếp theo số phút trung tâm và hạn? Chốt trước đo mẫu phát triển. Tình huống chính là **absence**, đối chiếu **candidate trừ reference**, điểm ròng cả ca. Đây là phát triển phương pháp, không dùng để xác nhận ngoài mẫu.

- Dùng 30 hạt phát triển 19701–19730. Mỗi hạt tạo một ca gồm 144 hồ sơ, 12 người, 4 vùng, 360 phút, dư/thiếu kỹ năng qua bộ sinh P07. Mỗi hạt đi qua bốn kịch bản, báo riêng từng kịch bản. Một ca là một đơn vị thống kê. Smoke 48 việc, 8 người và standard 288 việc, 24 người chỉ đo tài nguyên trên hạt đầu. Chỉ dùng hạt phát triển và đề viết tay ở đây. Cần chốt phiên bản riêng trước mọi kiểm định mới.
- Từ `projects/P07/model.py`, giữ vùng, kỹ năng, thời lượng danh nghĩa, hạn, giá trị, người phụ trách và phí đổi. Làm tròn giá trị tới đồng gần nhất. Lịch công bố chung do P07.greedy tạo trước ca, xếp theo hạn rồi mã. Mọi việc có sẵn từ đầu ca. Giá trị đã cho được xem là cố định nếu hoàn tất đúng hạn. Phần ẩn ở nghiên cứu này là thời lượng. Không nhân thêm hệ số cầu của P07.
- Hết phút 125, trước khi ai nhận việc mới, công bố ai phải nghỉ sau việc dở và độ chậm hệ thống dự kiến. Những việc bắt đầu trước phút 125 khóa cứng cả người lẫn giờ vào. Việc xong lúc 125 là đã xong. Việc dở chỉ lộ giờ bắt đầu. Không có yêu cầu cắt ngang. Nếu phải dừng ngay giữa việc thì mô hình không áp dụng.
- Mỗi việc mất số phút dự kiến cộng −5, 0 hoặc +5 với trọng số 1, 3, 1. Mọi việc đã bắt đầu trước chốt dùng dự kiến gốc. Thời lượng hậu nghiệm việc dở loại các khả năng đã phải kết thúc vào lúc chốt. Khi đến lượt, chỉ bắt đầu nếu đủ cho cực đại đã công bố, nếu thiếu thì chuyển vào hàng chờ cuối ca và xét việc tiếp. Không chen thêm việc ngoài kế hoạch. Mọi quy tắc dùng cùng thông tin và điều kiện này.

| Kịch bản | Thông tin khi sửa | Mô phỏng khi chấm |
|---|---|---|
| base | Không ai nghỉ, số phút gốc | Nhiễu độc lập theo việc |
| absence | Mỗi vùng có một nhân viên đa kỹ năng nghỉ sau việc dở, bốn người cả ca | Nhiễu như base |
| slowdown | Việc chưa nhận dự kiến thêm 5 phút | Nhiễu độc lập cùng số rút với base |
| cluster | Toàn bộ đầu vào giống slowdown | Dùng chung một nhiễu cho mọi việc chưa nhận trong từng vùng, cùng phân phối biên |

Không cấp tên kịch bản, hạt, số rút tương lai hay giá trị sau chấm cho bộ xếp. Slowdown và cluster buộc dùng cùng quyết định. Không dùng kết quả để chọn lại chính sách.

## Kế toán và tiêu chí

- Điểm ròng bằng tổng giá trị hoàn tất trừ bốn khoản. Trễ hạn mất 40% giá trị làm tròn xuống đồng. Chuyển hồ sơ sang người khác chủ quan hệ khi phục vụ tốn 18.000 đồng. Với một hẹn ban đầu, mất 6.000 đồng cập nhật nếu khách được người khác phục vụ hoặc cuối ca chưa phục vụ, tối đa một lần. Mỗi việc chưa phục vụ tốn 8.000 đồng tồn. Hai phí đầu mối quản lý và đổi hẹn có thể cùng phát sinh vì một phí là tiếp quản nghiệp vụ, một phí là thông báo. Đây là giả định giá, không phải phí thu từ khách hàng. Không thu thêm chi phí nhân lực cố định như nhau.
- Báo đúng hạn, hoàn tất muộn, tồn, lượt chặn để không quá giờ, tải, phút, chờ p50/p95 theo phân vị nội suy tuyến tính, đổi người đã hẹn, hủy, giữ nguyên người đã hẹn, phục vụ khác chủ, số giờ vi phạm. Báo cơ cấu tiền, độ nhạy chấm lại khi đặt từng khoản trừ bằng 0, thời gian, bộ nhớ và cận phần danh nghĩa. Không thay đổi quyết định khi đo độ nhạy này. Hạn 480 có thể vượt ca, việc còn tồn bị tính phí tồn ngay lúc 360.
- So với baseline giữ tối đa lịch cũ theo thứ tự rồi bổ sung việc đủ điều kiện, p07 giải phần dư theo giá trị trừ phí chuyển của P07, reference giải bài toán có hạn và đủ bốn khoản bằng quy hoạch nguyên, candidate xét theo xác suất. Các phương pháp cùng được chuyển người và bỏ trống. Báo cả mức tăng từ chọn lịch theo vùng và từ tìm kiếm địa phương. Dự kiến thời gian giới hạn cho bộ giải số một luồng, trần nút và số vòng hữu hạn. Kết quả khi dừng giữ lịch khả thi, công bố khoảng hở theo cận được tính lại bằng số nguyên của bài toán danh nghĩa.
- Báo trung bình, độ lệch chuẩn mẫu, khoảng t 95% mô tả, nhỏ nhất, lớn nhất, số thắng/hòa/thua theo cặp trước từng đối chứng. Không gộp ca khác kịch bản, không diễn giải ý nghĩa xác nhận. Giữ các trường hợp ứng viên thua. Lỗi kiểm toán, vi phạm cứng, thiếu cặp hoặc khác quyết định giữa hai kịch bản cùng thông tin đều chặn kết luận. Báo cả chi phí năng lực tính toán và phạm vi kiểm toán tên thuật toán.

## Kiểm tay trước thí nghiệm

1. Một người, hai việc đều 20 phút, hạn 15 và 20, trị giá 100 và 75 nghìn. Phút 0, ca 55 phút, không phí khác. Theo hạn thu 105 nghìn ở thời lượng danh nghĩa, đảo thứ tự thu 135 nghìn.
2. Mốc 15, người 0 đang làm việc từ phút 0, hết việc mới được nghỉ. Việc thứ hai trị giá 70 nghìn chuyển sang người 1 và kịp hạn, tốn 18 nghìn bàn giao và 6 nghìn đổi hẹn. Việc đầu 80 nghìn giữ nguyên. Việc thứ ba chưa hẹn, không còn người đủ chuẩn, tốn 8 nghìn. Ròng 118 nghìn.
3. Hai việc A và B, 25 và 30 phút, giá 100 và 50 nghìn. Ca 60 phút, hạn A phút 60, B phút 55, các phí ngoài trễ bằng 0. Nếu A dài thêm 5 phút, B ngắn đi 5 phút thì làm A trước có thể khiến B bị chặn. So sánh cả kỳ vọng lẫn kết quả này, không dùng kết quả để tráo lịch đã chốt.

## Hạn mức chốt sau thử khô trên hạt 19701

Trước mẫu 30 hạt đã chạy thử khô hạt 19701 ở ba cỡ. Hạt này vẫn nằm trong tập phát triển. Tách bài toán nguyên theo bốn vùng vì không được chuyển địa bàn. Trên ca cơ sở cỡ small, việc tách vùng đổi cách phá hòa, điểm candidate từ 9.304.778 thành 9.392.645 đồng, cùng điểm danh nghĩa tốt nhất tìm được của reference. Không chọn lịch nào sau khi chấm. Toàn bộ phép đo chính dùng bản đã tách vùng.

- P07 gốc có giới hạn 2 giây cho lời gọi HiGHS. Phương pháp danh nghĩa có 2 giây riêng, tối đa một phần tư cho LP, chia thời gian còn lại đều cho số vùng chưa xử lý, tối đa 160 nút MIP mỗi vùng. Thời gian tạo ma trận, kiểm định và quy hoạch động tính riêng ngoài giới hạn gọi HiGHS. Một luồng số học. Trả phương án khả thi nếu dừng sớm. Ghi lại khi đạt giới hạn. Trường hợp lỗi thư viện bị từ chối ở lệnh đo chính.
- Chọn nghiệm trong mỗi vùng theo kỳ vọng, ưu tiên reference rồi p07 rồi baseline nếu bằng nhau. Dừng tìm kiếm sau tối đa 4 lượt mỗi vùng. Mỗi lượt xem tối đa 2.000 phép sửa và chỉ nhận cải thiện dương nghiêm ngặt. Ghi cả kết quả chỉ chọn lịch theo vùng, mang khóa screen. Với cụm tương quan, tái sử dụng chính quyết định của kịch bản chậm độc lập sau khi kiểm đầu vào đồng nhất.
- Thời gian từng ca từ sau nạp thư viện đến sau kiểm, không gồm ghi ZIP. Phần audit có cả đối chiếu riêng bước screen. Ghi đỉnh bộ nhớ từ khi khởi chạy tiến trình. Mẫu chính chỉ tổng hợp cỡ small, làm tròn bảng tổng hợp tới 6 chữ số sau dấu thập phân. Điểm gốc giữ nguyên đồng. Kết quả này chưa đủ cho khẳng định trên mẫu mới.
